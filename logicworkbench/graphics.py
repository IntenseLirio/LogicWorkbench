from PySide6.QtCore import Qt,QPointF,QRectF,Signal
from PySide6.QtGui import QBrush,QPen,QColor,QPainterPath,QFont
from PySide6.QtWidgets import QGraphicsItem,QGraphicsPathItem,QGraphicsScene,QGraphicsView
from PySide6.QtGui import QPainter
GRID=20; W=112; H=68

class PortItem(QGraphicsItem):
    def __init__(self,node,index,output):
        super().__init__(node); self.node=node; self.index=index; self.output=output
        self.setAcceptedMouseButtons(Qt.LeftButton); self.setZValue(5)
    def boundingRect(self): return QRectF(-7,-7,14,14)
    def paint(self,painter,option,widget=None):
        painter.setPen(QPen(QColor("#111827"),1))
        painter.setBrush(QColor("#fbbf24") if self.output else QColor("#60a5fa"))
        painter.drawEllipse(QRectF(-5,-5,10,10))
    def anchor(self): return self.mapToScene(QPointF(0,0))
    def mousePressEvent(self,event):
        self.node.scene().port_clicked.emit(self.node.component.id,self.index,self.output)
        event.accept()

class NodeItem(QGraphicsItem):
    def __init__(self,c):
        super().__init__(); self.component=c
        self.setFlags(QGraphicsItem.ItemIsMovable|QGraphicsItem.ItemIsSelectable|QGraphicsItem.ItemSendsGeometryChanges)
        self.setPos(c.x,c.y); self.setZValue(2)
        self.ins=[]; self.outs=[]
        for i in range(c.inputs):
            p=PortItem(self,i,False); p.setPos(0,25+i*(H-18)/max(1,c.inputs-1)); self.ins.append(p)
        for i in range(c.outputs):
            p=PortItem(self,i,True); p.setPos(W,H/2); self.outs.append(p)
    def boundingRect(self): return QRectF(0,0,W,H)
    def paint(self,painter,option,widget=None):
        painter.setRenderHint(painter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor("#8da2bd"),1.4))
        painter.setBrush(QBrush(QColor("#365477") if self.isSelected() else QColor("#263449")))
        painter.drawRoundedRect(self.boundingRect(),8,8)
        painter.setPen(QColor("#f1f5f9")); painter.setFont(QFont("Segoe UI",9,QFont.Bold))
        painter.drawText(QRectF(6,7,W-12,24),Qt.AlignCenter,self.component.name or self.component.kind)
        painter.setPen(QColor("#b8c5d6")); painter.setFont(QFont("Segoe UI",8))
        painter.drawText(QRectF(6,34,W-12,22),Qt.AlignCenter,self.component.kind)
        if self.component.kind=="INPUT":
            painter.setPen(QColor("#fbbf24"))
            painter.drawText(QRectF(5,49,W-10,15),Qt.AlignCenter,str(self.component.value or 0))
    def itemChange(self,change,value):
        if change==QGraphicsItem.ItemPositionHasChanged:
            self.component.x=self.pos().x(); self.component.y=self.pos().y()
            if self.scene(): self.scene().update_wires()
        return super().itemChange(change,value)
    def port(self,i,output): return (self.outs if output else self.ins)[i]

class WireItem(QGraphicsPathItem):
    def __init__(self,w,src,dst,value=None):
        super().__init__(); self.connection=w; self.src=src; self.dst=dst; self.value=value
        self.setZValue(1); self.update_path()
    def color(self):
        return QColor("#64748b") if self.value==0 else QColor("#a3e635") if self.value==1 else QColor("#60a5fa")
    def update_path(self):
        a=self.src.port(self.connection.source_port,True).anchor()
        b=self.dst.port(self.connection.target_port,False).anchor()
        mid=(a.x()+b.x())/2; path=QPainterPath(a)
        path.lineTo(mid,a.y()); path.lineTo(mid,b.y()); path.lineTo(b); self.setPath(path)
        self.setPen(QPen(self.color(),2.5))

class CircuitScene(QGraphicsScene):
    port_clicked=Signal(str,int,bool)
    def __init__(self):
        super().__init__(); self.setSceneRect(-100000,-100000,200000,200000)
        self.nodes={}; self.wires={}
    def drawBackground(self,painter,rect):
        painter.fillRect(rect,QColor("#111a27"))
        painter.setPen(QPen(QColor("#1c2939"),0.7))
        x=int(rect.left())-(int(rect.left())%GRID)
        while x<rect.right():
            painter.drawLine(x,rect.top(),x,rect.bottom()); x+=GRID
        y=int(rect.top())-(int(rect.top())%GRID)
        while y<rect.bottom():
            painter.drawLine(rect.left(),y,rect.right(),y); y+=GRID
    def update_wires(self):
        for w in self.wires.values(): w.update_path()

class CircuitView(QGraphicsView):
    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)

        self.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        self.setViewportUpdateMode(
            QGraphicsView.ViewportUpdateMode.BoundingRectViewportUpdate
        )
        self.setDragMode(
            QGraphicsView.DragMode.RubberBandDrag
        )

        self._pan = False

        self.setTransformationAnchor(
            QGraphicsView.ViewportAnchor.AnchorUnderMouse
        )
    def wheelEvent(self,event): self.scale(1.15 if event.angleDelta().y()>0 else 1/1.15,1.15 if event.angleDelta().y()>0 else 1/1.15)
    def mousePressEvent(self,event):
        if event.button()==Qt.MiddleButton:
            self._pan=True; self._last=event.position().toPoint(); self.setCursor(Qt.ClosedHandCursor); event.accept(); return
        super().mousePressEvent(event)
    def mouseMoveEvent(self,event):
        if self._pan:
            p=event.position().toPoint(); d=p-self._last; self._last=p
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value()-d.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value()-d.y()); event.accept(); return
        super().mouseMoveEvent(event)
    def mouseReleaseEvent(self,event):
        if event.button()==Qt.MiddleButton and self._pan:
            self._pan=False; self.setCursor(Qt.ArrowCursor); event.accept(); return
        super().mouseReleaseEvent(event)
