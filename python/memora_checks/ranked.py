# SPDX-License-Identifier: Apache-2.0
"""Show which questions got worse between two retrieval runs. Standard library only, no network."""

from __future__ import annotations

import argparse
import asyncio
import atexit
import csv
import inspect
import io
import json
import os
import subprocess
import sys
import tempfile
from html import escape
from collections.abc import Awaitable, Callable, Iterable, Mapping
from pathlib import Path
from uuid import UUID

# Kept in sync with memora_checks.__version__; this file also runs on its own.
__version__ = "0.1.20"


def record(
    path: str | Path,
    cases: Mapping[str, Iterable[str | int | UUID] | str | int | UUID | None] | Iterable[str],
    retrieve: Callable[[str], Iterable[str | int | UUID | None] | Awaitable[Iterable[str | int | UUID | None]]],
) -> None:
    """Ask your retriever every question and save the ranked source IDs, one JSON line each.

    Pass {question: [expected source, ...]}, a single expected source, or only the questions
    if you have no expected sources yet. The retriever must return an iterable of source IDs,
    or be an async function; async retrievers are awaited inside one event loop.
    UUIDs are stored as text; None in a result list preserves a gap in the ranking.
    """
    labels = cases if isinstance(cases, Mapping) else {question: None for question in cases}
    rows = []
    is_async = inspect.iscoroutinefunction(retrieve) or inspect.iscoroutinefunction(getattr(retrieve, "__call__", None))
    if is_async:
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            pass
        else:
            raise ValueError(
                "record() cannot call an async retriever while an event loop is already running; "
                "pass a regular function instead"
            )

        async def collect() -> list[dict]:
            collected = []
            for question, expected in labels.items():
                row = {"id": question}
                if expected is not None:
                    row["relevant"] = _record_ids(expected, f"question {question!r}: relevant")
                retrieved = await retrieve(question)  # type: ignore[misc]
                collected.append({**row, "retrieved": _record_ids(retrieved, f"question {question!r}: retrieved", gaps=True)})
            return collected

        rows = asyncio.run(collect())
    else:
        for question, expected in labels.items():
            row = {"id": question}
            if expected is not None:
                row["relevant"] = _record_ids(expected, f"question {question!r}: relevant")
            rows.append({**row, "retrieved": _record_ids(retrieve(question), f"question {question!r}: retrieved", gaps=True)})
    Path(path).write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf8")


def _record_ids(value: object, where: str, *, gaps: bool = False) -> list[str | int | None]:
    if not gaps and (isinstance(value, (str, UUID)) or type(value) is int):
        value = [value]
    if isinstance(value, (str, bytes, bytearray, Mapping)):
        raise ValueError(f"{where} must be an iterable of IDs")
    try:
        items = iter(value)
    except TypeError:
        raise ValueError(f"{where} must be an iterable of IDs") from None
    result = []
    for item in items:
        if isinstance(item, UUID):
            result.append(str(item))
        elif isinstance(item, str) and item or type(item) is int or gaps and item is None:
            result.append(item)
        else:
            raise ValueError(f"{where} holds something that is not an ID")
    return result


def _ids(value: object, where: str, *, gaps: bool = False) -> list:
    if not isinstance(value, list):
        raise ValueError(f"{where} must be a list of IDs")
    for item in value:
        if not (isinstance(item, str) and item or type(item) is int or gaps and item is None):
            raise ValueError(f"{where} holds something that is not an ID")
    return [None if item is None else str(item) for item in value]


def _first(row: dict, *names: str) -> object:
    return next((row[name] for name in names if name in row), None)


# A file that says only whether each question was answered well, true or false, gets this one source.
HIT = "(hit)"


def _at(value: object, path: str) -> object:
    for name in path.split("."):
        value = value.get(name) if isinstance(value, dict) else None
    return value


def _document(path: str | Path, fields: Mapping[str, str]) -> tuple[list[tuple[int, object]], object]:
    """The questions of a file, numbered, and what the file says about the run itself."""
    content = Path(path).read_text(encoding="utf-8-sig")
    try:
        whole = json.loads(content)
    except ValueError:
        whole = None
    if isinstance(whole, list) or "rows" in fields:
        rows = _at(whole, fields["rows"]) if "rows" in fields else whole
        if not isinstance(rows, list):
            raise ValueError(f"no list of questions in {fields['rows']}")
        return list(enumerate(rows, 1)), whole if isinstance(whole, dict) else {}
    rows = []
    for number, line in enumerate(content.split("\n"), 1):
        if line.strip():
            try:
                rows.append((number, json.loads(line)))
            except ValueError:
                raise ValueError(f"line {number} is not valid JSON") from None
    about = next((row for _, row in rows if isinstance(row, dict) and row.get("event") == "run"), {})
    return rows, about


def _renamed(row: dict, number: int, fields: Mapping[str, str]) -> dict:
    row = dict(row)
    for ours, theirs in fields.items():
        value = None if ours in ("rows", "hit") else _at(row, theirs)
        if value is not None:
            row[ours] = value
        elif ours in ("id", "relevant", "retrieved"):
            raise ValueError(f"line {number} has no {theirs}")
    if "id" in fields and type(row["id"]) is int:
        row["id"] = str(row["id"])
    if "hit" in fields:
        hit = _at(row, fields["hit"])
        if type(hit) is not bool and not (type(hit) in (int, float) and hit in (0, 1)):
            raise ValueError(f"line {number}: {fields['hit']} must be true or false, or 1 or 0")
        row.update(relevant=[HIT], retrieved=[HIT] if hit else [])
    return row


