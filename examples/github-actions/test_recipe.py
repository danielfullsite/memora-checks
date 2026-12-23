# SPDX-License-Identifier: Apache-2.0
"""Run the workflow's own shell steps against a small app in a temporary repository."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parents[1] / "python"
APP = '''
import re
DOCS = {docs}
def search(question, limit):
    words = set(re.findall("[a-z]+", question.lower()))
    score = lambda name: len(words & set(DOCS[name].split()))
    return [{{"source": n}} for n in sorted(DOCS, key=score, reverse=True) if score(n)][:limit]
'''
GOOD = {"refunds.md": "refund window days", "billing.md": "download invoice"}


def steps():
    text = (HERE / "retrieval-check.yml").read_text(encoding="utf-8")
    blocks = re.findall(r"        run: \|\n((?:          .*\n|\n)+)", text)
    return [textwrap.dedent(block) for block in blocks]


class Recipe(unittest.TestCase):
    def run_change(self, docs, installed=False):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        repo, temp = root / "repo", root / "temp"
        repo.mkdir(), temp.mkdir()
        git = lambda *a: subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *a], cwd=repo, check=True, capture_output=True
        )
        git("init", "-b", "main")
        app = repo / ("src/my_app.py" if installed else "my_app.py")
        app.parent.mkdir(exist_ok=True)
        app.write_text(APP.format(docs=GOOD))
        (repo / "requirements.txt").write_text("-e .\n" if installed else "")
        if installed:
            (repo / "pyproject.toml").write_text('[project]\nname = "my-app"\nversion = "1"\n')
        git("add", "."), git("commit", "-m", "base"), git("switch", "-c", "change")
        app.write_text(APP.format(docs=docs))
        for name in ("retrieval_check.py", "retrieval_questions.json"):
            shutil.copy(HERE / name, repo)
        git("add", "."), git("commit", "-m", "change"), git("switch", "main")
        git("merge", "--no-ff", "-m", "merge", "change")
        summary = root / "summary.md"
        env = {**os.environ, "RUNNER_TEMP": str(temp), "GITHUB_STEP_SUMMARY": str(summary)}
        env["PATH"] = f"{Path(sys.executable).parent}{os.pathsep}{env['PATH']}"
        first, second = (s.replace("memora-checks==0.1.7", str(PACKAGE)) for s in steps())
        bash = ["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c"]
        subprocess.run([*bash, first], cwd=repo, env=env, check=True, capture_output=True)
        result = subprocess.run([*bash, second], cwd=repo, env=env, capture_output=True, text=True)
        self.assertEqual(len((temp / "before.jsonl").read_text().splitlines()), len(json.loads((repo / "retrieval_questions.json").read_text())))
        return result, summary.read_text()

    def test_a_lost_source_fails_and_is_named(self):
        result, summary = self.run_change({**GOOD, "refunds.md": "returns policy"})
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertIn("WORSE What is the refund window?: lost refunds.md", result.stdout)
        self.assertIn("WORSE", summary)

    def test_each_side_installs_its_own_copy_of_the_app(self):
        result, _ = self.run_change({**GOOD, "refunds.md": "returns policy"}, installed=True)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("lost refunds.md", result.stdout)

    def test_a_harmless_change_passes(self):
        result, _ = self.run_change({**GOOD, "new.md": "shipping"})
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("0 worse", result.stdout)


if __name__ == "__main__":
    unittest.main()
