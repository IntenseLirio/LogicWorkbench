import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from logicworkbench.model import Circuit,Component,Connection
from logicworkbench.engine import LogicEngine,evaluate_gate

class EngineTests(unittest.TestCase):
    def test_gate_truth(self):
        self.assertEqual(evaluate_gate("AND",[1,1]),1)
        self.assertEqual(evaluate_gate("NAND",[1,1]),0)
        self.assertEqual(evaluate_gate("XOR",[1,0]),1)
        self.assertEqual(evaluate_gate("NOT",[0]),1)
    def test_simple_circuit(self):
        c=Circuit(); a,b,g,o=[Component.create(k) for k in ("INPUT","INPUT","AND","OUTPUT")]
        for x in (a,b,g,o):c.add_component(x)
        c.add_connection(Connection.create(a.id,0,g.id,0))
        c.add_connection(Connection.create(b.id,0,g.id,1))
        c.add_connection(Connection.create(g.id,0,o.id,0))
        e=LogicEngine(c);e.set_input(a.id,1);e.set_input(b.id,1);e.run()
        self.assertEqual(e.value_at(g.id),1)
        e.set_input(b.id,0);e.run();self.assertEqual(e.value_at(g.id),0)

if __name__=="__main__":unittest.main()