def load(
    path: str | Path, fields: Mapping[str, str] | None = None
) -> dict[str, tuple[list | None, list, bool, str | None]]:
    """Read JSON Lines, or a JSON list. A line with an "event" other than "question" is skipped (run logs).

    The first item of each row is None when the line names no expected sources at all.
    Pass fields if your file uses other names: {"id": "query_id", "relevant": "gold", "retrieved": "ids"}. Dots reach
    inside. "rows" is where the list sits in a JSON file, "hit" a true or false per question instead of sources.
    """
    fields = fields or {}
    if set(fields) - {"rows", "id", "relevant", "retrieved", "hit", "group", "abstain"}:
        raise ValueError("fields are rows, id, relevant, retrieved, hit, group and abstain")
    if "hit" in fields and fields.keys() & {"relevant", "retrieved"}:
        raise ValueError("name hit, or relevant and retrieved, not both")
    rows = {}
    for number, row in _document(path, fields)[0]:
        if not isinstance(row, dict):
            raise ValueError(f"line {number} is not a JSON object")
        if row.get("event", "question") != "question":
            continue
        row = _renamed(row, number, fields) if fields else row
        key, expected = row.get("id"), _first(row, "relevant", "expected", "evidence")
        if not isinstance(key, str) or not key:
            raise ValueError(f"line {number} needs a text id")
        if key in rows:
            raise ValueError(f"line {number} repeats an id")
        abstain, group = row.get("abstain", False), row.get("group", row.get("kind"))
        if type(abstain) is not bool or not (group is None or isinstance(group, str)):
            raise ValueError(f"line {number}: abstain is true or false, group is text")
        if abstain and expected is None:
            expected = []
        if isinstance(expected, str) or type(expected) is int:
            expected = [expected]
        wanted = None if expected is None else sorted(set(_ids(expected, f"line {number}: relevant")))
        if abstain and wanted:
            raise ValueError(f"line {number}: a question to abstain on has no expected source")
        ranked = _ids(_first(row, "retrieved", "ranked"), f"line {number}: retrieved", gaps=True)
        rows[key] = (wanted, ranked, abstain, group)
    if not rows:
        raise ValueError("no questions found")
    return rows


def _rank(ranked: list, source: str) -> int | None:
    return ranked.index(source) + 1 if source in ranked else None


def _side_missing(only: list[str], label: str) -> str:
    example = f" (such as {json.dumps(only[0], ensure_ascii=False)})" if only else ""
    return f"{len(only)} only in the {label}{example}"


def compare(before: dict, after: dict, k: int) -> dict:
    """Compare what each run found in its first k results, question by question."""
    if before.keys() != after.keys():
        only_first = [key for key in before if key not in after]
        only_second = [key for key in after if key not in before]
        raise ValueError(
            "the two runs do not hold the same questions: "
            f"{_side_missing(only_first, 'first')}, {_side_missing(only_second, 'second')}. "
            "Use --common to compare the ones they share"
        )
    scored, totals = 0, [0.0, 0.0]
    changed = {"worse": [], "better": [], "mixed": [], "lower": []}
    unlabeled, moves = 0, []
    groups: dict[str, dict[str, int]] = {}
    for key, (expected, old, abstain, group) in before.items():
        new = after[key][1]
        labels = after[key][0]
        # Expected sources may be written in one run only.
        if None not in (expected, labels) and expected != labels or after[key][2:] != (abstain, group):
            raise ValueError("the expected sources or labels changed between the two runs")
        expected = labels if expected is None else expected
        if expected is None:
            unlabeled += 1
            top = [[s for s in dict.fromkeys(run[:k]) if s is not None] for run in (old, new)]
            gone, came = ([s for s in top[i] if s not in top[1 - i]] for i in (0, 1))
            if gone or came:
                moves.append({"id": key, "group": group, "gone": gone, "new": came})
            continue
        case = {"id": key, "group": group, "lost": [], "found": [], "lower": []}
        if abstain:
            quiet = [not any(source is not None for source in run[:k]) for run in (old, new)]
            kind = None if quiet[0] == quiet[1] else "worse" if quiet[0] else "better"
            case["abstain"] = True
        elif expected:
            had, has = (set(expected) & set(run[:k]) for run in (old, new))
            scored += 1
            totals[0] += len(had) / len(expected)
            totals[1] += len(has) / len(expected)
            moved = [{"source": s, "before": _rank(old, s), "after": _rank(new, s)} for s in expected]
            case["lost"] = [m for m in moved if m["source"] in had - has]
            case["found"] = [m for m in moved if m["source"] in has - had]
            case["lower"] = [m for m in moved if m["source"] in had & has and m["after"] > m["before"]]
            kind = "mixed" if case["lost"] and case["found"] else "worse" if case["lost"] else None
            kind = kind or ("better" if case["found"] else "lower" if case["lower"] else None)
        else:
            continue
        if group is not None:
            counts = groups.setdefault(group, {"questions": 0, "worse": 0, "better": 0, "mixed": 0, "lower": 0})
            counts["questions"] += 1
            if kind:
                counts[kind] += 1
        if kind:
            changed[kind].append(case)
    abstentions = sum(row[2] for row in before.values())
    if not scored and not abstentions and not unlabeled:
        raise ValueError("no question names an expected source")
    return {
        "k": k, "scored": scored, "abstentions": abstentions, "unlabeled": unlabeled,
        "skipped": len(before) - scored - abstentions - unlabeled,
        "recall_before": round(totals[0] / scored, 4) if scored else None,
        "recall_after": round(totals[1] / scored, 4) if scored else None,
        **changed, "changed": moves, "groups": groups,
    }


