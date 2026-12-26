# SPDX-License-Identifier: Apache-2.0
"""memora-checks seed: the questions to check, from a log of what people asked. Synthetic data only."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from memora_checks.seed import pick, read

LOG = (["how do I return an item?"] * 5 + ["How do I return an item"] * 2 + ["refund window?"] * 4
       + ["how do I cancel my order?"] * 3 + ["how do I change my address?"] * 3 + ["how do I track a parcel?"] * 2
       + ["download an invoice"] * 2 + ["is shipping free?", "ok", "my email is ana@example.com help",
          "order 123456789 where is it", "call me at +52 81 1234 5678", "https://x.test/a?token=abc"])


class Pick(unittest.TestCase):
    def test_most_asked_first_and_not_all_alike(self):
        picked = pick(LOG, 4)
        self.assertEqual([p["question"] for p in picked][:2], ["how do I return an item?", "refund window?"])
        self.assertEqual(picked[0]["asked"], 7)                      # case and trailing ? folded together
        openings = [" ".join(p["question"].lower().split()[:2]) for p in picked]
        self.assertLessEqual(openings.count("how do"), 2)           # at most two picks per opening
        self.assertIn("download an invoice", [p["question"] for p in picked])

    def test_drops_what_looks_personal_and_too_short(self):
        texts = [p["question"] for p in pick(LOG + ["ref ABC123456789 status", "my api_key: zzzzzzzzzz", "sk-abcdefghijklmnop"], 50, 1)]
        for bad in ("ana@example.com", "123456789", "+52 81", "token=abc", "api_key", "sk-abc"):
            self.assertFalse(any(bad in t for t in texts), bad)
        self.assertNotIn("ok", texts)
        self.assertIn("is shipping free?", texts)                     # asked once, kept with min_asked=1
        self.assertNotIn("is shipping free?", [p["question"] for p in pick(LOG, 50)])  # default needs two asks

    def test_drops_anything_shaped_like_an_access_string(self):
        shaped = ["access_token=abcdef12", "client_secret: qwertyuiop", "my password is hunter22", "Authorization: Basic dXNlcjpwYXNz",
                  "ghp_abcdefghijklmnopqrstuv is mine", "use hf_abcdefghijklmnop please", "gsk_abcdefghijklmnop", "xoxb-1234567890-abc",
                  "github_pat_abcdefghijklmnop", "AIzaSyAbcdefghijklmnopqrstu", "AKIAABCDEFGHIJKLMNOP", "why eyJhbGciOiJIUzI1NiJ9 fails",
                  '{"password":"hunter22"}', "Bearer a1b2c3d4e5f6g7h8", "bearer AbCdEfGhIjKlMnOp"]
        self.assertEqual([p["question"] for p in pick(shaped * 2, 50, 1)], [])
        fine = ["how do I reset my password?", "what is a token in your pricing?", "where is the secret menu?", "bearer of bad news policy"]
        self.assertEqual(len(pick(fine * 2, 50, 1)), 4)

    def test_fills_when_openings_run_out(self):
        self.assertEqual(len(pick(["how do I a?", "how do I b?", "how do I c?", "how do I d?"], 4, 1)), 4)

    def test_rejects_bad_count(self):
        with self.assertRaises(ValueError):
            pick(LOG, 0)
        with self.assertRaises(ValueError):
            pick(LOG, 3, 0)


class Read(unittest.TestCase):
    def test_semicolon_csv_and_other_delimiters(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "log.csv"
            path.write_text('question;user\nHow do I get a refund;1\n"Refund; how long?";2\n', encoding="utf-8")
            self.assertEqual(read(path), ["How do I get a refund", "Refund; how long?"])
            path.write_text('"user";"msg"\n1;"A, B; or C?"\n', encoding="utf-8")
            self.assertEqual(read(path, "msg"), ["A, B; or C?"])
            path.write_text('question,"user;id"\nRefund; how long?,1\n', encoding="utf-8")
            self.assertEqual(read(path), ["Refund; how long?"])
            tab = path.with_suffix(".tsv")
            tab.write_text("question\tuser\nRefund; how long?\t1\n", encoding="utf-8")
            self.assertEqual(read(tab), ["Refund; how long?"])

    def test_every_format(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            (d / "a.jsonl").write_text('{"query": "one two?"}\n{"other": 1}\n{"query": "three four?"}\n', encoding="utf-8")
            (d / "b.json").write_text(json.dumps({"rows": [{"question": "five six?"}, {"text": "seven eight?"}]}), encoding="utf-8")
            (d / "c.csv").write_text("ts,prompt\n1,nine ten?\n2,\n", encoding="utf-8")
            (d / "d.txt").write_text("eleven twelve?\n\nthirteen\n", encoding="utf-8")
            (d / "e.jsonl").write_text('{"msg": "custom field"}\n', encoding="utf-8")
            self.assertEqual(read(d / "a.jsonl"), ["one two?", "three four?"])
            self.assertEqual(read(d / "b.json"), ["five six?", "seven eight?"])
            self.assertEqual(read(d / "c.csv"), ["nine ten?"])
            self.assertEqual(read(d / "d.txt"), ["eleven twelve?", "", "thirteen"])
            self.assertEqual(read(d / "e.jsonl", "msg"), ["custom field"])
            with self.assertRaisesRegex(ValueError, "no column"):
                read(d / "c.csv", "nope")


class Command(unittest.TestCase):
    def go(self, *args):
        done = subprocess.run([sys.executable, "-m", "memora_checks", *map(str, args)], capture_output=True, text=True,
                              cwd=Path(__file__).resolve().parent)
        return done.returncode, done.stdout, done.stderr

    def test_prints_or_writes_one_question_per_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "queries.jsonl"
            log.write_text("".join(json.dumps({"query": q}) + "\n" for q in LOG), encoding="utf-8")
            code, out, err = self.go("seed", log, "--count", "3")
            self.assertEqual(code, 0, err)
            self.assertEqual(out.splitlines()[0], "how do I return an item?")
            self.assertEqual(len(out.splitlines()), 3)
            self.assertIn("queries read", err)
            self.assertNotIn("example.com", out + err)
            target = Path(tmp) / "questions.txt"
            code, out, err = self.go("seed", log, "--out", target)
            self.assertEqual((code, out), (0, ""))
            self.assertEqual(len(target.read_text(encoding="utf-8").splitlines()), 6)
            code, _, _ = self.go("seed", log, "--out", target, "--min-asked", "1")
            self.assertEqual((code, len(target.read_text(encoding="utf-8").splitlines())), (0, 7))
            self.assertIn("memora-checks init --questions", err)
            empty = Path(tmp) / "empty.jsonl"
            empty.write_text('{"foo": "bar"}\n', encoding="utf-8")
            code, _, err = self.go("seed", empty)
            self.assertEqual(code, 2)
            self.assertIn("--field", err)


if __name__ == "__main__":
    unittest.main()
