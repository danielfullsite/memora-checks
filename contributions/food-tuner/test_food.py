import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from food_gate import evaluate

gold = [dict(id=str(i), acceptable=["a"]) for i in range(10)]
run = [dict(id=str(i), retrieved=["a"], hard_filter_violations=0,
            ungrounded_facts=0, invalid_ids=0) for i in range(10)]


class Gate(unittest.TestCase):
    def test_threshold(self):
        for misses in (1, 2):
            summary, _ = evaluate(gold, [dict(x, retrieved=[]) if i < misses else x
                                         for i, x in enumerate(run)])
            self.assertEqual(summary["passed"], misses == 1)

    def test_violations(self):
        for key in ("hard_filter_violations", "ungrounded_facts", "invalid_ids"):
            self.assertFalse(evaluate(gold, [dict(run[0], **{key: 1}), *run[1:]])[0]["passed"])

    def test_bad_inputs(self):
        for data in ([], run[:-1], run + run, [dict(run[0], invalid_ids=False), *run[1:]]):
            with self.assertRaises(ValueError):
                evaluate(gold, data)

    def test_duplicates(self):
        summary, _ = evaluate([dict(gold[0], acceptable=["a","b"])],
                              [dict(run[0], retrieved=["a"]*10+["b"])])
        self.assertEqual(summary["recall10"], 0.5)

    def test_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p/"gold").write_text(json.dumps(gold))
            changed = [dict(run[0], retrieved=["other","a"]), *run[1:]]
            for name, data, code in [("base",run,0),("rank",changed,0),
                                      ("unsafe",[dict(run[0], invalid_ids=1),*run[1:]],1),
                                      ("empty",[],2)]:
                (p/"run").write_text(json.dumps(data))
                result = subprocess.run([sys.executable, "food_gate.py", p/"gold",p/"run",p/name],
                                        capture_output=True)
                self.assertEqual(result.returncode, code)
            if os.getenv("MEMORA_CLI"):
                result = subprocess.run(["node",os.environ["MEMORA_CLI"],"--ranked","--json",
                                         p/"base",p/"rank"],capture_output=True,text=True)
                self.assertEqual(result.returncode,1)
                self.assertEqual(json.loads(result.stdout)["rankDrops"],1)
