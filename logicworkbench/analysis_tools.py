import csv
from itertools import product
from .engine import LogicEngine

def diagnostics(circuit):
    issues=[]
    ins={(w.target,w.target_port) for w in circuit.connections.values()}
    outs={(w.source,w.source_port) for w in circuit.connections.values()}
    for c in circuit.components.values():
        for p in range(c.inputs):
            if (c.id,p) not in ins and c.kind!="INPUT":
                issues.append(("warning",c.id,f"{c.name}: вход {p+1} не подключён"))
        for p in range(c.outputs):
            if (c.id,p) not in outs and c.kind!="OUTPUT":
                issues.append(("info",c.id,f"{c.name}: выход не используется"))
    return issues

def truth_table(circuit,max_inputs=10):
    inputs=[c for c in circuit.components.values() if c.kind=="INPUT"]
    outputs=[c for c in circuit.components.values() if c.kind=="OUTPUT"]
    if len(inputs)>max_inputs: raise ValueError(f"{len(inputs)} входов: {2**len(inputs)} комбинаций.")
    rows=[]
    for combo in product((0,1),repeat=len(inputs)):
        engine=LogicEngine(circuit)
        for c,v in zip(inputs,combo): engine.set_input(c.id,v)
        values=engine.run(); row=list(combo)
        for out in outputs:
            w=next((w for w in circuit.connections.values() if w.target==out.id),None)
            row.append(values.get((w.source,w.source_port)) if w else None)
        rows.append(row)
    return [c.name for c in inputs]+[c.name for c in outputs],rows

def export_truth_table(headers,rows,path):
    with open(path,"w",newline="",encoding="utf-8-sig") as f:
        writer=csv.writer(f); writer.writerow(headers); writer.writerows(rows)
