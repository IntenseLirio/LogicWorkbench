from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QMainWindow,QWidget,QHBoxLayout,QVBoxLayout,QListWidget,QDockWidget,
 QTreeWidget,QTreeWidgetItem,QPushButton,QMessageBox,QToolBar,QFileDialog,QDialog,QTableWidget,
 QTableWidgetItem,QDialogButtonBox,QHeaderView)
from PySide6.QtGui import QAction,QKeySequence
from .model import Circuit,Component,Connection
from .graphics import CircuitScene,CircuitView,NodeItem,WireItem,GRID
from .engine import LogicEngine
from .storage import save_circuit,load_circuit
from .analysis_tools import diagnostics,truth_table,export_truth_table

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__(); self.setWindowTitle("Logic Workbench"); self.resize(1450,900)
        self.circuit=Circuit(); self.scene=CircuitScene(); self.view=CircuitView(self.scene)
        self.scene.port_clicked.connect(self.on_port_clicked); self.pending_output=None
        self.engine=LogicEngine(self.circuit); self.path=None; self.undo_stack=[]; self.redo_stack=[]
        self.build_ui(); self.refresh()
    def build_ui(self):
        self.setStyleSheet("""
        QMainWindow,QWidget{background:#172232;color:#e5edf7}
        QListWidget,QTreeWidget,QTableWidget{background:#101a28;color:#e5edf7;border:1px solid #34445a}
        QPushButton{background:#2b405b;border:1px solid #506783;padding:6px;border-radius:4px}
        QPushButton:hover{background:#3a5677} QToolBar{background:#1b2a3d;spacing:6px;border:0}
        """)
        central=QWidget(); lay=QHBoxLayout(central); lay.setContentsMargins(5,5,5,5)
        self.library=QListWidget(); self.library.addItems(["AND","OR","NOT","NAND","NOR","XOR","XNOR","BUFFER","INPUT","OUTPUT","CONST0","CONST1"])
        self.library.setMaximumWidth(145); self.library.itemDoubleClicked.connect(lambda i:self.add_component(i.text()))
        lay.addWidget(self.library); lay.addWidget(self.view,1); self.setCentralWidget(central)
        dock=QDockWidget("Свойства",self); self.props=QTreeWidget(); self.props.setHeaderLabels(["Параметр","Значение"])
        dock.setWidget(self.props); self.addDockWidget(Qt.RightDockWidgetArea,dock)
        dd=QDockWidget("Диагностика / трассировка",self); self.messages=QListWidget(); dd.setWidget(self.messages)
        self.addDockWidget(Qt.BottomDockWidgetArea,dd)
        bar=QToolBar("Инструменты"); self.addToolBar(bar)
        actions=[("Новый",self.new_project),("Открыть",self.open_project),("Сохранить",self.save_project),
          ("Добавить",self.add_selected),("Удалить",self.delete_selected),("Симуляция",self.simulate),
          ("Переключить INPUT",self.toggle_input),("Диагностика",self.run_diagnostics),
          ("Таблица истинности",self.show_truth_table),("Центрировать",self.center_all),("Отследить",self.trace_selected)]
        for label,fn in actions:
            a=QAction(label,self); a.triggered.connect(fn); bar.addAction(a)
        for label,seq,fn in [("Undo",QKeySequence.Undo,self.undo),("Redo",QKeySequence.Redo,self.redo),
                             ("Delete",QKeySequence.Delete,self.delete_selected)]:
            a=QAction(label,self); a.setShortcut(seq); a.triggered.connect(fn); self.addAction(a)
        self.scene.selectionChanged.connect(self.update_properties)
        self.statusBar().showMessage("Двойной щелчок по библиотеке — добавить | выход → вход — соединить")
    def snapshot(self):
        import copy
        self.undo_stack.append(copy.deepcopy(self.circuit.to_dict())); self.undo_stack=self.undo_stack[-80:]; self.redo_stack.clear()
    def restore(self,data):
        self.circuit=Circuit.from_dict(data); self.refresh()
    def undo(self):
        if self.undo_stack:
            import copy
            self.redo_stack.append(copy.deepcopy(self.circuit.to_dict())); self.restore(self.undo_stack.pop())
    def redo(self):
        if self.redo_stack:
            import copy
            self.undo_stack.append(copy.deepcopy(self.circuit.to_dict())); self.restore(self.redo_stack.pop())
    def add_selected(self):
        i=self.library.currentItem()
        if i:self.add_component(i.text())
    def add_component(self,kind):
        self.snapshot(); p=self.view.mapToScene(self.view.viewport().rect().center())
        c=Component.create(kind,round(p.x()/GRID)*GRID,round(p.y()/GRID)*GRID)
        self.circuit.add_component(c); self.refresh()
    def refresh(self):
        self.scene.clear(); self.scene.nodes={}; self.scene.wires={}
        for c in self.circuit.components.values():
            n=NodeItem(c); self.scene.addItem(n); self.scene.nodes[c.id]=n
        for w in self.circuit.connections.values():
            if w.source in self.scene.nodes and w.target in self.scene.nodes:
                item=WireItem(w,self.scene.nodes[w.source],self.scene.nodes[w.target])
                self.scene.addItem(item); self.scene.wires[w.id]=item
        self.engine=LogicEngine(self.circuit); self.update_properties()
    def on_port_clicked(self,cid,port,is_output):
        if is_output:
            self.pending_output=(cid,port); self.statusBar().showMessage("Выход выбран — теперь нажмите вход."); return
        if not self.pending_output:
            self.statusBar().showMessage("Сначала выберите выход."); return
        src,sp=self.pending_output; self.snapshot()
        try:
            self.circuit.add_connection(Connection.create(src,sp,cid,port))
            self.pending_output=None; self.refresh(); self.simulate()
        except ValueError as e: QMessageBox.warning(self,"Некорректное соединение",str(e))
    def selected(self):
        nodes=[x for x in self.scene.selectedItems() if isinstance(x,NodeItem)]
        return nodes[0].component if nodes else None
    def delete_selected(self):
        nodes=[x for x in self.scene.selectedItems() if isinstance(x,NodeItem)]
        if not nodes:return
        self.snapshot()
        for n in nodes:self.circuit.remove_component(n.component.id)
        self.refresh()
    def update_properties(self):
        self.props.clear(); c=self.selected()
        if not c:return
        for k,v in [("Название",c.name),("Тип",c.kind),("ID",c.id),("Входы",c.inputs),
                    ("Выходы",c.outputs),("X",round(c.x)),("Y",round(c.y)),("Значение",c.value)]:
            self.props.addTopLevelItem(QTreeWidgetItem([str(k),str(v)]))
    def toggle_input(self):
        c=self.selected()
        if not c or c.kind!="INPUT":
            QMessageBox.information(self,"INPUT","Выберите элемент INPUT."); return
        self.snapshot(); c.value=0 if c.value else 1; self.simulate(); self.refresh()
    def simulate(self):
        self.engine=LogicEngine(self.circuit)
        for c in self.circuit.components.values():
            if c.kind=="INPUT":self.engine.set_input(c.id,c.value or 0)
        values=self.engine.run()
        for wid,item in self.scene.wires.items():
            w=self.circuit.connections[wid]; item.value=values.get((w.source,w.source_port)); item.update_path()
        self.statusBar().showMessage(self.engine.last_error or "Симуляция выполнена")
        self.scene.update()
    def run_diagnostics(self):
        self.messages.clear()
        for level,cid,msg in diagnostics(self.circuit):self.messages.addItem(f"[{level.upper()}] {msg}")
        if self.engine.last_error:self.messages.addItem("[ERROR] "+self.engine.last_error)
        if not self.messages.count():self.messages.addItem("Ошибок не обнаружено.")
    def show_truth_table(self):
        try:headers,rows=truth_table(self.circuit)
        except ValueError as e:QMessageBox.warning(self,"Таблица истинности",str(e));return
        d=QDialog(self);d.setWindowTitle("Таблица истинности");d.resize(650,420);layout=QVBoxLayout(d)
        table=QTableWidget(len(rows),len(headers));table.setHorizontalHeaderLabels(headers)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        for r,row in enumerate(rows):
            for col,val in enumerate(row):table.setItem(r,col,QTableWidgetItem("X" if val is None else str(val)))
        layout.addWidget(table); buttons=QDialogButtonBox(QDialogButtonBox.Save|QDialogButtonBox.Close)
        buttons.rejected.connect(d.reject);buttons.button(QDialogButtonBox.Close).clicked.connect(d.reject)
        def save_csv():
            p,_=QFileDialog.getSaveFileName(d,"Экспорт CSV","truth_table.csv","CSV (*.csv)")
            if p:export_truth_table(headers,rows,p)
        buttons.button(QDialogButtonBox.Save).clicked.connect(save_csv);layout.addWidget(buttons);d.exec()
    def trace_selected(self):
        c=self.selected()
        if not c:return
        self.messages.clear()
        if c.inputs:
            wires=[w for w in self.circuit.connections.values() if w.target==c.id]
            for w in wires:self.messages.addItem(f"{self.circuit.components[w.source].name} → {c.name}")
        else:
            wires=[w for w in self.circuit.connections.values() if w.source==c.id]
            for w in wires:self.messages.addItem(f"{c.name} → {self.circuit.components[w.target].name}")
        if not self.messages.count():self.messages.addItem("Нет соединений для трассировки.")
    def center_all(self):
        if self.scene.items():self.view.fitInView(self.scene.itemsBoundingRect().adjusted(-100,-100,100,100),Qt.KeepAspectRatio)
    def new_project(self):
        if self.circuit.components and QMessageBox.question(self,"Новый проект","Создать новый проект?")!=QMessageBox.Yes:return
        self.circuit=Circuit();self.path=None;self.undo_stack.clear();self.redo_stack.clear();self.refresh()
    def open_project(self):
        p,_=QFileDialog.getOpenFileName(self,"Открыть проект","","JSON (*.json)")
        if not p:return
        try:self.circuit=load_circuit(p);self.path=p;self.refresh()
        except Exception as e:QMessageBox.critical(self,"Ошибка открытия",str(e))
    def save_project(self):
        p=self.path
        if not p:p,_=QFileDialog.getSaveFileName(self,"Сохранить проект","circuit.json","JSON (*.json)")
        if not p:return
        try:save_circuit(self.circuit,p);self.path=p;self.statusBar().showMessage("Сохранено: "+p)
        except Exception as e:QMessageBox.critical(self,"Ошибка сохранения",str(e))
