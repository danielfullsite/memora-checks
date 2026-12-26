"""Independent checks of the aggregate export. All replies are synthetic."""
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import handoff as h
import report


def fixture():
    return dict(schema=1, version=h.VERSION, responses={
        "review-en:start:Claude": "REED|Private note",
        "review-en:full:ChatGPT": "OWNER",
        "review-en:finish:Claude:ChatGPT": "PRIVATE",
        "review-en:start:Gemini": None,
        "review-es:full:Claude": None
    }, records=[dict(task="review-en", version=h.VERSION, sender="Claude", recipient="ChatGPT",
                     source="REED|Private note", full="OWNER", received="PRIVATE")])


class Reports(unittest.TestCase):
    def test_partial(self):
        data = report.inspect_trial(fixture())
        self.assertEqual(data["recorded"], 1)
        self.assertFalse(data["complete"] or data["finished"])
        self.assertEqual(data["steps"], dict(total=144, done=3, skipped=2, blocked=4,
                                             ready=68, waiting=67))
        first = data["routes"][0]
        self.assertEqual(first["observed"]["lost"], 1)
        self.assertEqual(first["by_language"]["en"]["loss_rate"], 1)
        self.assertIsNone(first["by_language"]["es"]["loss_rate"])
        self.assertEqual(sum(r["observed"]["invalid"] for r in data["routes"]), 4)
        for output in (json.dumps(data), report.markdown(data), report.markdown(data, "es")):
            self.assertNotIn("private", output.lower())
            self.assertNotIn("REED", output)
            self.assertNotIn("OWNER", output)

    def test_inconsistent_saves(self):
        correct = fixture()
        for patch in [dict(schema=True), dict(version="1.0.1"), dict(records=[]), dict(foo=1),
                      dict(records=correct["records"] * 2), dict(responses=[]),
                      dict(responses={**correct["responses"], "extra": None})]:
            with self.assertRaises(ValueError):
                report.inspect_trial(dict(correct, **patch))
        for key, bad in [("review-en:start:Claude", "malformed"),
                         ("review-en:full:ChatGPT", "WRONG"),
                         ("review-en:finish:Claude:ChatGPT", None),
                         ("review-en:finish:Claude:Gemini", None),
                         ("review-en:finish:Claude:Gemini", "OWNER"),
                         ("studio-es:full:Claude", "a"*501)]:
            changed = deepcopy(correct)
            changed["responses"][key] = bad
            with self.assertRaises(ValueError):
                report.inspect_trial(changed)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "progress.json"
            def run(*args):
                return subprocess.run([sys.executable, str(h.ROOT/"report.py"), str(path), *args],
                                      capture_output=True, encoding="utf-8")
            path.write_text(json.dumps(fixture()))
            result = run("--json")
            self.assertEqual(result.returncode, 0)
            self.assertEqual(json.loads(result.stdout), report.inspect_trial(fixture()))
            self.assertEqual(run("--complete").returncode, 2)
            self.assertIn("Relevos evaluados", run("--lang", "es").stdout)
            for text in ['{"schema":1,"schema":1}', "PRIVATE", "null", "[]" * 600000,
                         json.dumps(dict(schema=1, version=h.VERSION, responses={}, records=[]))]:
                path.write_text(text)
                result = run()
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)
                self.assertNotIn("PRIVATE", result.stderr)

    @unittest.skipUnless(shutil.which("node"), "browser engine cross-check requires Node")
    def test_python_browser_agreement(self):
        # Recalculate the aggregate independently after every collection milestone.
        script = r"""
const fs = require("node:fs")
const vm = require("node:vm")
const engine = vm.runInNewContext(fs.readFileSync("trial.js","utf8") + "\ncreateTrial")
const deck = JSON.parse(fs.readFileSync(0,"utf8"))
const results = []
for (const mode of ['full','some','skip']) {
  let t = engine(deck)
  let i = 0
  for (const item of deck.tasks) {
    for (const s of t.steps(item.id)) {
      const step = t.steps(item.id).find(x=>x.key===s.key)
      if (step.status !== 'ready') continue
      i++
      if (mode==='skip' || (mode==='some' && i%7===2)) t.skip(step.key)
      else if (mode==='some' && i%9===4) continue
      else if (step.kind==='start') t.set(step.key, (i%5 ? item.checkpoint : 'WRONG')+'|Private note')
      else t.set(step.key, i%5<3 ? item.answer : i%5===3 ? 'UNKNOWN' : 'MISS')
    }
    t = engine(deck,t.save())
    results.push([t.save(),t.summary()])
  }
}
console.log(JSON.stringify(results))
"""
        output = subprocess.check_output(["node", "-e", script], cwd=h.ROOT, input=h.canonical(h.dataset()).encode())
        milestones = json.loads(output)
        self.assertEqual(len(milestones), 36)
        for saved, web in milestones:
            self.assertEqual(web, report.inspect_trial(saved))
        self.assertTrue(milestones[11][1]["complete"])
        self.assertFalse(milestones[23][1]["finished"])
        self.assertTrue(milestones[-1][1]["finished"])
        self.assertEqual(milestones[-1][1]["recorded"], 0)


if __name__ == "__main__":
    unittest.main()
