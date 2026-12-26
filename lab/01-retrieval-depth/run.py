"""Memora Benchmark Lab 01. Offline replay and aggregate-only paired comparisons."""

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import zipfile

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parents[1] / "research"
SIZES = {"scifact": 300, "nfcorpus": 323, "arguana": 1401, "scidocs": 1000, "fiqa": 648}
MODELS = ("mpnet", "l6_fp32", "l12", "bge")
DEPTHS = (3, 6, 10, 20)
URL = "https://github.com/danielfullsite/memora-checks/tree/main/lab/01-retrieval-depth"


def measure(pairs, k):
    """Each pair contains the positive ID set and the two ordered lists of IDs."""
    n = before = after = lost = gained = initial = recovered = same = 0
    for relevant, old, new in pairs:
        n += 1
        old_hit = not relevant.isdisjoint(old[:k])
        new_hit = not relevant.isdisjoint(new[:k])
        before += old_hit
        after += new_hit
        gained += new_hit and not old_hit
        lost += old_hit and not new_hit

        # Freeze membership at three, even when the matched comparison moves to k.
        original = relevant.intersection(old[:3])
        if original and relevant.isdisjoint(new[:3]):
            initial += 1
            recovered += new_hit
            same += not original.isdisjoint(new[:k])

    return dict(k=k, n=n, before=before, after=after, lost=lost, gained=gained,
                initial_lost=initial, recovered=recovered, same_doc=same,
                missing=initial - recovered)


def unique_fields(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("Repeated JSON field")
    return result


def valid_id(value):
    return isinstance(value, str) and bool(value.strip())


def validate_list(ids, minimum):
    if (not isinstance(ids, list) or len(ids) < minimum
            or not all(map(valid_id, ids)) or len(set(ids)) != len(ids)):
        raise ValueError(f"Expected at least {minimum} distinct, nonblank string IDs")


def read_run(path, label, k):
    rows = {}
    try:
        with path.open(encoding="utf-8") as stream:
            for line, text in enumerate(stream, 1):
                if not text.strip():
                    continue
                try:
                    row = json.loads(text, object_pairs_hook=unique_fields)
                    if not isinstance(row, dict) or not valid_id(row.get("id")):
                        raise ValueError
                    qid = row["id"]
                    if qid in rows:
                        raise ValueError
                    validate_list(row["relevant"], 1)
                    validate_list(row["retrieved"], k)
                    rows[qid] = set(row["relevant"]), row["retrieved"][:k]
                except (KeyError, ValueError, RecursionError):
                    raise ValueError(
                        f"{label} line {line} is invalid. Check unique query IDs, "
                        f"positive labels and at least {k} distinct ranked IDs."
                    ) from None
    except (OSError, UnicodeError):
        raise ValueError(f"Cannot read {label} as UTF-8 JSONL") from None
    if not rows:
        raise ValueError(f"Empty {label} run")
    return rows


def custom(before, after, k):
    old = read_run(before, "before", k)
    new = read_run(after, "after", k)
    if old.keys() != new.keys():
        raise ValueError("Both runs must have exactly the same query IDs")
    if any(old[q][0] != new[q][0] for q in old):
        raise ValueError("Positive labels differ between runs")
    return measure(((gold, rank, new[q][1]) for q, (gold, rank) in old.items()), k)


def frozen():
    """Read only the expected files and verify bytes before parsing them."""
    pins = {}
    for line in (HERE / "inputs.sha256").read_text(encoding="utf-8").splitlines():
        digest, path = line.split()
        if path in pins:
            raise ValueError("Repeated input pin")
        pins[path] = digest

    def load(path):
        raw = (SOURCE / path).read_bytes()
        if hashlib.sha256(raw).hexdigest() != pins.pop(path, None):
            raise ValueError(f"Missing pin or changed data in {path}")
        return json.loads(raw, object_pairs_hook=unique_fields)

    by_corpus = {}
    for corpus, size in SIZES.items():
        labels = load(f"rank-v4/{corpus}.bm25.json")
        base = load(f"rank-v4/{corpus}.json")
        runs = load(f"rank-v5/{corpus}.json")
        keys = {row["id"] for row in labels}
        if not (len(labels) == len(keys) == size and keys == base.keys() == runs.keys()):
            raise ValueError(f"Unpaired queries in {corpus}")
        rows = []
        for row in labels:
            q = row["id"]
            if not valid_id(q):
                raise ValueError("Invalid query ID")
            validate_list(row["gold"], 1)
            old = base[q]["dense"]
            for rank in [old, *(runs[q][model] for model in MODELS)]:
                validate_list(rank, 20)
                if len(rank) != 20:
                    raise ValueError("Expected exactly 20 results")
            rows.append((set(row["gold"]), old, runs[q]))
        by_corpus[corpus] = rows
    if pins:
        raise ValueError("Unexpected input pin")
    return by_corpus


def study():
    corpora = frozen()
    pooled = [row for rows in corpora.values() for row in rows]
    results = []
    for model in MODELS:
        for corpus, queries in {"all": pooled, **corpora}.items():
            pairs = [(gold, old, runs[model]) for gold, old, runs in queries]
            for k in DEPTHS:
                results.append(dict(model=model, corpus=corpus, **measure(pairs, k)))
    return results


def as_csv(rows):
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


def embed(html, rows):
    data = json.dumps(rows, separators=(",", ":"))
    page, count = re.subn(r"^const data=\[.*\];$", lambda m: f"const data={data};",
                          html, flags=re.MULTILINE)
    if count != 1:
        raise ValueError("Expected one data array in explorer.html")
    return page


def bundle(files):
    """Build a portable ZIP with fixed entry order, permissions and timestamps."""
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as archive:
        for name, text in sorted(files.items()):
            info = zipfile.ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, text.encode("utf-8"))
    return out.getvalue()


