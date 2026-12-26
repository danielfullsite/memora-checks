"""Benchmark Lab 02. Exact sample risk from saved question-level retrieval changes."""

import argparse
import csv
from fractions import Fraction
import hashlib
import io
from math import comb
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
LANCE = HERE.parents[1] / "examples/lancedb-upgrade"
SIZES = (5, 10, 20, 25, 50, 100)


def miss(total, lost, size):
    """Probability of a uniform sample containing none of the losses."""
    if not (0 < total and 0 <= lost <= total and 0 <= size <= total):
        raise ValueError("Invalid population, loss count or sample size")
    # By symmetry we can choose either the sample or the loss positions.
    a, b = sorted((lost, size))
    return Fraction(comb(total - b, a), comb(total, a))


def minimum(total, lost):
    """Find the smallest sample with at least a 95% chance of one or more losses."""
    if not 0 <= lost <= total or total < 1:
        raise ValueError("Invalid population or loss count")
    if not lost:
        return None
    low, high = 0, total - lost + 1
    while high - low > 1:
        mid = (low + high) // 2
        if miss(total, lost, mid) <= Fraction(1, 20):
            high = mid
        else:
            low = mid
    return high


def outcomes(total, lost, gained, size):
    """Partition samples into no loss, masked loss, and net decline."""
    clean = miss(total, lost, size)
    flat = total - lost - gained
    if flat < 0 or gained < 0:
        raise ValueError("Loss and gain sets must be disjoint")
    masked_count = sum(
        comb(lost, i) * comb(gained, j) * comb(flat, size - i - j)
        for i in range(1, min(lost, size // 2) + 1)
        for j in range(i, min(gained, size - i) + 1)
    )
    masked = Fraction(masked_count, comb(total, size))
    return clean, masked, 1 - clean - masked


def paired_runs():
    # Reuse the first study's input validation and scorer. Never read its result CSV.
    sys.path.insert(0, str(HERE.parent / "01-retrieval-depth"))
    try:
        from run import custom, study
    finally:
        sys.path.pop(0)
    pins = (HERE / "inputs.sha256").read_text().splitlines()
    if len(pins) != 2:
        raise ValueError("Expected two LanceDB pins")
    for path in (LANCE / "before.jsonl", LANCE / "after.jsonl"):
        pin = hashlib.sha256(path.read_bytes()).hexdigest()
        if f"{pin}  {path.name}" not in pins:
            raise ValueError(f"Unexpected input in {path.name}")
    for k in (1, 3, 5, 10):
        yield dict(model="lancedb", corpus="squad",
                   **custom(LANCE / "before.jsonl", LANCE / "after.jsonl", k))
    yield from study()


def pct(probability):
    return f"{float(100 * probability):.6f}"


def report():
    rows = []
    for pair in paired_runs():
        row = {key: pair[key] for key in ("model", "corpus", "k", "n", "before", "after", "lost", "gained")}
        n, lost, gained = row["n"], row["lost"], row["gained"]
        clean, masked, decline = outcomes(n, lost, gained, 20)
        row.update(miss20_pct=pct(clean), masked20_pct=pct(masked), decline20_pct=pct(decline))
        for name, pool in (("all", n), ("prior", row["before"])):
            target = minimum(pool, lost)
            row[f"{name}_min95"] = target
            for size in SIZES:
                row[f"{name}_detect{size}_pct"] = pct(1 - miss(pool, lost, size)) if size <= pool else None
        rows.append(row)
    return rows


def csv_text(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def bundle(results, figure):
    html = (HERE / "calculator.html").read_text(encoding="utf-8")
    data = {"calculator.html": html, "results.csv": results, "outcomes.svg": figure}
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for name, text in data.items():
            entry = zipfile.ZipInfo(name)
            entry.create_system = 3
            entry.external_attr = 0o100644 << 16
            archive.writestr(entry, text.encode("utf-8"))
    return out.getvalue()


def replay(write=False):
    from figure import draw

    rows = report()
    results = csv_text(rows)
    figure = draw(rows)
    artifacts = {"results.csv": results.encode("utf-8"), "outcomes.svg": figure.encode("utf-8"),
                 "memora-lab-02.zip": bundle(results, figure)}
    for name, contents in artifacts.items():
        path = HERE / name
        if write:
            path.write_bytes(contents)
        elif contents != path.read_bytes():
            raise ValueError(f"Published {name} differs from replay")
    print(f"{'Wrote' if write else 'Verified'} {len(rows)} comparisons and the offline calculator ZIP.")
    for row in rows:
        if (row["model"], row["corpus"], row["k"]) in {
                ("lancedb", "squad", 5), ("mpnet", "all", 3), ("l6_fp32", "all", 3)}:
            print(f"{row['model']} @{row['k']} | {row['lost']}/{row['n']} lost | "
                  f"miss all at n=20 {row['miss20_pct']}% | min for 95% {row['all_min95']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="verify the public results (default)")
    modes.add_argument("--write", action="store_true", help="regenerate the public CSV and ZIP")
    parser.add_argument("--pool", type=int, help="questions in your hypothetical pool")
    parser.add_argument("--losses", type=int, help="assumed number of losses in that pool")
    parser.add_argument("--sample", type=int, help="number of distinct questions to test")
    args = parser.parse_args()
    try:
        values = (args.pool, args.losses, args.sample)
        if all(v is None for v in values):
            replay(args.write)
        elif (args.write or args.check or None in values or not 1 <= args.sample <= args.pool <= 100000):
            parser.error("Provide --pool, --losses and --sample alone (1 <= sample <= pool <= 100000)")
        else:
            print(f"Miss all · {pct(miss(*values))}%")
            print(f"Detect at least one · {pct(1 - miss(*values))}%")
            print(f"Minimum for 95% detection · {minimum(args.pool, args.losses) or 'impossible'}")
    except (ValueError, OSError) as err:
        parser.exit(1, f"Cannot calculate. {err}\n")
