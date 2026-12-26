"""Regression tests for paired scoring, frozen results and the private-data boundary."""

import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
import zipfile
from unittest.mock import patch

import run


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = run.study()

    def test_published(self):
        run.artifacts(self.rows)
        self.assertEqual(len(self.rows), 96)
        self.assertEqual(self.rows[1], dict(
            model="mpnet", corpus="all", n=3672, k=6, before=2217, after=2244,
            lost=303, gained=330, initial_lost=318, recovered=170, same_doc=156, missing=148))

    def test_download(self):
        names = ["explorer.html", "recovery.svg", "results.csv"]
        with zipfile.ZipFile(run.HERE / "memora-lab-01.zip") as archive:
            self.assertEqual(archive.namelist(), names)
            for name in names:
                source = (run.HERE / name).read_text(encoding="utf-8")
                self.assertEqual(archive.read(name), source.encode("utf-8"))

    def test_aggregation(self):
        for model in run.MODELS:
            for k in run.DEPTHS:
                pooled, *sets = [r for r in self.rows if r["model"] == model and r["k"] == k]
                self.assertEqual(pooled["corpus"], "all")
                for field in pooled.keys() - {"corpus", "model", "k"}:
                    self.assertEqual(pooled[field], sum(r[field] for r in sets))

    def test_invariants(self):
        for model in run.MODELS:
            for corpus in ("all", *run.SIZES):
                items = [r for r in self.rows if r["model"] == model and r["corpus"] == corpus]
                self.assertEqual([r["k"] for r in items], list(run.DEPTHS))
                self.assertEqual(items[0]["recovered"], 0)
                for r in items:
                    self.assertEqual(r["after"], r["before"] - r["lost"] + r["gained"])
                    self.assertEqual(r["initial_lost"], items[0]["lost"])
                    self.assertEqual(r["missing"] + r["recovered"], r["initial_lost"])
                    self.assertLessEqual(r["same_doc"], r["recovered"])
                    self.assertLessEqual(r["missing"], r["lost"])
                for key in ("same_doc", "recovered", "before", "after"):
                    values = [r[key] for r in items]
                    self.assertEqual(values, sorted(values))

    def test_drift_fails(self):
        with self.assertRaisesRegex(ValueError, "results.csv"):
            run.artifacts([{**self.rows[0], "gained": 1}, *self.rows[1:]])
        with self.assertRaisesRegex(ValueError, "data array"):
            run.embed("const data=[];\nconst data=[];", self.rows)
        with patch.object(Path, "read_bytes", return_value=b"[]"):
            with self.assertRaisesRegex(ValueError, "changed data"):
                run.frozen()


class LocalTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / "private-name"
        self.row = dict(id="private-id", relevant=["private-gold"],
                        retrieved=list("abcdef"), question="private-question")

    def compare(self, *rows):
        data = "\n".join(json.dumps(r) for r in rows)
        self.path.write_text(data, encoding="utf-8")
        return run.custom(self.path, self.path, 6)

    def test_shuffled_example(self):
        result = run.custom(run.HERE / "before.jsonl", run.HERE / "after.jsonl", 6)
        self.assertEqual(result, dict(k=6, n=5, before=4, after=3, lost=2, gained=1,
                                      initial_lost=3, recovered=2, same_doc=1, missing=1))

    def test_identity_and_empty_denominator(self):
        result = self.compare(self.row)
        self.assertEqual(result["initial_lost"], 0)
        self.assertIn("n/a", run.summary(result, "local"))

    def test_counts_queries_once(self):
        hit = run.measure([({"a", "b"}, "abxyzu", "xyzuba")], 6)
        self.assertEqual(hit["same_doc"], 1)
        self.assertEqual(hit["recovered"], 1)

    def test_malformed_runs(self):
        for rows in ([], [self.row, self.row], [None], [{"id": 1}]):
            with self.assertRaises(ValueError):
                self.compare(*rows)
        for bad in (dict(id=" "), dict(relevant=[]), dict(relevant=["a", "a"]),
                    dict(retrieved=list("abcde")), dict(retrieved=list("aabcde")),
                    dict(retrieved=[1, 2, 3, 4, 5, 6])):
            with self.assertRaises(ValueError):
                self.compare({**self.row, **bad})

    def test_different_cohorts_and_judgments(self):
        other = self.path.with_name("other")
        self.compare(self.row)
        for field in (dict(id="changed"), dict(relevant=["changed"])):
            other.write_text(json.dumps({**self.row, **field}), encoding="utf-8")
            with self.assertRaises(ValueError):
                run.custom(self.path, other, 6)

    def test_private_cli(self):
        tokens = ["run.py", "--before", str(self.path), "--after", str(self.path)]
        for text, extra, code in ((json.dumps(self.row), [], 0),
                                  ('{"id":"private-id","id":"B"}', [], 1),
                                  ("private-invalid", [], 1),
                                  ("", ["--write"], 2)):
            self.path.write_text(text, encoding="utf-8")
            out = io.StringIO()
            with patch.object(sys, "argv", tokens + extra), patch.object(run, "study") as study, \
                    contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                if code:
                    with self.assertRaises(SystemExit) as caught:
                        run.main()
                    self.assertEqual(caught.exception.code, code)
                else:
                    run.main()
                    self.assertIn("Local comparison", out.getvalue())
                study.assert_not_called()
            self.assertNotIn("private", out.getvalue())
            self.assertEqual(self.path.read_text(encoding="utf-8"), text)