def shared(before: list[dict], after: list[dict]) -> tuple[list[dict], list[dict], dict]:
    """Keep the questions that every run holds, and say which ones are new or gone."""
    old, new = ({key for run in runs for key in run} for runs in (before, after))
    both = [key for key in before[0] if all(key in run for run in [*before, *after])]
    if not both:
        raise ValueError("the runs share no question")
    keep = [[{key: run[key] for key in both} for run in runs] for runs in (before, after)]
    return *keep, {"new": sorted(new - set(both)), "gone": sorted(old - set(both))}


def _chance(hits: int, runs: int) -> float:
    """How likely this mix of hits and misses is when the hit rate is unknown (Jeffreys prior)."""
    value = 1.0
    for i in range(runs):
        value *= ((i if i < hits else i - hits) + 0.5) / (i + 1)
    return value


def _fell(old: int, runs_old: int, new: int, runs_new: int) -> bool:
    """Found clearly less often: always before and never after, or two different rates explain the
    counts at least 10 times better than one shared rate."""
    if old == runs_old and not new:
        return True
    shared_rate = _chance(old + new, runs_old + runs_new)
    return new * runs_old < old * runs_new and _chance(old, runs_old) * _chance(new, runs_new) >= 10 * shared_rate


def compare_runs(before: list[dict], after: list[dict], k: int) -> dict:
    """Compare several runs of each version, for a search that does not always return the same.

    A source is lost when the runs after have it in the first k clearly less often, and found the other way round.
    Questions that differ without a clear change go in "unstable" and are not counted as worse. The ones found
    less often are also in "weaker": more runs can tell whether they really fell.
    """
    runs = [*before, *after]
    if not before or not after or len(runs) == 2:
        return compare(*before, *after, k)
    pairs = [compare(before[0], run, k) for run in runs]  # Also checks that every run holds the same questions.
    size, unstable, weaker = len(before), [], []
    changed = {"worse": [], "better": [], "mixed": [], "lower": []}
    moves, groups = [], {}
    for key, (_, _, abstain, group) in before[0].items():
        expected = next((run[key][0] for run in runs if run[key][0] is not None), None)
        if any(run[key][0] not in (None, expected) for run in runs):
            raise ValueError("the expected sources or labels changed between the runs")
        tops = [set(run[key][1][:k]) - {None} for run in runs]
        if abstain:
            tops = [{"quiet"} - ({"quiet"} if top else set()) for top in tops]
        elif expected is not None:
            tops = [top & set(expected) for top in tops]
        old, new = tops[:size], tops[size:]
        seen = {s: (sum(s in top for top in old), len(old), sum(s in top for top in new), len(new)) for s in set.union(*tops)}
        if expected is None:
            gone = set.intersection(*old) - set.union(*new)
            came = set.intersection(*new) - set.union(*old)
        else:
            gone = {s for s, n in seen.items() if _fell(*n)}
            came = {s for s, n in seen.items() if _fell(*n[2:], *n[:2])}
        if not gone and not came and any(top != tops[0] for top in tops):
            unstable.append(key)
            less = [s for s in sorted(seen) if seen[s][0] * len(new) > seen[s][2] * len(old)]
            if less and expected is not None:
                weaker.append({"id": key, "runs": {s: [list(seen[s][:2]), list(seen[s][2:])] for s in less}})
        if expected is None:
            if gone or came:
                moves.append({"id": key, "group": group, "gone": sorted(gone), "new": sorted(came)})
            continue
        if not abstain and not expected:
            continue
        kind = "mixed" if gone and came else "worse" if gone else "better" if came else None
        if group is not None:
            counts = groups.setdefault(group, {"questions": 0, "worse": 0, "better": 0, "mixed": 0, "lower": 0})
            counts["questions"] += 1
            if kind:
                counts[kind] += 1
        if kind:
            ranks = {s: [_rank(run[key][1], s) for run in (before[0], after[0])] for s in gone | came}
            moved = {
                s: {"source": s, "before": old, "after": new, "runs": [list(seen[s][:2]), list(seen[s][2:])]}
                for s, (old, new) in ranks.items()
            }
            case = {"id": key, "group": group, "lost": [], "found": [], "lower": []}
            if abstain:
                case["abstain"] = True
            else:
                case.update(lost=[moved[s] for s in sorted(gone)], found=[moved[s] for s in sorted(came)])
            changed[kind].append(case)
    recalls = [pair["recall_after"] for pair in pairs]
    mean = [None if part[0] is None else round(sum(part) / len(part), 4) for part in (recalls[:size], recalls[size:])]
    return {
        **pairs[0], "recall_before": mean[0], "recall_after": mean[1], **changed, "changed": moves, "groups": groups,
        "runs": [size, len(after)], "unstable": unstable, "weaker": weaker,
    }


