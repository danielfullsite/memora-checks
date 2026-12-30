"""The installed command on ranked results, next to the first-result check it had before."""
import contextlib
import csv
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from memora_checks import record
from memora_checks.__main__ import main

HERE = Path(__file__).resolve().parent


class RankedCommand(unittest.TestCase):
    def test_single_file_version_matches_package(self):
        import memora_checks
        from memora_checks import ranked

        self.assertEqual(ranked.__version__, memora_checks.__version__)
        code, out, err = self.run_cli("--version")
        self.assertEqual((code, out.strip(), err), (0, memora_checks.__version__, ""))
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "memora_ranked.py"
            shutil.copyfile(HERE / "memora_checks" / "ranked.py", copy)
            proc = subprocess.run([sys.executable, str(copy), "--version"], cwd=tmp,
                                  capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0)
        self.assertEqual((proc.stdout.strip(), proc.stderr), (memora_checks.__version__, ""))

    def run_cli(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            try:
                code = main([*map(str, args)])
            except SystemExit as stop:
                code = stop.code
        return code, out.getvalue(), err.getvalue()

    def test_ranked_demo_and_the_old_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, c = (Path(tmp) / name for name in ("a.jsonl", "b.jsonl", "c.json"))
            record(a, {"q": ["x"]}, lambda q: ["x", "y"])
            record(b, {"q": ["x"]}, lambda q: ["y", "z", "x"])
            code, out, _ = self.run_cli(a, b, "--k", "2", "--no-telemetry")
            self.assertEqual(code, 1)
            self.assertIn("WORSE q: lost x (rank 1 -> rank 3)", out)
            self.assertEqual(self.run_cli(a, b, "--k=3")[0], 0)
            code, _, err = self.run_cli(a, b)
            self.assertEqual(code, 2)
            self.assertIn("add --k", err)
            c.write_text(json.dumps([{"question": "q", "expected": "x", "actual": "x"}]))
            code, out, _ = self.run_cli(c, c, "--json")
            self.assertEqual((code, json.loads(out)["passed"]), (0, True))
            record(b, {"q": ["x"], "r": ["x"]}, lambda q: ["x"])
            self.assertIn("add --k", self.run_cli(b, b)[2])
        code, out, err = self.run_cli("--demo")
        self.assertIn("1 worse, 1 better", out)
        self.assertIn("github.com/danielfullsite/memora-checks", err)  # the pointer goes to stderr, never into the report
        self.assertEqual(self.run_cli("--demo", "--format", "csv")[2], "")

    def test_markdown_demo_prints_summary_and_rows_without_stderr(self):
        code, out, err = self.run_cli("--demo", "--format", "markdown")
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(out, "\n".join([
            "recall@2: 0.5 before, 0.5 after (2 questions); 1 worse, 1 better, 0 mixed, 0 lower",
            "",
            "| question | status | lost | gained | rank before | rank after |",
            "| --- | --- | --- | --- | --- | --- |",
            '| refund window? | worse | ["returns-v2"] | [] | 1 | 3 |',
            '| download an invoice? | better | [] | ["billing"] | 3 | 1 |',
            "",
        ]))

    def test_markdown_escapes_questions_and_can_write_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, report = (Path(tmp) / name for name in ("a.jsonl", "b.jsonl", "report.md"))
            question = "Refund | invoice?\nNext line"
            cases = {question: ["billing"], "Follow up": ["contact"]}
            record(a, cases, lambda q: cases[q])
            record(b, cases, lambda q: [] if q == question else cases[q])
            code, out, err = self.run_cli(a, b, "--k", "1", "--format", "markdown", "--output", report)
            self.assertEqual((code, out, err), (1, "", ""))
            self.assertEqual(report.read_text(encoding="utf-8").splitlines()[-2:], [
                r'| Refund \| invoice? Next line | worse | ["billing"] | [] | 1 |  |',
                '| Follow up | same | [] | [] | 1 | 1 |',
            ])

    def test_markdown_against_prints_the_candidate_table(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, candidate = (Path(tmp) / name for name in ("base.jsonl", "candidate.jsonl"))
            cases = {"Refund?": ["returns"]}
            record(base, cases, lambda q: ["returns"])
            record(candidate, cases, lambda q: [])
            code, out, err = self.run_cli(
                base, "--against", candidate, "--labels", "Trial | A", "--k", "1", "--format", "markdown",
            )
            self.assertEqual((code, err), (1, ""))
            self.assertEqual(out.splitlines(), [
                f"baseline {base}, 1 candidates, 1 scored questions",
                "",
                "| candidate | recall before | recall after | worse | better | mixed | lower |",
                "| --- | --- | --- | --- | --- | --- | --- |",
                r"| Trial \| A | 1.0 | 0.0 | 1 | 0 | 0 | 0 |",
            ])

    def test_json_and_markdown_are_mutually_exclusive(self):
        code, out, err = self.run_cli("--demo", "--json", "--format", "markdown")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("choose --json or --format markdown, not both", err)

    def test_demo_json_prints_the_result_as_json(self):
        code, out, err = self.run_cli("--demo", "--json")
        result = json.loads(out)
        self.assertEqual((code, err), (0, ""))
        self.assertEqual((result["k"], result["scored"]), (2, 2))
        self.assertEqual(result["worse"][0]["lost"], [{"source": "returns-v2", "before": 1, "after": 3}])

    def test_csv_preserves_question_order_and_exact_ranked_cells(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = (Path(tmp) / name for name in ("a.jsonl", "b.jsonl"))
            question, source = 'How, "exactly"?\nNext', 'v,2'
            cases = {question: [source], "unchanged": ["x"]}
            record(a, cases, lambda q: [source] if q == question else ["x"])
            record(b, cases, lambda q: [None, source] if q == question else ["x"])
            code, out, _ = self.run_cli(a, b, "--k", "1", "--format", "csv")
            self.assertEqual(code, 1)
            self.assertEqual(list(csv.reader(io.StringIO(out))), [
                ["question", "status", "lost_ids", "gained_ids", "rank_before", "rank_after"],
                [question, "worse", '["v,2"]', '[]', "1", "2"],
                ["unchanged", "same", '[]', '[]', "1", "1"],
            ])
            self.assertEqual(self.run_cli(a, b, "--k=1", "--format=csv", "--report-only")[0], 0)
            self.assertEqual(self.run_cli(a, b, "--k=1", "--format=csv", "--json")[0], 2)

    def test_html_report_is_one_file_with_both_sides_and_marks(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, out = (Path(tmp) / name for name in ("a.jsonl", "b.jsonl", "report.html"))
            record(a, {"refund <1>?": ["returns"], "invoice?": ["billing"], "free?": []}, lambda q: {"refund <1>?": ["returns", "faq"], "invoice?": ["faq", "home"], "free?": ["x"]}[q])
            record(b, {"refund <1>?": ["returns"], "invoice?": ["billing"], "free?": []}, lambda q: {"refund <1>?": ["old", "faq"], "invoice?": ["billing", "faq"], "free?": ["y"]}[q])
            code, printed, _ = self.run_cli(a, b, "--k", "2", "--format", "html", "--output", out)
            self.assertEqual((code, printed), (1, ""))
            html = out.read_text(encoding="utf-8")
            self.assertTrue(html.startswith("<!doctype html>"))
            self.assertNotIn("<script", html)
            self.assertIn("refund &lt;1&gt;?", html)                      # escaped question
            self.assertIn('class="tag">worse</span>refund &lt;1&gt;?', html)
            self.assertIn('class="tag">better</span>invoice?', html)
            self.assertIn('<li class="hit" title="rank 1">returns</li>', html)   # relevant source marked, before side
            self.assertIn("lost returns (rank 1 → not returned)", html)
            self.assertIn("All 3 questions", html)
            self.assertEqual(self.run_cli(a, b, "--k=2", "--format=html")[0], 2)          # needs --output
            self.assertEqual(self.run_cli(a, b, "--k=2", "--format=html", "--output", out, "--json")[0], 2)
            self.assertEqual(self.run_cli("--demo", "--format", "html", "--output", out)[0], 0)
            demo = out.read_text(encoding="utf-8")  # A source past k has a rank. "Not returned" is for one that is gone.
            self.assertIn("lost returns-v2 (rank 1 → rank 3)", demo)
            self.assertIn("found billing (rank 3 → rank 1)", demo)
            self.assertIn("refund window?", out.read_text(encoding="utf-8"))

    def test_against_puts_several_candidates_side_by_side(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, l12, bge, out = (Path(tmp) / name for name in ("base.jsonl", "l12.jsonl", "bge.jsonl", "r.html"))
            q = {"refund?": ["returns"], "invoice?": ["billing"], "hours?": ["about"]}
            record(base, q, lambda s: {"refund?": ["returns", "faq"], "invoice?": ["faq", "home"], "hours?": ["about", "x"]}[s])
            record(l12, q, lambda s: {"refund?": ["old", "faq"], "invoice?": ["billing", "faq"], "hours?": ["about", "x"]}[s])
            record(bge, q, lambda s: {"refund?": ["old", "faq"], "invoice?": ["faq", "home"], "hours?": ["x", "about"]}[s])
            code, text, _ = self.run_cli(base, "--against", l12, bge, "--k", "2")
            self.assertEqual(code, 1)
            lines = text.splitlines()
            self.assertIn("2 candidates, 3 scored questions", lines[0])
            self.assertTrue(lines[2].startswith("l12") and "0.6667 to 0.6667" in lines[2])
            self.assertTrue(lines[3].startswith("bge") and "0.6667 to 0.3333" in lines[3])
            self.assertIn("worse in every candidate: 1: refund?", text)
            self.assertIn("bge:\n  WORSE refund?: lost returns (rank 1 -> not returned)", text)
            code, text, _ = self.run_cli(base, "--against", l12, bge, "--k=2", "--format=csv", "--labels", "L12,BGE", "--max-lost", "1")
            self.assertEqual(code, 0)
            self.assertEqual(text.splitlines()[1], '"L12","0.6667","0.6667","1","1","0","0"')
            code, text, _ = self.run_cli(base, "--against", l12, "--k=2", "--json", "--report-only")
            self.assertEqual((code, json.loads(text)["candidates"][0]["label"]), (0, "l12"))
            code, _, _ = self.run_cli(base, "--against", l12, bge, "--k=2", "--format=html", "--output", out, "--report-only")
            html = out.read_text(encoding="utf-8")
            self.assertEqual((code, html.count("<hr>"), html.count("base.jsonl vs")), (0, 2, 2))
            self.assertIn("against 2 candidates", html)
            self.assertEqual(self.run_cli(base, l12, "--against", bge, "--k=2")[0], 2)          # baseline and after both given
            code, _, err = self.run_cli(base, "--against", l12, bge, "--k=2", "--labels", "one")
            self.assertEqual((code, "one distinct name" in err), (2, True))

    def test_csv_does_not_label_variable_or_unscored_questions_as_same(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b = Path(tmp) / "before", Path(tmp) / "after.jsonl"
            a.mkdir()
            for path, head in [(a / "1.jsonl", "x"), (a / "2.jsonl", "z"), (b, "x")]:
                rows = [{"id": "unstable", "relevant": ["x"], "retrieved": [head]},
                        {"id": "unlabeled", "retrieved": ["x"]}]
                path.write_text("\n".join(map(json.dumps, rows)))
            code, out, _ = self.run_cli(a, b, "--k=1", "--format=csv")
            self.assertEqual(code, 0)
            self.assertEqual(list(csv.reader(io.StringIO(out)))[1:], [
                ["unstable", "", "[]", "[]", "", "1"], ["unlabeled", "", "[]", "[]", "", ""],
            ])

    def test_partial_drops_across_runs(self):
        """A drop from 6 of 6 runs to 2 of 6 used to pass as "0 worse"."""
        def write(folder, hits, runs):
            folder.mkdir()
            for i in range(runs):
                row = {"id": "refund?", "relevant": ["policy"], "retrieved": ["policy" if i < hits else "faq"]}
                (folder / f"{i}.jsonl").write_text(json.dumps(row))
        cases = [  # hits and runs before, hits and runs after, exit code, listed as weaker
            (6, 6, 2, 6, 1, False), (3, 3, 0, 3, 1, False), (5, 5, 1, 5, 1, False), (8, 8, 3, 8, 1, False),
            (10, 10, 5, 10, 1, False), (2, 2, 0, 1, 1, False), (3, 3, 1, 3, 0, True), (2, 2, 1, 2, 0, True),
            (10, 10, 7, 10, 0, True), (3, 5, 2, 5, 0, True), (2, 3, 2, 3, 0, False), (2, 6, 6, 6, 0, False),
        ]
        for old, runs_old, new, runs_new, expected, weaker in cases:
            with self.subTest(before=(old, runs_old), after=(new, runs_new)), tempfile.TemporaryDirectory() as tmp:
                a, b = Path(tmp) / "a", Path(tmp) / "b"
                write(a, old, runs_old)
                write(b, new, runs_new)
                code, out, _ = self.run_cli(a, b, "--k=1")
                self.assertEqual((code, "WEAKER refund?: policy" in out), (expected, weaker), out)
                self.assertEqual(f"in {old} of {runs_old} runs before, {new} of {runs_new} after" in out, bool(expected or weaker))

    def test_the_one_file_example_is_the_same_code(self):
        example = HERE.parent / "examples" / "ranked" / "ranked_diff.py"
        self.assertEqual(example.read_bytes(), (HERE / "memora_checks" / "ranked.py").read_bytes())

    def test_friendlier_error_when_question_order_differs(self):
        with tempfile.TemporaryDirectory() as tmp:
            baseline = Path(tmp) / "baseline.json"
            candidate = Path(tmp) / "candidate.json"
            baseline.write_text(json.dumps([
                {"question": "First?", "expected": "a", "actual": "a"},
                {"question": "Second?", "expected": "b", "actual": "b"},
                {"question": "Third?", "expected": "c", "actual": "c"},
            ]))
            candidate.write_text(json.dumps([
                {"question": "First?", "expected": "a", "actual": "a"},
                {"question": "Third?", "expected": "c", "actual": "c"},
                {"question": "Second?", "expected": "b", "actual": "b"},
            ]))

            code, _, err = self.run_cli(
                baseline,
                candidate,
                "--no-telemetry",
            )

            self.assertEqual(code, 2)
            self.assertIn("index 1", err)
            self.assertIn('"Second?"', err)
            self.assertIn('"Third?"', err)

    def test_baseline_from_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp)
            results = repo / "results.jsonl"
            record(results, {"q": ["x"]}, lambda q: ["x", "y"])
            git = ["git", "-C", tmp, "-c", "user.email=t@example.com", "-c", "user.name=T"]
            subprocess.run([*git, "init", "-q"], check=True)
            subprocess.run([*git, "add", "results.jsonl"], check=True)
            subprocess.run([*git, "commit", "-qm", "baseline"], check=True)
            record(results, {"q": ["x"]}, lambda q: ["y", "z", "x"])
            code, out, _ = self.run_cli("--baseline-from-git", "HEAD", results, "--k=2")
            self.assertEqual(code, 1)
            self.assertIn("WORSE q: lost x (rank 1 -> rank 3)", out)

    def test_baseline_from_git_reads_names_that_git_quotes(self):
        with tempfile.TemporaryDirectory() as tmp:
            results = Path(tmp) / "evaluación" / "résultats [1].jsonl"
            results.parent.mkdir()
            record(results, {"q": ["x"]}, lambda q: ["x", "y"])
            git = ["git", "-C", tmp, "-c", "user.email=t@example.com", "-c", "user.name=T"]
            subprocess.run([*git, "init", "-q"], check=True)
            subprocess.run([*git, "add", "."], check=True)
            subprocess.run([*git, "commit", "-qm", "baseline"], check=True)
            record(results, {"q": ["x"]}, lambda q: ["y", "z", "x"])
            code, out, err = self.run_cli("--baseline-from-git", "HEAD", results, "--k=2")
            self.assertEqual((code, err), (1, ""))
            self.assertIn("WORSE q: lost x (rank 1 -> rank 3)", out)

    def test_baseline_from_git_reads_the_right_file_inside_a_git_hook(self):
        with tempfile.TemporaryDirectory() as tmp:
            top, results = Path(tmp) / "results.jsonl", Path(tmp) / "data" / "results.jsonl"
            results.parent.mkdir()
            record(top, {"q": ["x"]}, lambda q: ["y", "z", "x"])
            record(results, {"q": ["x"]}, lambda q: ["x", "y"])
            git = ["git", "-C", tmp, "-c", "user.email=t@example.com", "-c", "user.name=T"]
            subprocess.run([*git, "init", "-q"], check=True)
            subprocess.run([*git, "add", "."], check=True)
            subprocess.run([*git, "commit", "-qm", "baseline"], check=True)
            record(results, {"q": ["x"]}, lambda q: ["y", "z", "x"])
            with mock.patch.dict(os.environ, {"GIT_DIR": str(Path(tmp) / ".git")}):
                code, out, err = self.run_cli("--baseline-from-git", "HEAD", results, "--k=2")
            self.assertEqual((code, err), (1, ""))
            self.assertIn("WORSE q: lost x (rank 1 -> rank 3)", out)

    def test_reads_bom_unicode_line_separators_and_crlf(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / "base.jsonl"
            bom = Path(tmp) / "bom.jsonl"
            sep = Path(tmp) / "sep.jsonl"
            crlf = Path(tmp) / "crlf.jsonl"

            row = {"id": "What changed?", "relevant": ["notes"], "retrieved": ["notes"]}
            base.write_text(json.dumps(row) + "\n", encoding="utf-8")
            bom.write_bytes(b"\xef\xbb\xbf" + base.read_bytes())

            code_base, out_base, _ = self.run_cli(base, base, "--k", "5", "--no-telemetry")
            code_bom, out_bom, _ = self.run_cli(bom, base, "--k", "5", "--no-telemetry")
            self.assertEqual((code_base, code_bom), (0, 0))
            self.assertEqual(out_bom, out_base)

            record(sep, {"What changed\u2028in v2?": ["notes"]}, lambda q: ["notes"])
            code_sep, out_sep, err_sep = self.run_cli(sep, sep, "--k", "5", "--no-telemetry")
            self.assertEqual(code_sep, 0, err_sep)
            self.assertIn("(1 questions)", out_sep)

            crlf.write_bytes((json.dumps(row) + "\r\n\r\n").encode("utf-8"))
            code_crlf, out_crlf, err_crlf = self.run_cli(crlf, base, "--k", "5", "--no-telemetry")
            self.assertEqual(code_crlf, 0, err_crlf)
            self.assertEqual(out_crlf, out_base)

    def test_mismatched_questions_report_missing_counts_examples_and_common_hint(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, subset = (Path(tmp) / name for name in ("a.jsonl", "b.jsonl", "subset.jsonl"))
            q_first = 'only in "first"\nline 2'
            q_second = "only in 'second'"
            record(a, {"shared": ["x"], q_first: ["x"], "later first": ["x"]}, lambda q: ["x"])
            record(b, {"shared": ["x"], q_second: ["x"]}, lambda q: ["x"])
            record(subset, {"shared": ["x"]}, lambda q: ["x"])

            code, out, err = self.run_cli(a, b, "--k", "1")
            self.assertEqual((code, out), (2, ""))
            self.assertEqual(
                err.strip(),
                "Cannot compare: the two runs do not hold the same questions: "
                f"2 only in the first (such as {json.dumps(q_first)}), "
                f"1 only in the second (such as {json.dumps(q_second)}). "
                "Use --common to compare the ones they share",
            )

            code, out, err = self.run_cli(a, subset, "--k", "1")
            self.assertEqual((code, out), (2, ""))
            self.assertEqual(
                err.strip(),
                "Cannot compare: the two runs do not hold the same questions: "
                f"2 only in the first (such as {json.dumps(q_first)}), "
                "0 only in the second. "
                "Use --common to compare the ones they share",
            )


if __name__ == "__main__":
    unittest.main()