def artifacts(rows, write=False):
    from chart import draw

    html = (HERE / "explorer.html").read_text(encoding="utf-8")
    files = {"results.csv": as_csv(rows), "explorer.html": embed(html, rows),
             "recovery.svg": draw(rows)}
    for name, content in files.items():
        path = HERE / name
        if write:
            path.write_bytes(content.encode("utf-8"))
        elif path.read_text(encoding="utf-8") != content:
            raise ValueError(f"Recomputed data do not match {name}")

    archive = HERE / "memora-lab-01.zip"
    if write:
        archive.write_bytes(bundle(files))
    elif archive.read_bytes() != bundle(files):
        raise ValueError("Offline ZIP does not match the public artifacts")


def summary(row, label):
    k, total, found = row["k"], row["initial_lost"], row["recovered"]
    rate = f"{found/total:.1%}" if total else "n/a"
    return (
        f"## [Memora Benchmark Lab 01]({URL}) · {label}\n\n"
        f"{row['n']} paired queries. A hit requires at least one judged relevant document.\n\n"
        f"- Lost a hit at top 3 — {total}\n"
        f"- Recovered by top {k} — {found} of {total} ({rate})\n"
        f"- Of those, recovered an original relevant document — {row['same_doc']}\n"
        f"- Still missing — {row['missing']}\n"
        f"- Both runs at top {k} — {row['before']} to {row['after']} hits "
        f"({row['lost']} lost, {row['gained']} gained)\n\n"
        "Retrieval only. Answer quality and latency were not measured."
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    modes = p.add_mutually_exclusive_group()
    modes.add_argument("--check", action="store_true", help="verify published results")
    modes.add_argument("--write", action="store_true", help="regenerate public artifacts")
    p.add_argument("--before", type=Path)
    p.add_argument("--after", type=Path)
    p.add_argument("--k", type=int, choices=DEPTHS, default=6)
    p.add_argument("--model", choices=MODELS)
    p.add_argument("--corpus", choices=("all", *SIZES))
    args = p.parse_args()
    try:
        if args.before or args.after:
            if not (args.before and args.after) or any(
                    (args.check, args.write, args.model, args.corpus)):
                p.error("For local data use --before and --after together with optional --k")
            row = custom(args.before, args.after, args.k)
            label = "Local comparison"
        else:
            rows = study()
            if args.check or args.write:
                artifacts(rows, args.write)
                verb = "Regenerated" if args.write else "Verified"
                print(f"{verb} {len(rows)} rows from 15 pinned inputs.", file=sys.stderr)
            model, corpus = args.model or "mpnet", args.corpus or "all"
            row = next(r for r in rows if (r["model"], r["corpus"], r["k"])
                       == (model, corpus, args.k))
            label = f"MiniLM-L6 quint8 → {model} · BEIR {corpus}"
        print(summary(row, label))
    except (OSError, KeyError, TypeError, ValueError) as err:
        p.exit(1, f"Cannot score. {err}\n")


if __name__ == "__main__":
    main()