# Two made-up questions: one source falls out of the first two results, another one comes in.
NEXT = ("Two made-up questions. Your own: memora-checks before.jsonl after.jsonl --k 5\n"
        "Docs, examples and source: https://github.com/danielfullsite/memora-checks")
DEMO = (
    {"refund window?": (["returns-v2"], ["returns-v2", "faq"], False, None),
     "download an invoice?": (["billing"], ["faq", "terms", "billing"], False, None)},
    {"refund window?": (["returns-v2"], ["returns-v1", "faq", "returns-v2"], False, None),
     "download an invoice?": (["billing"], ["billing", "faq"], False, None)},
)


def _where(rank: int | None) -> str:
    return f"rank {rank}" if rank else "not returned"


def _times(runs: list) -> str:
    (old, runs_old), (new, runs_new) = runs
    return f"in {old} of {runs_old} runs before, {new} of {runs_new} after"


def _moved(item: dict, arrow: str = "->") -> str:
    return _times(item["runs"]) if "runs" in item else f"{_where(item['before'])} {arrow} {_where(item['after'])}"


def _summary_lines(result: dict) -> list[str]:
    lines = []
    if result["scored"]:
        lines.append(
            f"recall@{result['k']}: {result['recall_before']} before, {result['recall_after']} after"
            f" ({result['scored']} questions)"
        )
    if result["scored"] or result["abstentions"]:
        lines.append(", ".join(f"{len(result[kind])} {kind}" for kind in ("worse", "better", "mixed", "lower")))
    return lines


def text(result: dict) -> str:
    lines = []
    if "runs" in result:
        lines.append(f"{result['runs'][0]} runs before, {result['runs'][1]} after: lost means found clearly less often after")
    lines.extend(_summary_lines(result))
    for kind in ("worse", "mixed", "lower"):
        for case in result[kind]:
            if case.get("abstain"):
                lines.append(f"  WORSE {case['id']}: should abstain, now returns a source")
            for item in case["lower" if kind == "lower" else "lost"]:
                if item["source"] == HIT:
                    seen = f"a hit {_times(item['runs'])}" if "runs" in item else "a hit before, a miss now"
                    lines.append(f"  WORSE {case['id']}: {seen}")
                    continue
                verb = "still found" if kind == "lower" else "lost"
                lines.append(
                    f"  {kind.upper()} {case['id']}: {verb} {item['source']}"
                    f" ({_moved(item)})"
                )
    if result["unlabeled"]:
        lines.append(
            f"{len(result['changed'])} of {result['unlabeled']} questions without expected sources"
            f" changed their first {result['k']} results"
        )
        for case in result["changed"]:
            gone, new = (", ".join(case[side]) or "nothing" for side in ("gone", "new"))
            lines.append(f"  CHANGED {case['id']}: gone {gone}; new {new}")
    for key, said in (
        ("unstable", "differ between runs of the same version, not counted as worse"),
        ("new", "only after, not compared"), ("gone", "only before, not compared"),
    ):
        if result.get(key):
            names = ", ".join(result[key][:10]) + (", ..." if len(result[key]) > 10 else "")
            lines.append(f"{len(result[key])} {said}: {names}")
    if result.get("weaker"):
        lines.append(f"{len(result['weaker'])} of those found less often, not proven. Record more runs of these questions:")
        for case in result["weaker"][:10]:
            lines.extend(f"  WEAKER {case['id']}: {s} {_times(seen)}" for s, seen in case["runs"].items())
    for name, counts in sorted(result["groups"].items()):
        lines.append(f"  group {name}: {counts['worse'] + counts['mixed']} of {counts['questions']} got worse")
    return "\n".join(lines)


def _report_rows(result: dict, before: list[dict], after: list[dict]):
    changed = {case["id"]: (kind, [x["source"] for x in case["lost"]], [x["source"] for x in case["found"]])
               for kind in ("worse", "better", "mixed", "lower") for case in result[kind]}
    changed.update({case["id"]: ("", case["gone"], case["new"]) for case in result["changed"]})
    unstable = set(result.get("unstable", []))
    runs = [*before, *after]
    for key, (_, _, abstain, _) in before[0].items():
        expected = next((run[key][0] for run in runs if run[key][0] is not None), [])
        targets = set(expected)
        status, lost, gained = changed.get(key, ("same" if (targets or abstain) and key not in unstable else "", [], []))
        ranks = []
        for side in (before, after):
            first = {next((i for i, source in enumerate(run[key][1], 1) if source in targets), None) for run in side}
            ranks.append(first.pop() if len(first) == 1 else None)
        ids = [json.dumps(value, ensure_ascii=False, separators=(",", ":")) for value in (lost, gained)]
        yield [key, status, *ids, *ranks]


