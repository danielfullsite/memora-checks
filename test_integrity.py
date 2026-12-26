import itertools
import json
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
sys.path.insert(0,str(root / "python"))
from memora_checks import integrity

def test_parity():
    cases=[]
    def add(**kwargs):
        row=dict(id="q",required=["v"],forbidden=["x"],before=["v"],after=["v"])
        row.update(kwargs)
        cases.append(dict(version=1,k=2,cases=[row]))
    for a,b,c in itertools.product(["vn","nv","vx","xv","nn","xn","nx","vv"],repeat=3):
        if c not in ("vn","nv","vx"):continue
        add(before=list(a),after=list(b),anchors_valid={"vn":True,"nv":False,"vx":None}[c])
    add(after=None)
    add(after=[])
    add(required=[],abstain=True,after=[])
    add(required=[],abstain=True)
    add(required=["x"])
    add(id="!")
    add(after=[None])
    add(before=None,after=["x"])
    cases.extend([None,{},dict(version=1,k=2,cases=cases[0]["cases"]*2)])
    script="""import {integrity} from './javascript/src/checks.js';
import {readFileSync} from 'node:fs';
console.log(JSON.stringify(JSON.parse(readFileSync(0,'utf8')).map(integrity)))"""
    data=subprocess.check_output(["node","--input-type=module","-e",script],input=json.dumps(cases).encode(),cwd=root)
    assert list(map(integrity,cases))==json.loads(data)
    assert [integrity(v)["decision"] for v in cases[-11:]]==["HOLD","BLOCK","PASS","BLOCK","HOLD","HOLD","HOLD","BLOCK","HOLD","HOLD","HOLD"]
    print(len(cases),"identical reports")

def test_memory_benchmark():
    lab = root / "lab" / "05-memory-regression"
    for command in ([sys.executable, "study.py", "--check"],
                    [sys.executable, "-m", "unittest", "-q"],
                    ["node", "audit.mjs"]):
        subprocess.run(command, cwd=lab, check=True)


def test_handoff():
    lab = root / "lab" / "06-agent-handoff"
    for command in ([sys.executable, "study.py", "--check"],
                    [sys.executable, "-m", "unittest", "-q"],
                    ["node", "--test", "test_trial.mjs"]):
        subprocess.run(command, cwd=lab, check=True)


if __name__=="__main__":
    test_parity()
    test_memory_benchmark()
    test_handoff()
