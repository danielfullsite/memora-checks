"""Small offline checks for already structured decisions. No transcript parsing."""
import argparse
from collections import Counter
import csv
import json
import re
import sys

HEADER = ("rule", "evidence", "offered", "approved", "executed", "ledger_cents", "reply_cents")
RULES = ("cancel", "amount")


def money(token):
    if not re.fullmatch(r"-?(?:0|[1-9][0-9]{0,14})", token):
        raise ValueError("Expected signed integer cents")
    return int(token)


def verdict(rule, evidence, offered, approved, executed, ledger_cents, reply_cents):
    """For cancel, business policy forbids item-only cancellation. For
    amount, positive means charge, negative means refund. Flags can overlap.
    """
    if rule not in RULES or evidence not in ("matched", "missing"):
        raise ValueError("Unknown rule or evidence")
    if rule == "amount":
        if offered or approved or executed:
            raise ValueError("Unexpected scope")
        ledger, reply = [money(x) if x else None for x in (ledger_cents, reply_cents)]
        if evidence != "matched" or ledger is None or reply is None:
            return {"unverified"}
        return {"amount_mismatch"} if ledger != reply else set()
    if ledger_cents or reply_cents:
        raise ValueError("Unexpected amount")
    if (offered not in ("item", "declined", "unknown")
            or approved not in ("item", "order", "none", "unknown")
            or executed not in ("order", "none", "unknown")):
        raise ValueError("Invalid cancellation field")
    if evidence != "matched":
        return {"unverified"}
    flags = set()
    if offered == "item":
        flags.add("unsupported_offer")
    if executed == "order" and approved in ("item", "none"):
        flags.add("outside_approval")
    if "unknown" in (offered, approved, executed):
        flags.add("unverified")
    return flags


def audit(file):
    rows = csv.reader(file, strict=True)
    if tuple(next(rows, [])) != HEADER:
        raise ValueError("Expected template header")
    totals = Counter(rows=0, flagged=0, consistent=0)
    for row in rows:
        if len(row) != len(HEADER):
            raise ValueError("Unexpected columns")
        flags = verdict(*row)
        totals["rows"] += 1
        totals["flagged" if flags else "consistent"] += 1
        totals.update(flags)
    if not totals["rows"]:
        raise ValueError("Empty input")
    return dict(totals)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_file")
    args = parser.parse_args()
    try:
        with open(args.csv_file, encoding="utf-8-sig", newline="") as f:
            counts = audit(f)
    except (OSError, UnicodeError, csv.Error, ValueError):
        print("Input could not be checked. Review the template and field values.", file=sys.stderr)
        return 2
    print(json.dumps(counts, sort_keys=True))
    return int(counts["flagged"] > 0)


if __name__ == "__main__":
    raise SystemExit(main())
