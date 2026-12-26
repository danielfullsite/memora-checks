# SPDX-License-Identifier: Apache-2.0
import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from compare import main

HERE = Path(__file__).resolve().parent
BEFORE, AFTER = HERE / "before.jsonl", HERE / "after.jsonl"
ROW = dict(user_input="private query", reference_context_ids=[0, "private source"],
           retrieved_context_ids=["0", "private source"])


def contents(rows):
    return rows if isinstance(rows, str) else "".join(json.dumps(row) + "\n" for row in rows)


class RagasBridge(unittest.TestCase):
    def check(self, code, before=None, after=None, k=2, locations=False, same=False):
        out, err = io.StringIO(), io.StringIO()
        args = [str(BEFORE), str(BEFORE if same else AFTER), "--k", str(k)]
        if locations:
            args.append("--locations")
        with redirect_stdout(out), redirect_stderr(err):
            try:
                if before is None:
                    status = main(args)
                else:
                    streams = [io.StringIO(contents(rows)) for rows in (before, after)]
                    with patch.object(Path, "open", side_effect=streams):
                        status = main(args)
            except SystemExit as exc:
                status = exc.code
        self.assertEqual(code, status, err.getvalue())
        self.assertNotIn("private", out.getvalue() + err.getvalue())
        if code == 2:
            self.assertEqual("", out.getvalue())
        return out.getvalue()

    def test_shuffled_demo(self):
        output = self.check(1)
        self.assertIn("mean ID recall@2 0.6667 -> 0.6667", output)
        self.assertIn("losing a source 2 | gaining a source 2 | both 1", output)
        self.assertNotIn("line", output)
        self.assertIn("before line 3 / after line 1 | lost | rank 1 -> 3", self.check(1, locations=True))
        self.assertIn("1.0000 -> 1.0000", self.check(0, k=3))

    def test_partial_loss_and_reverse(self):
        changed = dict(ROW, retrieved_context_ids=[0, "private other"])
        output = self.check(1, [ROW], [changed], locations=True)
        self.assertIn("1.0000 -> 0.5000", output)
        self.assertIn("rank 2 -> -", output)
        self.assertIn("0.5000 -> 1.0000", self.check(0, [changed], [ROW]))

    def test_swap_alone_triggers_review(self):
        a = dict(ROW, retrieved_context_ids=[0, "other"])
        b = dict(ROW, retrieved_context_ids=["private source", "other"])
        self.assertIn("both 1", self.check(1, [a], [b]))

    def test_opaque_keys_and_repeated_prompts(self):
        a, b = dict(ROW, case_id=0), dict(ROW, case_id="private case")
        self.check(0, [a, b], [b, a])
        self.check(2, [a], [dict(a, user_input="changed")])
        del a["user_input"]
        self.check(0, [a], [dict(a, case_id="0")])

    def test_reject_missing_ambiguous_or_inconsistent_samples(self):
        for rows in ([], [ROW, ROW], [dict(ROW, user_input="changed")],
                     [dict(ROW, reference_context_ids=["other"])], [dict(ROW, run="before")],
                     [dict(ROW, case_id=True)], [dict(ROW, user_input=" ")],
                     [dict(ROW, reference_context_ids=[])], [dict(ROW, retrieved_context_ids=None)],
                     [{"user_input": "private query"}], '["private"]', '{"user_input":"private","user_input":"x"}',
                     '{"private":'):
            with self.subTest(rows=rows):
                self.check(2, [ROW], rows)
        self.check(2, same=True)
        self.check(2, k=0)

    def test_invalid_rankings(self):
        for ids in ([], [1], ["a", "a"], [1, "1"], ["a", " "], ["a", False], ["a", None],
                    ["a", 3.5], ["a", []], ["a", " b"], "ab"):
            with self.subTest(ids=ids):
                self.check(2, [dict(ROW, retrieved_context_ids=ids)], [ROW])


if __name__ == "__main__":
    unittest.main()
