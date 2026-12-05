from collections import defaultdict, deque

def evaluate_gate(kind, values, constant=None):
    if kind=="INPUT": return constant
    if kind=="CONST0": return 0
    if kind=="CONST1": return 1
    if kind=="OUTPUT": return None
    if any(v is None for v in values): return None
    b=[int(bool(v)) for v in values]
    if kind=="AND": return int(all(b))
    if kind=="OR": return int(any(b))
    if kind=="NOT": return 1-b[0]
    if kind=="NAND": return 1-int(all(b))
    if kind=="NOR": return 1-int(any(b))
    if kind=="XOR": return sum(b)%2
    if kind=="XNOR": return 1-(sum(b)%2)
    if kind=="BUFFER": return b[0]
    return None

class LogicEngine:
    # Независимый от интерфейса комбинационный движок с топологической очередью.
    def __init__(self,circuit):
        self.circuit=circuit
        self.values={}
        self.input_values={c.id:int(c.value or 0) for c in circuit.components.values() if c.kind=="INPUT"}
        self.last_error=None
    def set_input(self,cid,value):
        if self.circuit.components[cid].kind!="INPUT": raise ValueError("Можно менять только INPUT.")
        self.input_values[cid]=int(bool(value))
    def run(self):
        comps=self.circuit.components
        incoming=defaultdict(dict); outgoing=defaultdict(list)
        indegree={cid:0 for cid in comps}
        for w in self.circuit.connections.values():
            incoming[w.target][w.target_port]=w
            outgoing[w.source].append(w)
            indegree[w.target]+=1
        q=deque(cid for cid,d in indegree.items() if d==0)
        done=set(); self.values={}
        while q:
            cid=q.popleft()
            if cid in done: continue
            c=comps[cid]
            ins=[]
            for p in range(c.inputs):
                w=incoming[cid].get(p)
                ins.append(self.values.get((w.source,w.source_port)) if w else None)
            out=evaluate_gate(c.kind,ins,self.input_values.get(cid))
            if c.outputs: self.values[(cid,0)]=out
            done.add(cid)
            for w in outgoing[cid]:
                target=comps[w.target]
                if all(p in incoming[w.target] and incoming[w.target][p].source in done
                       for p in range(target.inputs)):
                    q.append(w.target)
        cyclic=set(comps)-done
        self.last_error=("Комбинационный цикл/неразрешённая зависимость: "+
                         ", ".join(comps[x].name for x in cyclic)) if cyclic else None
        return self.values
    def value_at(self,cid,port=0): return self.values.get((cid,port))
