import json
from pathlib import Path
from .model import Circuit

def save_circuit(circuit,path):
    p=Path(path); p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+".tmp")
    tmp.write_text(json.dumps(circuit.to_dict(),ensure_ascii=False,indent=2),encoding="utf-8")
    tmp.replace(p)

def load_circuit(path):
    raw=json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(raw,dict): raise ValueError("Корень JSON должен быть объектом.")
    return Circuit.from_dict(raw)
