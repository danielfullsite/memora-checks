"""The installed command on ranked results, next to the first-result check it had before."""
import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

from memora_checks import record
from memora_checks.__main__ import main

HERE = Path(__file__).resolve().parent


class RankedCommand(unittest.TestCase):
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

    def test_markdown_demo_prints_a_pasteable_table_with_no_next_step_message(self):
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
        code, _, err = self.run_cli("--demo", "--format", "markdown", "--json")
        self.assertEqual(code, 2)
        self.assertIn("choose --json or --format markdown, not both", err)

    def test_markdown_keeps_csv_row_order_empty_ranks_and_escapes_pipes(self):
        with tempfile.TemporaryDirectory() as tmp:
            a, b, out = (Path(tmp) / name for name in ("a.jsonl", "b.jsonl", "ranked.md"))
            a.write_text("\n".join(map(json.dumps, [
                {"id": "why | now?", "relevant": ["a|b"], "retrieved": ["a|b"]},
                {"id": "stays", "relevant": ["c"], "retrieved": ["c"]},
                {"id": "unlabeled", "retrieved": ["old"]},
            ])))
            b.write_text("\n".join(map(json.dumps, [
                {"id": "stays", "relevant": ["c"], "retrieved": ["c"]},
                {"id": "unlabeled", "retrieved": ["new"]},
                {"id": "why | now?", "relevant": ["a|b"], "retrieved": []},
            ])))
            expected = "\n".join([
                "recall@1: 1.0 before, 0.5 after (2 questions); 1 worse, 0 better, 0 mixed, 0 lower",
                "",
                "| question | status | lost | gained | rank before | rank after |",
                "| --- | --- | --- | --- | --- | --- |",
                '| why \\| now? | worse | ["a\\|b"] | [] | 1 |  |',
                "| stays | same | [] | [] | 1 | 1 |",
                '| unlabeled |  | ["old"] | ["new"] |  |  |',
                "",
            ])
            code, printed, err = self.run_cli(a, b, "--k", "1", "--format", "markdown")
            self.assertEqual((code, printed, err), (1, expected, ""))
            code, printed, err = self.run_cli(a, b, "--k", "1", "--format", "markdown", "--output", out)
            self.assertEqual((code, printed, err), (1, "", ""))
            self.assertEqual(out.read_text(encoding="utf-8"), expected)
            self.assertEqual(self.run_cli(a, b, "--k=1", "--format=markdown", "--report-only")[0], 0)

    def test_markdown_candidate_table_preserves_labels_and_honors_output_and_loss_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            base, a, b, out = (Path(tmp) / name for name in ("base.jsonl", "a.jsonl", "b.jsonl", "against.md"))
            for path, retrieved in ((base, ["a"]), (a, []), (b, ["a"])):
                path.write_text(json.dumps({"id": "q", "relevant": ["a"], "retrieved": retrieved}))
            flags = (base, "--against", a, b, "--k", "1", "--labels", "A|B,C", "--format", "markdown")
            expected = "\n".join([
                f"baseline {base}, 2 candidates, 1 scored questions",
                "",
                "| candidate | recall before | recall after | worse | better | mixed | lower |",
                "| --- | --- | --- | --- | --- | --- | --- |",
                "| A\\|B | 1.0 | 0.0 | 1 | 0 | 0 | 0 |",
                "| C | 1.0 | 1.0 | 0 | 0 | 0 | 0 |",
                "",
            ])
            code, printed, err = self.run_cli(*flags)
            self.assertEqual((code, printed, err), (1, expected, ""))
            code, printed, err = self.run_cli(*flags, "--output", out, "--report-only")
            self.assertEqual((code, printed, err), (0, "", ""))
            self.assertEqual(out.read_text(encoding="utf-8"), expected)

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
