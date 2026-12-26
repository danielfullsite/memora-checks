"""Compare two matched, reviewed sets of binary outcomes without sending data."""
import argparse
import csv
import json
import re
import sys

HEADER = ("task", "trial", "before", "after", "critical")


def compare(before, after):
    """Each key identifies a task, each tuple is ordered by the shared trial key."""
    if not before or before.keys() != after.keys():
        raise ValueError("Unpaired tasks")
    n = len(next(iter(before.values())))
    if not n or any(len(r) != n or any(type(v) is not int or v not in (0, 1) for v in r)
                    for data in (before, after) for r in data.values()):
        raise ValueError("Expected the same number of binary outcomes for every task")
    slots = [(a, b) for k in before for a, b in zip(before[k], after[k])]
    pairs = [(sum(before[k]), sum(after[k])) for k in before]
    return dict(tasks=len(before), before_wins=sum(a for a, b in pairs),
                after_wins=sum(b for a, b in pairs), gains=slots.count((0, 1)),
                losses=slots.count((1, 0)), improved=sum(a < b for a, b in pairs),
                declined=sum(a > b for a, b in pairs), unchanged=sum(a == b for a, b in pairs),
                all_to_none=pairs.count((n, 0)), none_to_all=pairs.count((0, n)))


def review(stream):
    rows = csv.reader(stream, strict=True)
    if tuple(next(rows, [])) != HEADER:
        raise ValueError("Unexpected header")
    tasks, critical = {}, {}
    for line, fields in enumerate(rows, 2):
        if len(fields) != 5:
            raise ValueError("Wrong field count")
        task, trial, left, right, flag = fields
        if (not all(re.fullmatch(r"[a-zA-Z0-9_-]{1,64}", k) for k in (task, trial))
                or not all(v in ("0", "1") for v in (left, right, flag))):
            raise ValueError("Invalid field")
        group = tasks.setdefault(task, {})
        if trial in group or critical.setdefault(task, flag) != flag:
            raise ValueError("Duplicate trial or conflicting critical flag")
        group[trial] = (int(left), int(right), line)
    if not tasks or not any(v == "1" for v in critical.values()):
        raise ValueError("No reviewed critical task")
    keys = sorted(next(iter(tasks.values())))
    if any(sorted(group) != keys for group in tasks.values()):
        raise ValueError("Missing trial")
    before, after = ({k: tuple(row[t][i] for t in keys) for k, row in tasks.items()}
                     for i in (0, 1))
    result = compare(before, after)
    critical_failures = sorted(line for k, group in tasks.items() if critical[k] == "1"
                               for a, b, line in group.values() if not b)
    result.update(trials_per_task=len(keys), critical_failure_rows=critical_failures,
                  review_required=bool(critical_failures or result["declined"]))
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("file", help="CSV with task,trial,before,after,critical")
    args = p.parse_args()
    try:
        with open(args.file, newline="", encoding="utf-8-sig") as f:
            result = review(f)
    except (OSError, csv.Error, ValueError):
        print("Incomplete or invalid input. Check headers, trial pairs and critical flags.", file=sys.stderr)
        sys.exit(2)
    print(json.dumps(result, sort_keys=True))
    sys.exit(int(result["review_required"]))
