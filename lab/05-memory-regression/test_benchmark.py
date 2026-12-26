"""Offline correctness and failure cases for Lab 05."""
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import benchmark as bm


class BenchmarkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = bm.load()
        cls.rows = bm.tasks(cls.data)
        cls.gold = {r.key: r.gold for r in cls.rows}

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def save(self, name, rows):
        path = self.folder / name
        path.write_bytes("".join(bm.encode(row) + "\n" for row in rows).encode())
        return path

    def call(self, *args, code=0):
        proc = subprocess.run([sys.executable, str(bm.ROOT / "benchmark.py"), *args],
                              cwd=self.folder, capture_output=True)
        self.assertEqual(proc.returncode, code, proc.stderr)
        if code == 2:
            self.assertEqual(proc.stdout, b"")
            self.assertNotIn(b"Traceback", proc.stderr)
        return proc.stdout.decode()

    def test_prompts_match_frozen_export(self):
        text = self.call("export")
        self.assertEqual(text, (bm.ROOT / "prompts.jsonl").read_text(encoding="utf-8"))
        items = [json.loads(line) for line in text.splitlines()]
        self.assertEqual(len(items), 144)
        self.assertEqual(len({q["prompt"] for q in items}), 144)
        for item in items:
            self.assertEqual(set(item), {"prompt", "id"})
            self.assertEqual(bm.digest(item["prompt"])[:20], item["id"])

    def test_single_fact_intervention(self):
        by_key = {r.key: r for r in self.rows}
        self.assertEqual(len(by_key), 144)
        for case in self.data:
            for lang in bm.LANGUAGES:
                a, b = (by_key[case["id"], v, lang] for v in (0, 1))
                self.assertEqual(a.prompt.replace(a.fact, "UPDATE"),
                                 b.prompt.replace(b.fact, "UPDATE"))
                self.assertEqual(a.gold == b.gold, a.group == "control")
                self.assertEqual(a.gold, by_key[case["id"], 0, "es"].gold)
                self.assertEqual(b.gold, by_key[case["id"], 1, "es"].gold)

    def test_balanced_options_and_blind_bound(self):
        for lang in bm.LANGUAGES:
            rows = [r for r in self.rows if r.lang == lang]
            self.assertEqual(Counter(r.gold for r in rows), dict.fromkeys("ABCD", 18))
            groups = {}
            for r in rows:
                groups.setdefault(r.prompt.replace(r.fact, ""), []).append(r.gold)
            self.assertEqual(len(groups), 36)
            self.assertEqual(sum(max(labels.count(c) for c in "ABCD")
                                 for labels in groups.values()), 42)

    def test_exhaustive_paired_counts(self):
        # Every pair of three-row correctness vectors. A zero baseline is undefined.
        rows = self.rows[:3]
        for bits in itertools.product((0, 1), repeat=6):
            def labels(values):
                return {r.key: r.gold if v else "X" for r, v in zip(rows, values)}
            a, b = bits[:3], bits[3:]
            out = bm.tally(rows, labels(a), labels(b))
            before, after = sum(a), sum(b)
            kept = sum(x * y for x, y in zip(a, b))
            self.assertEqual((out["before"], out["after"], out["kept"]), (before, after, kept))
            self.assertEqual(out["lost"], before - kept)
            self.assertEqual(out["gained"], after - kept)
            self.assertEqual(out["both_wrong"], 3 - before - after + kept)
            self.assertEqual(out["loss_rate"], round(1 - kept / before, 6) if before else None)

    def test_language_gap_and_controls(self):
        predictions = self.gold.copy()
        predictions[self.rows[0].key] = "X"
        m = bm.metrics(self.rows, predictions)
        self.assertEqual(m["translations"], dict(pairs=72, both_right=71, one_right=1))
        self.assertEqual(m["en"]["changed"], dict(pairs=30, both_right=29))
        self.assertEqual(m["es"]["changed"]["both_right"], 30)
        self.assertEqual(m["en"]["controls"]["both_right"], 6)

    def test_flat_average_still_flags_a_loss(self):
        a = [dict(id=r.id, choice=r.gold) for r in self.rows]
        b = [dict(d) for d in a]
        a[0]["choice"] = b[1]["choice"] = "X"
        before, after = self.save("a", a), self.save("b", reversed(b))
        text = self.call("compare", before, after, "--json", "--fail-on-loss", code=1)
        result = json.loads(text)
        self.assertNotIn("cases", result)
        s = result["scores"]["all"]
        self.assertEqual([s[k] for k in ("before", "after", "lost", "gained")], [143, 143, 1, 1])
        self.assertIn("LOST", self.call("compare", before, after, "--details"))
        self.assertIn("invalid replies 1", self.call("compare", after, after, "--fail-on-loss"))

    def test_wrong_choices_and_incomplete_files_rejected(self):
        valid = [dict(id=r.id, choice=r.gold) for r in self.rows]
        before = self.save("a", valid)
        for broken in (valid[:-1], valid[1:] + valid[1:2],
                       [dict(id="missing", choice="A")] + valid[1:],
                       [dict(valid[0], note="extra")] + valid[1:]):
            with self.assertRaises(ValueError):
                bm.predictions(self.save("bad", broken), self.rows)
        for invalid in (True, 1, None, "A.", "", "AB", "a", " X", {}, ["A"]):
            bad = self.save("bad", [dict(valid[0], choice=invalid)] + valid[1:])
            with self.assertRaises(ValueError):
                bm.predictions(bad, self.rows)
        bad.write_bytes(b'{"id":"x","id":"y","choice":"B"}\n')
        self.call("compare", before, bad, code=2)
        self.call("compare", bad, bad, code=2)

    def test_handoff_is_bound_to_exact_input(self):
        sources = [json.loads(line) for line in self.call("export", "--source").splitlines()]
        self.assertEqual(len(sources), 72)
        self.assertTrue(all("A. " not in s["prompt"] for s in sources))
        notes = [dict(id=s["id"], note="z" * 240) for s in sources]
        path = self.save("notes", notes)
        short = bm.deck(self.data, path)
        self.assertEqual(len({r.id for r in short}), 144)
        self.assertTrue(all("z" * 240 in r.prompt for r in short))
        self.assertEqual(self.call("export", "--briefs", path),
                         bm.export({r.id: r.prompt for r in short}))
        full_run = self.save("full", [dict(id=r.id, choice=r.gold) for r in self.rows])
        short_run = self.save("short", [dict(id=r.id, choice=r.gold) for r in short])
        self.call("compare", full_run, short_run, code=2)
        result = json.loads(self.call("compare", full_run, short_run, "--after-briefs", path, "--json"))
        self.assertEqual(result["scores"]["all"]["kept"], 144)
        self.assertNotIn("zzzzz", str(result))
        self.assertNotEqual(result["before"]["prompts_sha256"], result["after"]["prompts_sha256"])
        for changed in ("", "a" * 241, "line\nbreak", "different"):
            notes[0]["note"] = changed
            self.save("notes", notes)
            self.call("compare", full_run, short_run, "--after-briefs", path, code=2)

    def test_demo_replays_via_public_protocol(self):
        saved = json.loads((bm.ROOT / "demo.json").read_text(encoding="utf-8"))
        self.assertEqual(json.loads(self.call("demo", "--json", "--details")), saved)
        notes = self.save("notes", [dict(id=k, note=p.splitlines()[-1])
                                    for k, p in bm.sources(self.data).items()])
        paths = [self.save(side, [dict(id=r[side + "_id"], choice=r[side])
                                  for r in saved["cases"]]) for side in ("before", "after")]
        report = self.call("compare", *paths, "--after-briefs", notes, "--json", "--details")
        self.assertEqual(json.loads(report), saved)


if __name__ == "__main__":
    unittest.main()
