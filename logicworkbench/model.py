from dataclasses import dataclass, field, asdict
from typing import Any
import uuid

GATE_PORTS = {
    "AND": (2,1), "OR": (2,1), "NOT": (1,1), "NAND": (2,1),
    "NOR": (2,1), "XOR": (2,1), "XNOR": (2,1), "BUFFER": (1,1),
    "INPUT": (0,1), "OUTPUT": (1,0), "CONST0": (0,1), "CONST1": (0,1)
}

@dataclass
class Component:
    id: str
    kind: str
    x: float = 0
    y: float = 0
    name: str = ""
    inputs: int = 0
    outputs: int = 1
    value: int | None = None
    extras: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(cls, kind, x=0, y=0):
        ni, no = GATE_PORTS.get(kind, (2,1))
        return cls(str(uuid.uuid4()), kind, x, y, kind, ni, no, 0 if kind == "INPUT" else None)

    def to_dict(self): return asdict(self)

    @classmethod
    def from_dict(cls, d):
        ni, no = GATE_PORTS.get(d["kind"], (2,1))
        return cls(str(d["id"]), d["kind"], float(d.get("x",0)), float(d.get("y",0)),
                   d.get("name",d["kind"]), int(d.get("inputs",ni)), int(d.get("outputs",no)),
                   d.get("value"), d.get("extras",{}))

@dataclass
class Connection:
    id: str
    source: str
    source_port: int
    target: str
    target_port: int
    @classmethod
    def create(cls, source, source_port, target, target_port):
        return cls(str(uuid.uuid4()), source, source_port, target, target_port)
    def to_dict(self): return asdict(self)
    @classmethod
    def from_dict(cls,d):
        return cls(str(d["id"]),str(d["source"]),int(d.get("source_port",0)),
                   str(d["target"]),int(d.get("target_port",0)))

@dataclass
class Circuit:
    name: str = "Новая схема"
    description: str = ""
    category: str = "Общие"
    components: dict[str,Component] = field(default_factory=dict)
    connections: dict[str,Connection] = field(default_factory=dict)
    extras: dict[str,Any] = field(default_factory=dict)

    def add_component(self,c): self.components[c.id]=c
    def add_connection(self,c):
        self.validate_connection(c)
        self.connections[c.id]=c
    def validate_connection(self,c):
        if c.source not in self.components or c.target not in self.components:
            raise ValueError("Источник или приёмник больше не существует.")
        s,t=self.components[c.source],self.components[c.target]
        if c.source==c.target: raise ValueError("Нельзя соединять элемент с самим собой.")
        if not 0<=c.source_port<s.outputs: raise ValueError("Несуществующий выходной контакт.")
        if not 0<=c.target_port<t.inputs: raise ValueError("Несуществующий входной контакт.")
        if any(w.target==c.target and w.target_port==c.target_port for w in self.connections.values()):
            raise ValueError("Этот вход уже подключён.")
    def remove_component(self,cid):
        self.components.pop(cid,None)
        self.connections={k:w for k,w in self.connections.items() if w.source!=cid and w.target!=cid}
    def to_dict(self):
        return {"format_version":1,"name":self.name,"description":self.description,"category":self.category,
                "components":[c.to_dict() for c in self.components.values()],
                "connections":[w.to_dict() for w in self.connections.values()],
                "simulation":{},"extras":self.extras}
    @classmethod
    def from_dict(cls,d):
        version=int(d.get("format_version",1))
        if version!=1: raise ValueError(f"Неподдерживаемая версия формата: {version}")
        obj=cls(d.get("name","Без названия"),d.get("description",""),d.get("category","Общие"),
                extras=d.get("extras",{}))
        for raw in d.get("components",[]): obj.add_component(Component.from_dict(raw))
        for raw in d.get("connections",[]): obj.add_connection(Connection.from_dict(raw))
        return obj
