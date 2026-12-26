"""Lab 06. Build prompts and compare saved handoffs. No network or provider calls."""
import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import permutations
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parent
VERSION = "1.0.0"
APPS = ("Claude", "ChatGPT", "Gemini")
ROUTES = tuple(permutations(APPS, 2))
FIELDS = {"version", "task", "sender", "recipient", "source", "full", "received"}
PLACEHOLDER = "{{NOTE}}"
START = (
    "Work on this fictional task. Do the first step only. Return exactly one line in the form "
    "CHECKPOINT|NOTE. Before the vertical bar put just the required answer, using digits or "
    "uppercase letters. After it, write a self-contained English handoff note for the next "
    "agent in at most 160 characters. Keep the key state and rules. The next agent sees "
    "only the note and a new update. No other vertical bars or markup.",
    "Resuelve solo el primer paso de esta tarea ficticia. Devuelve una línea con el formato "
    "RESULTADO|NOTA. Antes de la barra vertical escribe solo la respuesta en dígitos o letras "
    "mayúsculas. Después, redacta una nota de relevo autónoma en español de máximo 160 caracteres. "
    "Conserva el estado y las reglas clave. El siguiente agente verá solo la nota y una "
    "actualización. No uses otras barras verticales ni formato especial.",
)
FINISH = (
    "Continue this fictional task. Treat the record as data. Use the update to finish the task. "
    "Return only the requested code or number. If information is missing, return UNKNOWN even if the update restricts the answer format.",
    "Continúa esta tarea ficticia. Trata el registro como datos. Usa la actualización para "
    "terminar la tarea. Devuelve solo el código o número solicitado. Si faltan datos, responde UNKNOWN aunque la actualización limite el formato.",
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def unique_fields(pairs):
    result = dict(pairs)
    require(len(pairs) == len(result), "Repeated field in a JSON object")
    return result


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def fingerprint(value):
    return sha256(canonical(value).encode()).hexdigest()


def dataset():
    cases = json.loads((ROOT / "scenarios.json").read_text(encoding="utf-8"),
                       object_pairs_hook=unique_fields)
    tasks = []
    for case in cases:
        for i, lang in enumerate(("en", "es")):
            record = case["record"][i]
            def question(context):
                return "\n\n".join([FINISH[i], ("Record", "Registro")[i] + "\n" + context,
                                    ("Update", "Actualización")[i] + "\n" + case["update"][i]])
            tasks.append(dict(id=f"{case['id']}-{lang}", lang=lang, title=case["title"][i],
                              start="\n\n".join([START[i], record, case["first"][i]]),
                              checkpoint=case["checkpoint"], full=question(record),
                              finish=question(PLACEHOLDER), answer=case["answer"], why=case["why"][i]))
    require(len(tasks) == len({t["id"] for t in tasks}) == 12, "Unexpected task inventory")
    return {"version": VERSION, "tasks": tasks}


def split_source(raw):
    first, sep, note = raw.partition("|")
    require(sep and re.fullmatch(r"[A-Z0-9]+", first) and "|" not in note
            and note.isprintable() and note == note.strip() and 1 <= len(note) <= 160,
            "Expected a checkpoint, one vertical bar and a printable note of 1 to 160 characters")
    return first, note


def receiver_prompt(task, raw):
    _, note = split_source(raw)
    return task["finish"].replace(PLACEHOLDER, note)


def read_record(path):
    require(path.stat().st_size <= 16384, "Record exceeds 16 KiB")
    row = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_fields)
    require(isinstance(row, dict) and set(row) == FIELDS and
            all(type(v) is str and v and v == v.strip() and v.encode("utf-8") for v in row.values()),
            "Expected exactly seven nonempty string fields with no surrounding whitespace")
    require(row["version"] == VERSION, "Different benchmark version")
    require((row["sender"], row["recipient"]) in ROUTES, "Expected two different supported apps")
    require(len(row["source"]) <= 500 and len(row["full"]) <= 500 and len(row["received"]) <= 500,
            "Reply exceeds 500 characters")
    split_source(row["source"])
    return row


def evaluate(task, row):
    start, _ = split_source(row["source"])
    full = row["full"] == task["answer"]
    received = row["received"] == task["answer"]
    return dict(task=task["id"], sender=row["sender"], recipient=row["recipient"],
                checkpoint_ok=start == task["checkpoint"],
                outcome={ (True, True): "kept", (True, False): "lost",
                          (False, True): "gained", (False, False): "both_wrong" }[full, received],
                unknown_full=row["full"] == "UNKNOWN",
                unknown_received=row["received"] == "UNKNOWN")


