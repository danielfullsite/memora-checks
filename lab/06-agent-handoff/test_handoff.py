"""Protocol tests only. All agent outputs below are fixtures."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import handoff as h
import panel


class HandoffTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.tmp = Path(folder.name)
        self.tasks = h.dataset()["tasks"]
        self.case = self.tasks[0]
        self.row = dict(version=h.VERSION, task=self.case["id"], sender="Claude", recipient="ChatGPT",
                        source="84|Test note", full="116", received="UNKNOWN")
        self.path = self.write(self.row)

    def write(self, row):
        path = self.tmp / f"{len(list(self.tmp.iterdir()))}.json"
        path.write_text(json.dumps(row), encoding="utf-8")
        return path

    def test_parallel_keys(self):
        key = {"parcel": ("84", "116"), "studio": ("KL", "L"), "returns": ("115", "BOTH"),
               "queue": ("43", "42"), "review": ("REED", "OWNER"), "control": ("105", "70")}
        self.assertEqual(len(self.tasks), len(key)*2)
        for t in self.tasks:
            name, lang = t["id"].split("-")
            self.assertIn(lang, ("en", "es"))
            self.assertEqual(lang, t["lang"])
            self.assertEqual((t["checkpoint"], t["answer"]), key[name])

    def test_same_update_only_context_varies(self):
        for t in self.tasks:
            before, after = t["finish"].split(h.PLACEHOLDER)
            record = t["start"].split("\n\n")[1]
            self.assertEqual(t["full"], before + record + after)
            self.assertNotIn(after.strip(), t["start"])
            self.assertNotIn(t["why"], t["full"])
            self.assertIn("UNKNOWN", before)
            note = "Solo $& solución 😀 {{NOTE}}"
            prompt = h.receiver_prompt(t, "SECRET|" + note)
            self.assertEqual(prompt, before + note + after)
            self.assertNotIn("SECRET", prompt)

    def test_unicode_length(self):
        self.assertEqual(len(h.split_source("7|" + "😀"*160)[1]), 160)

    def test_bad_source(self):
        for bad in ["7", "|a", "A|", "A|a|b", "7| a", "7|a ", "8|a\nb", "a|a", "7|ñ"*2,
                    "A|a\t", "7|a\u200db", "7|" + "á"*161, "A|a\u2028b"]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                h.split_source(bad)

    def test_all_transitions_and_separate_checkpoint(self):
        for full, received, label in [("116", "116", "kept"), ("116", "116.", "lost"),
                                      ("UNKNOWN", "116", "gained"), ("115", "UNKNOWN", "both_wrong")]:
            r = h.evaluate(self.case, dict(self.row, full=full, received=received, source="30|Test"))
            self.assertEqual(r["outcome"], label)
            self.assertFalse(r["checkpoint_ok"])
            self.assertEqual(r["unknown_received"], received == "UNKNOWN")
            self.assertEqual(r["unknown_full"], full == "UNKNOWN")

    def test_loss_denominator(self):
        values = [("116", "116"), ("116", "UNKNOWN"), ("0", "116"), ("0", "0")]
        c = h.counts([h.evaluate(self.case, dict(self.row, full=a, received=b)) for a, b in values])
        self.assertEqual(c["loss_rate"], .5)
        self.assertEqual(c["full_correct"], c["received_correct"])
        self.assertEqual(c["lost"], 1)
        self.assertEqual(c["gained"], 1)
        self.assertIsNone(h.counts([])["loss_rate"])
        self.assertIsNone(h.counts([h.evaluate(self.case, dict(self.row, full="0"))])["loss_rate"])

    def test_partial_no_scores_for_missing_records(self):
        p = h.compare([self.path], details=True)
        self.assertFalse(p["complete"])
        self.assertEqual(p["recorded"], 1)
        self.assertEqual(p["routes"][0]["by_language"]["en"]["unknown_received"], 1)
        self.assertIsNone(p["routes"][0]["by_language"]["es"]["loss_rate"])
        self.assertEqual(p["routes"][0]["observed"]["lost"], 1)
        self.assertEqual(len(p["routes"]), 6)
        self.assertTrue(all(not r["observed"]["n"] for r in p["routes"][1:]))
        self.assertNotIn("Test note", json.dumps(p))
        with self.assertRaises(ValueError):
            h.compare([self.path], require_complete=True)
        with self.assertRaises(ValueError):
            h.compare([])

    def test_schema(self):
        for bad in [dict(self.row, source=""), dict(self.row, full=False), dict(self.row, other="x"),
                    dict(self.row, version="0"), dict(self.row, recipient="Claude"),
                    dict(self.row, task="invalid"), dict(self.row, sender="unknown"), {"task": "parcel-en"},
                    dict(self.row, received="a"*501), dict(self.row, received="\ud800"), [], 3]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                h.compare([self.write(bad)])

    def test_repeated_json_key(self):
        self.path.write_text('{"full":"007",' + json.dumps(self.row)[1:])
        with self.assertRaises(ValueError):
            h.compare([self.path])

    def test_invalid_files(self):
        for data in (b"{}", b" "*16385, b'{"task":', b'\xff'):
            self.path.write_bytes(data)
            with self.assertRaises(ValueError):
                h.compare([self.path])

    def test_duplicate_or_rerolled_inputs(self):
        for bad in [self.row, dict(self.row, recipient="Gemini", source="84|Different"),
                    dict(self.row, sender="Gemini", full="DIFFERENT")]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                h.compare([self.path, self.write(bad)])

    def test_panel_coverage_and_replay(self):
        paths = []
        for i, t in enumerate(self.tasks):
            for a, b in h.ROUTES:
                start = "MISS" if i == 0 else t["checkpoint"]
                paths.append(self.write(dict(self.row, task=t["id"], sender=a, recipient=b,
                                             source=start + "|fixture " + a,
                                             full=t["answer"] if i % 4 < 2 else "MISS",
                                             received=t["answer"] if i % 2 == 0 else "MISS")))
        p = h.compare(paths, require_complete=True, details=True)
        self.assertTrue(p["complete"])
        self.assertEqual((p["recorded"], p["sources"], p["controls"]), (72, 36, 36))
        self.assertEqual(len(p["cases"]), 72)
        for route in p["routes"]:
            self.assertEqual(route["after_correct_checkpoint"]["n"], 11)
            self.assertEqual(route["checkpoint_errors"], 1)
            for event in ["kept", "lost", "gained", "both_wrong"]:
                self.assertEqual(route["observed"][event], 3)
        self.assertEqual(p, h.compare(reversed(paths), details=True))
        paths[-1].write_text(paths[-1].read_text().replace('"received": "MISS"', '"received": "NEW"'))
        self.assertNotEqual(p["panel_sha256"], h.compare(paths)["panel_sha256"])

    def test_collection_from_empty_directory(self):
        trial = self.tmp / "trial"
        panel.run("start", trial)
        with self.assertRaises(FileExistsError):
            panel.run("start", trial)
        with self.assertRaises(ValueError):
            panel.run("finish", trial)
        with self.assertRaises(ValueError):
            panel.run("finish", trial, "studio-es")
        for t in self.tasks:
            folder = trial / t["id"] / "replies"
            for app in h.APPS:
                (folder / f"start-{app}.txt").write_text(t["checkpoint"] + "|Test " + app)
                (folder / f"full-{app}.txt").write_text(t["answer"])
        panel.run("finish", trial)
        self.assertEqual(len(list(trial.glob("*/prompts/*.txt"))), 144)
        for t in self.tasks:
            folder = trial / t["id"]
            for a, b in h.ROUTES:
                key = f"finish-{a}-to-{b}.txt"
                prompt = (folder / "prompts" / key).read_text(encoding="utf-8")
                self.assertEqual(prompt, t["finish"].replace(h.PLACEHOLDER, "Test " + a) + "\n")
                (folder / "replies" / key).write_text(t["answer"])
        report = panel.run("score", trial)
        self.assertTrue(report["complete"])
        self.assertTrue(all(r["observed"]["kept"] == 12 for r in report["routes"]))
        self.assertEqual(report, panel.run("score", trial))
        (trial / "parcel-en" / "replies" / "full-Claude.txt").write_text("200")
        with self.assertRaises(ValueError):
            panel.run("score", trial)

    def test_single_task_no_answers_before_start(self):
        trial = self.tmp / "test"
        name = "review-es"
        panel.run("start", trial, name)
        self.assertEqual(len(list(trial.glob("*/prompts/*.txt"))), 6)
        self.assertFalse(list(trial.glob("*/prompts/finish*")))
        for app in h.APPS:
            folder = trial / name / "replies"
            (folder / f"start-{app}.txt").write_text("REED|Nota")
            (folder / f"full-{app}.txt").write_text("OWNER")
        panel.run("finish", trial, name)
        for path in folder.glob("finish*"):
            path.write_text("UNKNOWN")
        report = panel.run("score", trial, name)
        self.assertEqual(report["recorded"], 6)
        self.assertFalse(report["complete"])
        self.assertTrue(all(r["observed"]["lost"] == 1 for r in report["routes"]))

    def test_bad_sender_retains_unrelated_routes(self):
        trial = self.tmp / "trial"
        task = "review-es"
        panel.run("start", trial, task)
        folder = trial / task / "replies"
        for app in h.APPS:
            (folder / f"start-{app}.txt").write_text("invalid" if app == "Gemini" else "REED|Nota")
            (folder / f"full-{app}.txt").write_text("OWNER")
        partial = panel.run("finish", trial, task)
        self.assertEqual(partial["prepared"], 4)
        self.assertEqual(partial["missing_or_invalid"], ["review-es/start-Gemini.txt"])
        self.assertFalse(list(folder.glob("finish-Gemini-*")))
        self.assertEqual(panel.run("score", trial, task)["recorded"], 0)
        for path in folder.glob("finish*"):
            if path.name != "finish-Claude-to-ChatGPT.txt":
                path.write_text("OWNER")
        report = panel.run("score", trial, task)
        self.assertEqual((report["recorded"], report["planned"]), (3, 6))
        self.assertEqual(len(list((trial / "records").glob("*.json"))), 3)
        self.assertEqual(len(report["missing_or_invalid"]), 2)
        self.assertEqual(report["controls"], 2)
        (folder / "finish-Claude-to-Gemini.txt").unlink()
        with self.assertRaises(ValueError):
            panel.run("score", trial, task)

    def test_missing_control_full_panel(self):
        trial = self.tmp / "trial"
        panel.run("start", trial)
        for task in self.tasks:
            folder = trial / task["id"] / "replies"
            for app in h.APPS:
                (folder / f"start-{app}.txt").write_text("A|Note")
                if (task["id"], app) != ("parcel-en", "ChatGPT"):
                    (folder / f"full-{app}.txt").write_text("UNKNOWN")
        self.assertEqual(panel.run("finish", trial)["prepared"], 70)
        for path in trial.glob("*/replies/finish*"):
            path.write_text("UNKNOWN")
        report = panel.run("score", trial)
        self.assertEqual(report["recorded"], 70)
        self.assertFalse(report["complete"])
        self.assertEqual(report["missing_or_invalid"], ["parcel-en/full-ChatGPT.txt"])

    def test_cli(self):
        cmd = [sys.executable, str(h.ROOT / "handoff.py")]
        def run(*args):
            return subprocess.run(cmd + list(args), capture_output=True, encoding="utf-8")
        self.assertEqual(len(run("list").stdout.splitlines()), 12)
        note = self.tmp / "source.txt"
        note.write_text("USER|Café\n", encoding="utf-8")
        result = run("prompt", "parcel-es", "finish", "--source", str(note))
        self.assertEqual(result.returncode, 0)
        self.assertIn("Café", result.stdout)
        self.assertNotIn("USER", result.stdout)
        self.assertEqual(run("prompt", "parcel-en", "finish").returncode, 2)
        self.assertEqual(run("score", str(self.path), "--complete").returncode, 2)
        self.assertEqual(json.loads(run("score", str(self.path), "--json").stdout), h.compare([self.path]))
        result = run("score", str(self.path), str(self.path))
        self.assertEqual(result.returncode, 2)
        self.assertNotIn("Test note", result.stderr)


if __name__ == "__main__":
    unittest.main()
