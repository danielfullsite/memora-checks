# SPDX-License-Identifier: Apache-2.0
"""Pick the questions to keep checking from what people really asked. Standard library only, no model, no network.

    memora-checks seed queries.jsonl --count 10 --out questions.txt
    memora-checks init --questions questions.txt

Reads a query log (JSON Lines, a JSON list, CSV with a header, or one question per line), keeps what was asked
most, spreads the picks so they do not all start the same way, and drops lines with an e-mail
address, a phone number, a long run of digits, a key or a URL with a query string. Names of people are not detected. The log itself never leaves
your machine; only the lines you pick are written, and you read them before they go anywhere.
"""

from __future__ import annotations

import csv
import io
import json
import re
from collections import Counter
from pathlib import Path

ASKED = ("question", "query", "q", "text", "prompt", "query_text", "search_query", "user_query", "query_str",
         "user_question", "input", "message", "content")
PERSONAL = re.compile(
    r"[\w.+-]+@[\w-]+\.[\w.-]+"            # e-mail
    r"|\+?\d[\d\s().-]{7,}\d"               # phone
    r"|\d{6,}"                              # account, order or card number, even glued to letters
    r"|https?://\S*\?\S+"                   # URL with a query string
    r"|\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"    # IBAN
    r"|(?<![A-Za-z0-9])(?:[a-z_]*(?:api[_ -]?key|token|secret|password|passwd|bearer|authorization|credential)s?)"
    r"(?:[\"']?\s*[:=]\s*[\"']?(?:(?:basic|bearer)\s+)?|\s+(?:is|was|basic|bearer)\s*[:=]?\s+)\S{4,}"  # pasted after a name for it
    r"|(?<![A-Za-z0-9])(?:bearer|basic)\s+(?=\S*\d|\S*[a-z]\S*[A-Z]|\S*[A-Z]\S*[a-z])\S{12,}"  # a bare auth header value
    r"|(?<![A-Za-z0-9])(?:sk|pk|rk|ghp|gho|ghs|ghu|ghr|hf|gsk|pcsk|xox[abprs]|github_pat)[-_][A-Za-z0-9_-]{10,}"
    r"|(?<![A-Za-z0-9])(?:AIza[A-Za-z0-9_-]{20,}|AKIA[A-Z0-9]{12,}|ASIA[A-Z0-9]{12,}|eyJ[A-Za-z0-9_-]{15,})",  # a key by its shape
    re.I,
)
PER_OPENING = 2  # at most this many picks that start with the same two words


def _texts(rows: list, field: str | None) -> list[str]:
    out = []
    for row in rows:
        if isinstance(row, str):
            out.append(row)
        elif isinstance(row, dict):
            names = (field,) if field else ASKED
            value = next((row[name] for name in names if isinstance(row.get(name), str)), None)
            if value is None and field:
                raise ValueError(f"a row has no text in {field!r}")
            if value is not None:
                out.append(value)
    return out


def read(path: str | Path, field: str | None = None) -> list[str]:
    """Every query in the file, as typed: JSON Lines, a JSON list or object with a list, CSV with a header, or lines."""
    text = Path(path).read_text(encoding="utf-8-sig")
    suffix = Path(path).suffix.lower()
    if suffix == ".jsonl" or (suffix == ".json" and "\n" in text.strip() and text.lstrip()[:1] == "{"):
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]
        return _texts(rows, field)
    if suffix == ".json":
        whole = json.loads(text)
        if isinstance(whole, dict):
            whole = next((value for value in whole.values() if isinstance(value, list)), [])
        if not isinstance(whole, list):
            raise ValueError("the JSON file holds no list of rows")
        return _texts(whole, field)
    if suffix in (".csv", ".tsv"):
        reader = csv.DictReader(io.StringIO(text), delimiter="\t" if suffix == ".tsv" else ",")
        # Only reconsider the delimiter when the comma reader saw a single header.
        header = reader.fieldnames
        if suffix == ".csv" and header and len(header) == 1 and ";" in header[0]:
            reader = csv.DictReader(io.StringIO(text), delimiter=";")
        if not reader.fieldnames:
            return []
        names = (field,) if field else ASKED
        column = next((name for name in names if name in reader.fieldnames), None)
        if column is None:
            raise ValueError(f"no column named {' or '.join(names)} in {Path(path).name}; pass --field")
        return [row[column] for row in reader if row.get(column)]
    return [line for line in text.splitlines()]


def pick(queries: list[str], count: int = 10, min_asked: int = 2) -> list[dict]:
    """The questions to keep, most asked first and not all alike. Each item: question and asked (times).

    A question asked once is left out by default: one person's typo or one person's business. Pass min_asked=1 to keep them.
    """
    if count < 1 or min_asked < 1:
        raise ValueError("count and min_asked must be at least 1")
    seen: dict[str, str] = {}
    times: Counter = Counter()
    for raw in queries:
        q = " ".join(str(raw).split())
        key = q.casefold().rstrip("?!. ")
        if not (5 <= len(q) <= 300) or len(key) < 4 or PERSONAL.search(q):
            continue
        seen.setdefault(key, q)
        times[key] += 1
    ranked = sorted((key for key in times if times[key] >= min_asked), key=lambda key: (-times[key], -len(seen[key]), seen[key]))
    chosen, openings = [], Counter()
    for key in ranked:
        opening = " ".join(key.split()[:2])
        if openings[opening] >= PER_OPENING:
            continue
        openings[opening] += 1
        chosen.append(key)
        if len(chosen) == count:
            break
    if len(chosen) < count:  # Not enough different openings: fill with the next most asked anyway.
        for key in ranked:
            if key not in chosen:
                chosen.append(key)
                if len(chosen) == count:
                    break
    return [{"question": seen[key], "asked": times[key]} for key in chosen]


def summary(total: int, kept: int, picked: list[dict]) -> str:
    return (f"{total} queries read, {kept} distinct after dropping what looks personal or asked once, {len(picked)} picked"
            + (f" (asked {picked[0]['asked']} to {picked[-1]['asked']} times)" if picked else ""))