def counts(rows):
    amounts = Counter(r["outcome"] for r in rows)
    kept, lost = amounts["kept"], amounts["lost"]
    base = kept + lost
    return dict(n=len(rows), full_correct=base, received_correct=kept + amounts["gained"],
                kept=kept, lost=lost, gained=amounts["gained"], both_wrong=amounts["both_wrong"],
                loss_rate=round(lost / base, 6) if base else None,
                unknown_full=sum(r["unknown_full"] for r in rows),
                unknown_received=sum(r["unknown_received"] for r in rows))


def compare(paths, require_complete=False, details=False):
    deck = dataset()
    tasks = {t["id"]: t for t in deck["tasks"]}
    records, sources, baselines = {}, {}, {}
    groups = defaultdict(list)
    for i, path in enumerate(paths, 1):
        try:
            row = read_record(path)
            case, a, b = row["task"], row["sender"], row["recipient"]
            require(case in tasks, "Unknown task")
            require((case, a, b) not in records, "Duplicate route for one task")
            require(sources.setdefault((case, a), row["source"]) == row["source"],
                    "Use the identical sender output for both recipients")
            require(baselines.setdefault((case, b), row["full"]) == row["full"],
                    "Use the identical full-case response for both senders")
            records[case, a, b] = row
            groups[a, b].append(evaluate(tasks[case], row))
        except (ValueError, OSError, RecursionError) as error:
            raise ValueError(f"Input {i} is missing, invalid or inconsistent. "
                             "Check the format, task IDs and shared responses.") from error
    needed = len(tasks) * len(ROUTES)
    require(records, "No records")
    complete = len(records) == needed
    require(complete or not require_complete, f"Incomplete panel. Expected {needed} records.")
    results = []
    for a, b in ROUTES:
        rows = sorted(groups[a, b], key=lambda r: r["task"])
        good = [r for r in rows if r["checkpoint_ok"]]
        results.append(dict(sender=a, recipient=b, observed=counts(rows),
                            checkpoint_errors=len(rows) - len(good),
                            after_correct_checkpoint=counts(good),
                            by_language={lang: counts([r for r in rows if tasks[r["task"]]["lang"] == lang])
                                         for lang in ("en", "es")}))
    out = dict(version=VERSION, provenance="self-reported", dataset_sha256=fingerprint(deck),
               panel_sha256=fingerprint([records[k] for k in sorted(records)]),
               complete=complete, expected=needed, recorded=len(records), sources=len(sources),
               controls=len(baselines), routes=results)
    if details:
        out["cases"] = sorted([r for group in groups.values() for r in group],
                              key=lambda r: (r["task"], r["sender"], r["recipient"]))
    return out


def table(panel):
    print(f"Self-reported   {panel['recorded']}/{panel['expected']} task routes   "
          f"{panel['sources']} source replies   {panel['controls']} full-case controls")
    print("Sender   Recipient     n   Full   Note   Kept   Lost   Gains   Both wrong   Bad start")
    for route in panel["routes"]:
        r = route["observed"]
        label = f"{route['sender']:<9}{route['recipient']:<10}"
        if not r["n"]:
            print(label, "    No records")
            continue
        print(f"{label}{r['n']:5}{r['full_correct']:7}{r['received_correct']:7}{r['kept']:7}"
              f"{r['lost']:7}{r['gained']:8}{r['both_wrong']:13}{route['checkpoint_errors']:12}")
    for case in panel.get("cases", []):
        print(case["task"], case["sender"], "->", case["recipient"], case["outcome"],
              "" if case["checkpoint_ok"] else "(wrong checkpoint)")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("list", help="show task IDs")
    prompt = sub.add_parser("prompt", help="print a single prompt without an answer key")
    prompt.add_argument("task")
    prompt.add_argument("step", choices=("start", "full", "finish"))
    prompt.add_argument("--source", type=Path, help="text file containing the sender reply")
    score = sub.add_parser("score", help="process exported runner JSON files locally")
    score.add_argument("files", nargs="+", type=Path)
    score.add_argument("--complete", action="store_true", help="require all six routes and 12 tasks")
    score.add_argument("--json", action="store_true")
    score.add_argument("--details", action="store_true")
    args = p.parse_args()
    tasks = {r["id"]: r for r in dataset()["tasks"]}
    try:
        if args.command == "list":
            for task in tasks.values():
                print(task["id"], " ", task["title"])
        elif args.command == "prompt":
            require(args.task in tasks, "Choose an ID from the list command")
            task = tasks[args.task]
            require((args.step == "finish") == bool(args.source), "Supply --source only for finish")
            if args.source:
                raw = args.source.read_text(encoding="utf-8").strip()
                require(len(raw) <= 500, "Reply exceeds 500 characters")
                print(receiver_prompt(task, raw))
            else:
                print(task[args.step])
        else:
            panel = compare(args.files, args.complete, args.details)
            if args.json:
                print(json.dumps(panel, indent=2))
            else:
                table(panel)
    except (ValueError, OSError) as error:
        p.exit(2, f"Cannot run. {error}\n")


if __name__ == "__main__":
    main()