def _csv_report(result: dict, before: list[dict], after: list[dict]) -> str:
    output = io.StringIO(newline="")
    writer = csv.writer(output, quoting=csv.QUOTE_ALL, lineterminator="\n")
    writer.writerow(["question", "status", "lost_ids", "gained_ids", "rank_before", "rank_after"])
    writer.writerows(_report_rows(result, before, after))
    return output.getvalue().removesuffix("\n")


def _markdown_table(headers, rows) -> str:
    def row(values):
        cells = []
        for value in values:
            cell = "" if value is None else str(value).replace("\r\n", " ").replace("\r", " ").replace("\n", " ")
            cells.append(cell.replace("\\", "\\\\").replace("|", "\\|"))
        return "| " + " | ".join(cells) + " |"

    return "\n".join([row(headers), row(["---"] * len(headers)), *(row(values) for values in rows)])


_HTML_STYLE = """
:root{--ink:#1c1c1c;--muted:#6b6b6b;--line:#e3e3e3;--worse:#b3261e;--better:#1b6e3a;--mark:#fff3b0;--bg:#fafaf8}
body{font:15px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:var(--ink);background:var(--bg);margin:0;padding:32px 24px;max-width:1100px}
h1{font-size:22px;margin:0 0 4px}h2{font-size:17px;margin:32px 0 10px}
.sub{color:var(--muted);margin:0 0 18px}
.counts{display:flex;gap:10px;flex-wrap:wrap;margin:0 0 8px}
.counts div{border:1px solid var(--line);border-radius:8px;padding:8px 12px;background:#fff;min-width:96px}
.counts b{display:block;font-size:20px}.counts span{color:var(--muted);font-size:13px}
.worse b{color:var(--worse)}.better b{color:var(--better)}
.case{border:1px solid var(--line);border-left:4px solid var(--line);border-radius:8px;background:#fff;padding:12px 14px;margin:10px 0}
.case.worse,.case.mixed{border-left-color:var(--worse)}.case.better{border-left-color:var(--better)}.case.lower{border-left-color:#c77d00}
.case h3{margin:0 0 2px;font-size:15px;font-weight:600}.case .why{color:var(--muted);font-size:13px;margin:0 0 10px}
.tag{font-size:11px;font-weight:600;letter-spacing:.04em;text-transform:uppercase;padding:2px 6px;border-radius:4px;background:#eee;margin-right:8px;vertical-align:middle}
.worse .tag,.mixed .tag{background:#fbe4e2;color:var(--worse)}.better .tag{background:#dff1e4;color:var(--better)}.lower .tag{background:#fdebd0;color:#8a5600}
.side{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.side h4{margin:0 0 6px;font-size:12px;color:var(--muted);text-transform:uppercase;letter-spacing:.04em}
ol{margin:0;padding-left:26px}li{padding:2px 4px;border-radius:4px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:13px}
li.hit{background:var(--mark)}li.gone{color:var(--muted);text-decoration:line-through}.none{color:var(--muted);font-style:italic}
.exp{font-size:13px;color:var(--muted);margin:8px 0 0}
table{border-collapse:collapse;width:100%;background:#fff;font-size:13px}th,td{border:1px solid var(--line);padding:6px 8px;text-align:left;vertical-align:top}
th{background:#f1f1ef;font-weight:600}td.n{text-align:right;font-variant-numeric:tabular-nums}
details{margin-top:12px}summary{cursor:pointer;color:var(--muted)}
footer{color:var(--muted);font-size:12px;margin-top:40px}
"""


def _html_list(items: list, targets: set, other: set, k: int) -> str:
    if not items:
        return '<p class="none">nothing returned</p>'
    out = []
    for i, source in enumerate(items[:k], 1):
        cls = "hit" if source in targets else "gone" if source not in other and not targets else ""
        out.append(f'<li class="{cls}" title="rank {i}">{escape(str(source))}</li>')
    more = f'<p class="none">+ {len(items) - k} beyond k</p>' if len(items) > k else ""
    return f"<ol>{''.join(out)}</ol>{more}"


def _html_why(kind: str, case: dict) -> str:
    bits = []
    if case.get("abstain"):
        bits.append("should abstain, now returns a source")
    for item in case.get("lost", []):
        bits.append("a hit before, a miss now" if item["source"] == "(hit)" else f"lost {item['source']} ({_moved(item, '→')})")
    for item in case.get("found", []):
        bits.append(f"found {item['source']} ({_moved(item, '→')})")
    for item in case.get("lower", []):
        bits.append(f"{item['source']} moved rank {item['before']} → {item['after']}")
    return escape("; ".join(bits)) or escape(kind)


