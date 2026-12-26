# SPDX-License-Identifier: Apache-2.0
"""Check two local Ragas ID exports for missing reference sources."""

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ranked"))
from ranked_diff import compare
sys.path.pop(0)


def unique_fields(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise ValueError("duplicate JSON field")
    return row


def identifier(value):
    if type(value) is int:
        return str(value)
    if isinstance(value, str) and value and value == value.strip():
        return value
    raise ValueError("expected an integer or nonblank ID without outer spaces")


def sources(row, field, minimum):
    values = row.get(field)
    if not isinstance(values, list) or len(values) < minimum:
        raise ValueError(f"{field} needs at least {minimum} ID(s)")
    ids = [identifier(value) for value in values]
    if len(ids) != len(set(ids)):
        raise ValueError(f"duplicate ID in {field}")
    return ids


def load_run(path, role, k):
    rows, prompts, lines = {}, {}, {}
    with path.open(encoding="utf-8") as stream:
        for line, raw in enumerate(stream, 1):
            row = json.loads(raw, object_pairs_hook=unique_fields)
            if not isinstance(row, dict):
                raise ValueError(f"expected one sample on {role} line {line}")
            if row.get("run", role) != role:
                raise ValueError(f"unexpected run on {role} line {line}")
            prompt = row.get("user_input")
            if prompt is not None and (not isinstance(prompt, str) or not prompt.strip()):
                raise ValueError(f"invalid user_input on {role} line {line}")
            if "case_id" in row:
                key = ("id", identifier(row["case_id"]))
            elif prompt is not None:
                key = ("text", prompt)
            else:
                raise ValueError(f"missing case_id or user_input on {role} line {line}")
            if key in rows:
                raise ValueError(f"repeated question key on {role} line {line}")
            refs = sources(row, "reference_context_ids", 1)
            ranked = sources(row, "retrieved_context_ids", k)
            rows[key] = (sorted(refs), ranked, False, None)
            prompts[key], lines[key] = prompt, line
    if not rows:
        raise ValueError(f"no samples in {role}")
    return rows, prompts, lines


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--k", type=int, required=True, help="results passed to the model")
    parser.add_argument("--locations", action="store_true", help="show line numbers and ranks")
    args = parser.parse_args(argv)
    if args.k < 1:
        parser.error("--k must be positive")
    try:
        if args.before.samefile(args.after):
            raise ValueError("supply two different files")
        old, prompts, left = load_run(args.before, "before", args.k)
        new, current, right = load_run(args.after, "after", args.k)
        if prompts != current:
            raise ValueError("question keys or user_input changed")
        result = compare(old, new, args.k)
    except (OSError, UnicodeError, json.JSONDecodeError, RecursionError):
        parser.error("cannot read a file as UTF-8 JSON Lines")
    except ValueError as error:
        parser.error(str(error))

    mixed = len(result["mixed"])
    lost = len(result["worse"]) + mixed
    gained = len(result["better"]) + mixed
    print(f"{result['scored']} questions | mean ID recall@{args.k} "
          f"{result['recall_before']:.4f} -> {result['recall_after']:.4f}")
    print(f"Questions losing a source {lost} | gaining a source {gained} | both {mixed}")
    if args.locations:
        for kind in ("worse", "mixed", "better"):
            for case in result[kind]:
                key = case["id"]
                for change in ("lost", "found"):
                    for move in case[change]:
                        print(f"before line {left[key]} / after line {right[key]} | {change} | "
                              f"rank {move['before'] or '-'} -> {move['after'] or '-'}")
    return int(lost > 0)


if __name__ == "__main__":
    sys.exit(main())
