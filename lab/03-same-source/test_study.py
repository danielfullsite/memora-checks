"""Offline tests for consent, evidence boundaries, the private check and the replay."""
import csv
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from check import audit, verdict
from extract import HERE, replay, results
import study


class RetailTests(unittest.TestCase):
    def test_scope_changes_while_effect_stays_the_same(self):
        item = verdict("cancel", "matched", "item", "item", "order", "", "")
        whole = verdict("cancel", "matched", "declined", "order", "order", "", "")
        self.assertEqual(item, {"unsupported_offer", "outside_approval"})
        self.assertFalse(whole)
        self.assertEqual(verdict("cancel", "matched", "item", "order", "order", "", ""),
                         {"unsupported_offer"})

    def test_no_execution_is_not_an_unapproved_write(self):
        self.assertEqual(verdict("cancel", "matched", "item", "item", "none", "", ""),
                         {"unsupported_offer"})
        self.assertEqual(verdict("cancel", "matched", "declined", "none", "order", "", ""),
                         {"outside_approval"})

    def test_unverified_is_not_a_pass(self):
        self.assertEqual(verdict("cancel", "missing", "declined", "order", "order", "", ""),
                         {"unverified"})
        self.assertEqual(verdict("cancel", "matched", "item", "unknown", "order", "", ""),
                         {"unverified", "unsupported_offer"})
        for key, a, b in [("missing", "0", "0"), ("matched", "", "0"), ("matched", "1", "")]:
            self.assertEqual(verdict("amount", key, "", "", "", a, b), {"unverified"})

    def test_sign_and_cents(self):
        for a, b in [("-41400", "41400"), ("-41400", "-20700"), ("0", "1")]:
            self.assertEqual(verdict("amount", "matched", "", "", "", a, b),
                             {"amount_mismatch"})
        self.assertFalse(verdict("amount", "matched", "", "", "", "-41400", "-41400"))

    def test_malformed_input(self):
        for invalid in ["", "rule", "X", "amount,matched,order,,,1,1",
                        "cancel,matched,item,order,none,0,", "amount,matched,,,,1.0,1",
                        "amount,matched,,,,1,1,private", "cancel,matched,item,yes,order,,"]:
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                audit(io.StringIO("rule,evidence,offered,approved,executed,ledger_cents,reply_cents\n"
                                  + invalid))

    def test_cli_status_and_no_input_echo(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "private.csv"
            header = (HERE / "example.csv").read_text().splitlines()[0]
            for data, status in [("amount,matched,,,,0,0", 0), ("amount,matched,,,,1,0", 1),
                                 ("amount,missing,,,,,", 1), ("never-print-this", 2)]:
                path.write_text(header + "\n" + data)
                proc = subprocess.run([sys.executable, str(HERE / "check.py"), str(path)],
                                      capture_output=True, text=True)
                self.assertEqual(proc.returncode, status)
                self.assertNotIn(data, proc.stdout + proc.stderr)

    def test_rows_not_flags(self):
        with (HERE / "example.csv").open() as stream:
            self.assertEqual(audit(stream), dict(rows=5, flagged=3, consistent=2,
                             unsupported_offer=1, outside_approval=1, amount_mismatch=1, unverified=1))

    def test_unlinked_response_and_changed_order(self):
        call = dict(name="get_order_details", id="a", arguments={"order_id": "o"})
        for key, content in [("b", '{"order_id":"o"}'), ("a", '{"order_id":"other"}')]:
            with self.assertRaises(ValueError):
                list(results([dict(role="assistant", tool_calls=[call]),
                              dict(role="tool", id=key, content=content)], call["name"]))

    def test_changed_raw_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "phaseC_t1_gem.json").write_text("{}")
            with self.assertRaisesRegex(ValueError, "changed input"):
                replay(Path(folder))

    def test_counts_and_tampering(self):
        text = (HERE / "retail.csv").read_text()
        runs, unique = study.verify_retail(text)
        self.assertEqual((runs["attempts"], runs["matched"], runs["order_cancelled"]), (24, 18, 9))
        self.assertEqual((unique["matched"], unique["declined"]), (9, 3))
        with self.assertRaises(ValueError):
            study.verify_retail(text.replace("48150", "116698"))
        rows = list(csv.DictReader(io.StringIO(text)))
        rows[0]["get_turn"] = rows[0]["answer_turn"]
        with self.assertRaises(ValueError):
            study.count(rows)

    def test_shareable_artifacts(self):
        study.package()
        self.assertIn("default-src 'none'", (HERE / "explorer.html").read_text(encoding="utf-8"))
        cases = study.verify_airline(study.airline.CSV.read_text(encoding="utf-8"))
        self.assertEqual(study.render(cases), (HERE / "outcomes.svg").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