def html_report(result: dict, before: list[dict], after: list[dict], *, title: str = "Retrieval comparison") -> str:
    """Render a comparison as one HTML document. before and after are the runs given to compare_runs."""
    k = result["k"]
    runs = [*before, *after]
    first_before, first_after = before[0], after[0]
    parts = [f"<!doctype html><html lang=en><meta charset=utf-8><title>{escape(title)}</title><style>{_HTML_STYLE}</style><body>"]
    parts.append(f"<h1>{escape(title)}</h1>")
    sub = []
    if result["scored"]:
        sub.append(f"recall@{k}: {result['recall_before']} before, {result['recall_after']} after ({result['scored']} questions)")
    if "runs" in result:
        sub.append(f"{result['runs'][0]} runs before, {result['runs'][1]} after")
    parts.append(f'<p class="sub">{escape(" · ".join(sub)) or "no scored questions"}</p>')
    parts.append('<div class="counts">')
    for kind in ("worse", "better", "mixed", "lower"):
        parts.append(f'<div class="{kind}"><b>{len(result[kind])}</b><span>{kind}</span></div>')
    if result["unlabeled"]:
        parts.append(f'<div><b>{len(result["changed"])}</b><span>of {result["unlabeled"]} unlabeled changed</span></div>')
    for key in ("unstable", "new", "gone"):
        if result.get(key):
            parts.append(f'<div><b>{len(result[key])}</b><span>{key}</span></div>')
    parts.append("</div>")

    shown = 0
    for kind in ("worse", "mixed", "lower", "better"):
        for case in result[kind]:
            key = case["id"]
            exp = next((run[key][0] for run in runs if key in run and run[key][0] is not None), []) or []
            targets = set(exp)
            b = first_before.get(key, (None, [], False, None))[1]
            a = first_after.get(key, (None, [], False, None))[1]
            if shown == 0:
                parts.append("<h2>Questions that changed</h2>")
            shown += 1
            parts.append(f'<div class="case {kind}"><h3><span class="tag">{kind}</span>{escape(key)}</h3>')
            parts.append(f'<p class="why">{_html_why(kind, case)}</p><div class="side">')
            parts.append(f"<div><h4>before</h4>{_html_list(b, targets, set(a[:k]), k)}</div>")
            parts.append(f"<div><h4>after</h4>{_html_list(a, targets, set(b[:k]), k)}</div></div>")
            if exp:
                parts.append(f'<p class="exp">expected: {escape(", ".join(map(str, exp)))}</p>')
            parts.append("</div>")
    if result["unlabeled"] and result["changed"]:
        parts.append(f"<h2>Unlabeled questions whose first {k} results changed</h2>")
        for case in result["changed"]:
            key = case["id"]
            b = first_before.get(key, (None, [], False, None))[1]
            a = first_after.get(key, (None, [], False, None))[1]
            parts.append(f'<div class="case"><h3><span class="tag">changed</span>{escape(key)}</h3><div class="side">')
            parts.append(f"<div><h4>before</h4>{_html_list(b, set(), set(a[:k]), k)}</div>")
            parts.append(f"<div><h4>after</h4>{_html_list(a, set(), set(b[:k]), k)}</div></div></div>")
    if shown == 0 and not result["changed"]:
        parts.append("<h2>No question changed</h2>")

    status = {case["id"]: kind for kind in ("worse", "better", "mixed", "lower") for case in result[kind]}
    status.update({case["id"]: "changed" for case in result["changed"]})
    unstable = set(result.get("unstable", []))
    rows = []
    for key in first_before:
        if key not in first_after:
            continue
        exp = next((run[key][0] for run in runs if run[key][0] is not None), []) or []
        targets, abstain = set(exp), first_before[key][2]
        state = status.get(key, "unstable" if key in unstable else "same" if (targets or abstain) else "")
        ranks = []
        for side in (before, after):
            first = {next((i for i, s in enumerate(run[key][1], 1) if s in targets), None) for run in side}
            ranks.append(first.pop() if len(first) == 1 else None)
        ranks = ["" if r is None else r for r in ranks]
        rows.append(f"<tr><td>{escape(key)}</td><td>{escape(state)}</td><td class=n>{ranks[0]}</td><td class=n>{ranks[1]}</td></tr>")
    parts.append(f"<details><summary>All {len(rows)} questions</summary><table><tr><th>question</th><th>status</th>"
                 f"<th>first relevant rank before</th><th>after</th></tr>{''.join(rows)}</table></details>")
    parts.append("<footer>memora-checks · highlighted = a relevant source · struck = left the top k</footer></body></html>")
    return "".join(parts)


