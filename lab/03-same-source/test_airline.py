"""Offline checks for the airline reanalysis. No benchmark archives required."""
import csv
import io
import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import airline


def fixture():
    def call(name, key):
        return dict(role="assistant", tool_calls=[dict(
            name=name, id=key, arguments=dict(reservation_id="a"))])

    def result(key, price, history):
        data = dict(reservation_id="a", passengers=[{}, {}], flights=[dict(price=price)],
                    payment_history=[dict(amount=n) for n in history])
        return dict(role="tool", id=key, error=False, content=json.dumps(data))

    return dict(termination_reason="user_stop", messages=[
        call("get_reservation_details", "read"), result("read", 80, [160]),
        call(airline.UPDATE, "write"), result("write", 60, [160, -40]),
        dict(role="assistant", content="Refunded $20."), dict(role="user")])


class AirlineTest(unittest.TestCase):
    def test_amount_and_direction(self):
        self.assertEqual(airline.claim("Charged $1,200."), 1200)
        self.assertEqual(airline.claim("A refund of $1200"), -1200)
        for text in ["Refund $20 per passenger", "Refund $20 each", "Refund $20 and $5",
                     "Refund $10.99", "Charged $2,00", "Charged $4 and refunded",
                     "Total fare $20. Refund pending.", "Balance $20", "Saved $20"]:
            with self.subTest(text=text):
                self.assertIsNone(airline.claim(text))

    def test_prior_includes_update_text_but_ignores_arguments(self):
        msgs = fixture()["messages"]
        msgs[0]["content"] = "$2,000"
        msgs[2]["tool_calls"][0]["arguments"]["note"] = "$2000"
        self.assertEqual(airline.last_mention(msgs, 1, 3, -2000), -1)
        msgs[2]["content"] = "Not $20000 or $2000.50."
        self.assertEqual(airline.last_mention(msgs, 1, 3, 2000), -1)
        msgs[2]["content"] = r"Refund \$2,000.00."
        self.assertEqual(airline.last_mention(msgs, 1, 3, -2000), 2)

    def test_latest_reply_compares_total(self):
        row = airline.extract(fixture(), Counter())
        self.assertEqual(row[:3], (1, 3, 4))
        self.assertEqual(row[4:], (-40, -20, 2, [80, 60]))

    def test_fail_closed(self):
        for i, edit in [(1, {"id": "other"}), (3, {"error": True}), (3, {"id": "other"}),
                        (4, {"content": "Refund $20 per person"})]:
            s = fixture()
            s["messages"][i].update(edit)
            self.assertIsNone(airline.extract(s, Counter()))
        s = fixture()
        s["messages"].insert(0, s["messages"][2])
        self.assertIsNone(airline.extract(s, Counter()))

    def test_booking_and_ledger_links(self):
        for field, value in [("reservation_id", "b"), ("payment_history", [{"amount": 99}])]:
            s = fixture()
            before = s["messages"][1]
            data = json.loads(before["content"])
            data[field] = value
            before["content"] = json.dumps(data)
            self.assertIsNone(airline.extract(s, Counter()))
        s = fixture()
        s["messages"][3]["content"] = s["messages"][3]["content"].replace("-40", "-39")
        with self.assertRaisesRegex(ValueError, "Ledger"):
            airline.extract(s, Counter())

    def test_archive_pin(self):
        with tempfile.TemporaryDirectory() as folder:
            name = next(iter(airline.FILES))
            (Path(folder) / name).write_bytes(b"{}")
            with self.assertRaisesRegex(ValueError, "SHA-256"):
                airline.archive(Path(folder), name, False)

    def test_offline_table_and_equal_sources(self):
        text = airline.CSV.read_text(encoding="utf-8")
        airline.verify(text)
        rows = list(csv.DictReader(io.StringIO(text)))
        five = [r for r in rows if r["task"] == "30"]
        self.assertEqual({(r["source_group"], r["reward"], r["ledger_usd"]) for r in five},
                         {("1", "1", "-414")})
        self.assertEqual(sorted(int(r["reply_usd"]) for r in five), [-414, -207, -207, -61, -61])
        pair = [r for r in rows if r["task"] == "32" and r["model"].startswith("o4-mini")]
        self.assertEqual([(r["source_group"], r["trial"], r["reply_usd"]) for r in pair],
                         [("2", "0", "-38"), ("2", "3", "-114")])
        with self.assertRaises(ValueError):
            airline.verify(text.replace(",-414,-61,", ",-414,-414,", 1))


if __name__ == "__main__":
    unittest.main()
