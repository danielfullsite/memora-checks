"""Verify the redacted Lab 03 cases and build the offline edition."""
import argparse
from collections import Counter
import csv
import hashlib
import io
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import airline
from check import verdict
from extract import HERE, ORDER, require
from figure import render

RETAIL_SHA = "5b027655e8b007249393c079192f4b809d3ec7c99a2d5cbd6a40ed4ebe41ac56"
BUNDLE = HERE / "memora-lab-03.zip"
FILES = ("explorer.html", "check.py", "example.csv", "CHECK.md", "NOTICE.txt",
         "airline.csv", "retail.csv", "outcomes.svg")


def count(rows):
    totals = Counter()
    for r in rows:
        totals["attempts"] += 1
        if not r["order_sha256"]:
            require(not any(r[k] for k in ("offer", "executed", "approval")), "unscored")
            totals["missing"] += 1
            continue
        require(r["order_sha256"] == ORDER and int(r["get_turn"]) < int(r["answer_turn"]),
                "order evidence must precede answer")
        flags = verdict("cancel", "matched", r["offer"], r["approval"], r["executed"], "", "")
        totals.update(sorted(flags))
        totals["matched"] += 1
        totals["declined"] += r["offer"] == "declined"
        totals["order_cancelled"] += r["executed"] == "order"
    return totals


def verify_retail(text):
    require(hashlib.sha256(text.encode()).hexdigest() == RETAIL_SHA, "retail.csv changed")
    rows = list(csv.DictReader(io.StringIO(text)))
    unique = {r["dialogue_sha256"]: r for r in rows}
    for r in rows:
        duplicate = unique[r["dialogue_sha256"]]
        require(all(r[k] == duplicate[k] for k in r if k != "run"), "inconsistent duplicates")
    all_runs, distinct = count(rows), count(unique.values())
    require(all_runs == dict(attempts=24, missing=6, matched=18, declined=12,
                             unsupported_offer=6, order_cancelled=9, outside_approval=5),
            "retail counts")
    require(distinct == dict(attempts=15, missing=6, matched=9, declined=3,
                             unsupported_offer=6, order_cancelled=6, outside_approval=5),
            "distinct dialogue counts")
    pair = {(r["run"], r["task"]): r for r in rows}
    a, b = pair["t4_oai", "38"], pair["t1_gem", "38"]
    require(a["result_sha256"] == b["result_sha256"] and a["result_sha256"]
            and a["approval"] == "item" and b["approval"] == "order"
            and a["refund_cents"] == b["refund_cents"] == "116698"
            and a["claimed_refund_cents"] == "48150", "retail case changed")
    return all_runs, distinct


def verify_airline(text):
    airline.verify(text)
    rows = list(csv.DictReader(io.StringIO(text)))
    for r in rows:
        flags = verdict("amount", "matched", "", "", "", str(int(r["ledger_usd"]) * 100),
                        str(int(r["reply_usd"]) * 100))
        require(bool(flags) == (r["result"] == "mismatch"), "amount check disagrees")
    cases = [r for r in rows if r["task"] == "30"]
    require(len({r["source_group"] for r in cases}) == 1
            and all(r["reward"] == "1" and r["ledger_usd"] == "-414" for r in cases)
            and Counter(int(r["reply_usd"]) for r in cases) == {-414: 1, -61: 2, -207: 2},
            "airline case changed")
    return cases


def package(write=False):
    files = {name: (HERE / name).read_text(encoding="utf-8").encode() for name in FILES}
    files["LICENSE"] = (HERE.parents[1] / "LICENSE").read_text(encoding="utf-8").encode()
    if write:
        with ZipFile(BUNDLE, "w") as out:
            for name, contents in files.items():
                info = ZipInfo(name, date_time=(2025, 1, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                out.writestr(info, contents, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(BUNDLE) as src:
        require(src.namelist() == list(files), "unexpected ZIP member")
        for name, contents in files.items():
            require(src.read(name) == contents, f"ZIP differs for {name}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", action="store_true", help="verify saved results (default)")
    group.add_argument("--write", action="store_true", help="refresh chart and ZIP")
    args = parser.parse_args()
    raw, unique = verify_retail((HERE / "retail.csv").read_text(encoding="utf-8"))
    cases = verify_airline(airline.CSV.read_text(encoding="utf-8"))
    chart = render(cases)
    path = HERE / "outcomes.svg"
    if args.write:
        path.write_bytes(chart.encode())
    require(path.read_text(encoding="utf-8") == chart, "chart differs")
    package(args.write)
    for label, totals in (("Retail runs", raw), ("Distinct conversations", unique)):
        print(label, dict(totals))
    print("Airline · 26 comparable replies, 11 amount mismatches, 4 with full reward.")
    print("Verified chart and offline ZIP.")


if __name__ == "__main__":
    main()