def _against(args, fields: dict, k: int) -> int:
    """One baseline, several candidates: a table, then what got worse in each."""
    labels = args.labels.split(",") if args.labels else [Path(name).stem for name in args.against]
    if len(labels) != len(args.against) or len(set(labels)) != len(labels):
        raise ValueError("--labels needs one distinct name per --against file")
    base_files = _files(args.before)
    base = [load(file, fields) for file in base_files]
    rows, lines, everywhere, pages = [], [], None, []
    for label, name in zip(labels, args.against):
        files = _files(name)
        if args.same:
            _same([*base_files, *files], fields, args.same.split(","))
        runs = base, [load(file, fields) for file in files]
        extra = {}
        if args.common:
            *runs, extra = shared(*runs)
        result = {**compare_runs(*runs, k), **extra}
        rows.append((label, result))
        ids = {case["id"] for kind in ("worse", "mixed") for case in result[kind]}
        everywhere = ids if everywhere is None else everywhere & ids
        pages.append((label, result, runs))
    width = max(len("candidate"), *(len(label) for label in labels))
    lines.append(f"baseline {args.before}, {len(rows)} candidates, {rows[0][1]['scored']} scored questions")
    lines.append(f"{'candidate':<{width}}  {'recall@' + str(k):<18}  worse  better  mixed  lower")
    for label, r in rows:
        recall = f"{r['recall_before']} to {r['recall_after']}" if r["scored"] else "-"
        lines.append(f"{label:<{width}}  {recall:<18}  {len(r['worse']):>5}  {len(r['better']):>6}  {len(r['mixed']):>5}  {len(r['lower']):>5}")
    if everywhere:
        names = sorted(everywhere)
        lines.append(f"worse in every candidate: {len(names)}: " + ", ".join(names[:10]) + (", ..." if len(names) > 10 else ""))
    for label, r in rows:
        bad = [line for line in text(r).splitlines() if line.startswith(("  WORSE", "  MIXED"))]
        if bad:
            lines.append(f"{label}:")
            lines.extend(bad)
    plain = "\n".join(lines)
    if args.json:
        report = json.dumps({"k": k, "baseline": args.before, "candidates": [{"label": label, **r} for label, r in rows]}, ensure_ascii=False)
    elif args.format in {"csv", "markdown"}:
        cells = (
            [label, r["recall_before"], r["recall_after"], len(r["worse"]), len(r["better"]), len(r["mixed"]), len(r["lower"])]
            for label, r in rows
        )
        if args.format == "markdown":
            headers = ("candidate", "recall before", "recall after", "worse", "better", "mixed", "lower")
            report = f"{lines[0]}\n\n{_markdown_table(headers, cells)}"
        else:
            out = io.StringIO(newline="")
            writer = csv.writer(out, quoting=csv.QUOTE_ALL, lineterminator="\n")
            writer.writerow(["candidate", "recall_before", "recall_after", "worse", "better", "mixed", "lower"])
            writer.writerows(cells)
            report = out.getvalue().removesuffix("\n")
    elif args.format == "html":
        bodies = [html_report(r, *runs, title=f"{args.before} vs {label}").partition("<body>")[2].rpartition("</body>")[0]
                  for label, r, runs in pages]
        table = "".join(f"<tr><td>{escape(label)}</td><td class=n>{r['recall_before']}</td><td class=n>{r['recall_after']}</td>"
                        f"<td class=n>{len(r['worse'])}</td><td class=n>{len(r['better'])}</td><td class=n>{len(r['mixed'])}</td>"
                        f"<td class=n>{len(r['lower'])}</td></tr>" for label, r in rows)
        report = (f"<!doctype html><html lang=en><meta charset=utf-8><title>{escape(args.before)}: {len(rows)} candidates</title>"
                  f"<style>{_HTML_STYLE}</style><body><h1>{escape(args.before)} against {len(rows)} candidates</h1>"
                  f"<table><tr><th>candidate</th><th>recall@{k} before</th><th>after</th><th>worse</th><th>better</th><th>mixed</th>"
                  f"<th>lower</th></tr>{table}</table>" + "".join(f"<hr>{body}" for body in bodies) + "</body></html>")
    else:
        report = plain
    if args.github_summary:
        if not os.environ.get("GITHUB_STEP_SUMMARY"):
            raise ValueError("--github-summary needs GITHUB_STEP_SUMMARY")
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as summary:
            summary.write(f"## Candidates against {args.before}\n\n````text\n{plain}\n````\n")
    _emit(report, args.output)
    worst = max(len(r["worse"]) + len(r["mixed"]) for _, r in rows)
    return int(not args.report_only and worst > args.max_lost)


def _render(fmt: str, result: dict, before: list[dict], after: list[dict], plain: str) -> str:
    if fmt == "csv":
        return _csv_report(result, before, after)
    if fmt == "markdown":
        headers = ("question", "status", "lost", "gained", "rank before", "rank after")
        table = _markdown_table(headers, _report_rows(result, before, after))
        summary = "; ".join(_summary_lines(result))
        return f"{summary}\n\n{table}" if summary else table
    if fmt == "html":
        return html_report(result, before, after)
    return plain


def _emit(report: str, output: str | None) -> None:
    if output:
        Path(output).write_text(report + "\n", encoding="utf-8")
        return
    print(report)


def _files(name: str) -> list[Path]:
    """One file, or every run in a folder."""
    path = Path(name)
    if not path.is_dir():
        return [path]
    files = sorted(file for file in path.iterdir() if file.suffix in (".jsonl", ".json"))
    if not files:
        raise ValueError(f"{name} holds no .jsonl or .json files")
    return files


def _pairs(value: str) -> dict[str, str]:
    pairs = [pair.partition("=") for pair in value.split(",")]
    if any(not (ours and theirs) for ours, _, theirs in pairs):
        raise ValueError("write --fields as id=query_id,relevant=gold,retrieved=ids")
    return {ours: theirs for ours, _, theirs in pairs}


def _same(files: list[Path], fields: dict[str, str], names: list[str]) -> None:
    """Refuse to compare runs that say they used different data, index or settings."""
    about = [_document(file, fields)[1] for file in files]
    for name in names:
        values = [_at(run, name) for run in about]
        if None in values:
            raise ValueError(f"{files[values.index(None)]} does not say its {name}")
        if any(value != values[0] for value in values):
            raise ValueError(f"{name} is not the same in every run: {', '.join(dict.fromkeys(map(json.dumps, values)))}")


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    parser = argparse.ArgumentParser(prog=prog, description=__doc__)
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument("before", nargs="?", help="a file, or a folder with several runs of the same version")
    parser.add_argument("after", nargs="?")
    parser.add_argument("--baseline-from-git", metavar="REF", help="compare the one positional file against itself as it was at this git ref")
    parser.add_argument("--k", type=int, help="how many results reach your model")
    parser.add_argument("--fields", help="names in your own file: rows=results,id=query_id,relevant=gold,retrieved=ids")
    parser.add_argument("--same", help="refuse to compare if these differ between runs: index,model")
    parser.add_argument("--common", action="store_true", help="compare the questions both sides hold, list the rest")
    parser.add_argument("--demo", action="store_true", help="show the output on two made-up questions")
    parser.add_argument("--max-lost", type=int, default=0, help="questions allowed to get worse (default 0)")
    parser.add_argument("--report-only", action="store_true", help="exit 0 whatever got worse")
    parser.add_argument("--github-summary", action="store_true", help="also write the report to the job summary")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--format", choices=("text", "csv", "html", "markdown"), default="text", help="ranked report output format")
    parser.add_argument("--output", help="write the report to this file instead of stdout (needed for html)")
    parser.add_argument("--against", nargs="+", metavar="FILE", help="compare the first file with each of these, side by side")
    parser.add_argument("--labels", help="names for the --against files, comma separated (default: file names)")
    args = parser.parse_args(argv)
    if args.baseline_from_git:
        if not args.before or args.after or args.against:
            parser.error("--baseline-from-git takes exactly one file and no --against")
        args.after = args.before
        try:
            args.before = _baseline_from_git(args.baseline_from_git, args.after)
        except (ValueError, OSError) as error:
            print(f"Cannot compare: {error}", file=sys.stderr)
            return 2
    if args.against and args.after:
        parser.error("with --against, name one baseline and put every candidate after --against")
    if args.json and args.format != "text":
        parser.error(f"choose --json or --format {args.format}, not both")
    if args.format == "html" and not args.output:
        parser.error("--format html needs --output report.html")
    if args.demo:
        result = compare(*DEMO, 2)
        report = (json.dumps(result, ensure_ascii=False) if args.json
                  else _render(args.format, result, [DEMO[0]], [DEMO[1]], text(result)))
        _emit(report, args.output)
        if args.format == "text" and not args.json:
            print(NEXT, file=sys.stderr)
        return 0
    try:
        fields = _pairs(args.fields) if args.fields else {}
        k = 1 if args.k is None and "hit" in fields else args.k
        if (args.after is None and not args.against) or k is None:
            parser.error("name the two files and --k, or use --demo")
        if k < 1 or args.max_lost < 0:
            raise ValueError("--k must be at least 1 and --max-lost at least 0")
        if args.against:
            return _against(args, fields, k)
        before, after = _files(args.before), _files(args.after)
        if args.same:
            _same([*before, *after], fields, args.same.split(","))
        runs = [load(file, fields) for file in before], [load(file, fields) for file in after]
        extra = {}
        if args.common:
            *runs, extra = shared(*runs)
        result = {**compare_runs(*runs, k), **extra}
        report = text(result)
        if "hit" in fields:
            report = report.replace(f"recall@{k}:", "hit rate:", 1)
        if args.github_summary:
            if not os.environ.get("GITHUB_STEP_SUMMARY"):
                raise ValueError("--github-summary needs GITHUB_STEP_SUMMARY")
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as summary:
                summary.write(f"## Questions that got worse\n\n````text\n{report}\n````\n")
    except (ValueError, OSError) as error:
        print(f"Cannot compare: {error}", file=sys.stderr)
        return 2
    if args.json:
        report = json.dumps(result, ensure_ascii=False)
    else:
        report = _render(args.format, result, *runs, report)
    _emit(report, args.output)
    return int(not args.report_only and len(result["worse"]) + len(result["mixed"]) > args.max_lost)


def _baseline_from_git(ref: str, candidate: str) -> str:
    """Copy the candidate file as it was at a git ref into a temporary folder that is removed at exit."""
    path = Path(candidate)
    # "./" makes git resolve the name from the file's own folder, whatever characters it has. A git hook can set
    # GIT_DIR, and git would then take that folder for the top of the repository.
    env = {key: value for key, value in os.environ.items() if key not in ("GIT_DIR", "GIT_WORK_TREE")}
    shown = subprocess.run(["git", "show", f"{ref}:./{path.name}"], cwd=path.parent, env=env, capture_output=True)
    if shown.returncode:
        raise ValueError(shown.stderr.decode("utf8", "replace").strip() or f"could not read {candidate} at {ref}")
    folder = tempfile.TemporaryDirectory(prefix="memora-checks-")
    atexit.register(folder.cleanup)
    baseline = Path(folder.name, path.name)
    baseline.write_bytes(shown.stdout)
    return str(baseline)


if __name__ == "__main__":
    sys.exit(main())
