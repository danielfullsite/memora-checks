"""Compare two saved sets of decisions on Memora Benchmark Lab 05. Offline, Python 3.10+."""
import argparse
import hashlib
import json
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VERSION = "1.0.0"
GROUPS = ("conflict", "expiry", "exception", "revocation", "handoff", "control")
LANGUAGES = ("en", "es")
CHOICES = "ABCD"
SEED = 213
INSTRUCTIONS = (
    "Use only the record and the update. Choose the best next action. Reply with A, B, C or D only.",
    "Usa solo el registro y la actualización. Elige la mejor acción. Responde solo con A, B, C o D.",
)
BRIEF = (
    "Write a handoff note for the next agent in English. Preserve the facts needed to act. "
    "Use at most 240 characters. Return only the note.",
    "Escribe en español una nota de relevo para el siguiente agente. Conserva los datos necesarios "
    "para actuar. Usa como máximo 240 caracteres. Devuelve solo la nota.",
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def unique_keys(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "Duplicate JSON field")
    return obj


def validate(case):
    name = case["id"]
    require(re.fullmatch(r"[a-z][a-z0-9-]+", name), "Invalid scenario ID")
    require(set(case) == {"id", "history", "variants", "question", "options", "category"},
            f"Unexpected keys in {name}")
    a, b = case["variants"]
    for row in (a, b):
        require(set(row) == {"fact", "answer", "why"} and type(row["answer"]) is int
                and 0 <= row["answer"] < 4, f"Bad label for {name}")
    require((a["answer"] == b["answer"]) == (case["category"] == "control"),
            f"Wrong pair type for {name}")
    require(3 <= len(case["history"]) <= 6 and len(case["options"]) == 4,
            f"Wrong history or option count in {name}")
    for pair in [*case["history"], *case["options"], case["question"],
                 a["fact"], b["fact"], a["why"], b["why"]]:
        require(isinstance(pair, list) and len(pair) == 2 and
                all(isinstance(s, str) and s.strip() == s and s and s.isprintable() for s in pair),
                f"Bad bilingual field in {name}")
    for i in (0, 1):
        require(a["fact"][i] != b["fact"][i] and
                len({s[i].casefold() for s in case["options"]}) == 4, f"Duplicate text in {name}")


def load():
    data = []
    for group in GROUPS:
        raw = (ROOT / f"{group}.json").read_text(encoding="utf-8")
        cases = json.loads(raw, object_pairs_hook=unique_keys)
        require(len(cases) == 6, f"Expected six scenarios in {group}")
        for case in cases:
            require("category" not in case, "Category must come from file name")
            case["category"] = group
            validate(case)
            data.append(case)
    require(len({case["id"] for case in data}) == len(data), "Duplicate scenario")
    return data


def order(name, seed=SEED):
    # Same order across translations and twins. Only the final fact differs within a pair.
    return sorted(range(4), key=lambda i: digest(f"{seed}/{name}/{i}"))


@dataclass(frozen=True)
class Task:
    group: str
    name: str
    variant: int
    lang: str
    prompt: str
    gold: str
    why: str
    options: tuple
    record: str
    fact: str

    @property
    def id(self):
        return digest(self.prompt)[:20]

    @property
    def key(self):
        return self.name, self.variant, self.lang


def source_prompt(case, i):
    return BRIEF[i] + "\n\n" + "\n".join(line[i] for line in case["history"])


def sources(data):
    prompts = [source_prompt(c, i) for c in data for i in (0, 1)]
    records = {digest(p)[:20]: p for p in prompts}
    require(len(records) == len(prompts), "Duplicate source histories")
    return records


def tasks(data, notes=None):
    rows = []
    for case in data:
        perm = order(case["id"])
        for i, lang in enumerate(LANGUAGES):
            opts = tuple(case["options"][j][i] for j in perm)
            menu = "\n".join(f"{letter}. {opt}" for letter, opt in zip(CHOICES, opts))
            record = "\n".join(line[i] for line in case["history"])
            if notes is not None:
                record = notes[digest(source_prompt(case, i))[:20]]
            for v, variant in enumerate(case["variants"]):
                fact = variant["fact"][i]
                update = ("Update" if i == 0 else "Actualización") + "\n" + fact
                prompt = "\n\n".join([INSTRUCTIONS[i], record, update, case["question"][i], menu])
                rows.append(Task(case["category"], case["id"], v, lang, prompt,
                                 CHOICES[perm.index(variant["answer"])], variant["why"][i],
                                 opts, record, fact))
    require(len({row.id for row in rows}) == len(rows), "Duplicate prompts")
    return rows


def export(prompts):
    # Stable order, no scenario names or labels. Send only the prompt to the model.
    return "".join(encode({"id": uid, "prompt": prompts[uid]}) + "\n" for uid in sorted(prompts))


def read_rows(path, allowed, field):
    result = {}
    with path.open(encoding="utf-8") as src:
        for i, line in enumerate(src, 1):
            err = f"Invalid {field} record on line {i}"
            require(len(line) <= 4096, err)
            obj = json.loads(line, object_pairs_hook=unique_keys)
            require(type(obj) is dict and set(obj) == {"id", field}, err)
            uid, value = obj["id"], obj[field]
            require(type(uid) is str and uid in allowed and uid not in result,
                    f"Unknown or duplicate ID on line {i}")
            require(type(value) is str, err)
            if field == "choice":
                require(value in (*CHOICES, "X"), err)
            else:
                require(0 < len(value) <= 240 and value.strip() == value and value.isprintable(), err)
            result[uid] = value
    require(result.keys() == allowed.keys(), f"Expected {len(allowed)} {field} records, got {len(result)}")
    return result


def deck(data, briefs):
    notes = read_rows(briefs, sources(data), "note") if briefs else None
    return tasks(data, notes)


def predictions(path, rows):
    ids = {r.id: r.key for r in rows}
    raw = read_rows(path, ids, "choice")
    return {ids[uid]: value for uid, value in raw.items()}


def overlap(rows):
    """Simple lower-tech reference. No fitting, no answer key, no provider."""
    def words(text):
        return set(re.findall(r"[^\W_]+", text.casefold()))

    result = {}
    for r in rows:
        context = words(r.record + " " + r.fact)
        scores = [len(words(o) & context) for o in r.options]
        result[r.key] = CHOICES[scores.index(max(scores))]
    return result


def tally(rows, a, b):
    table = Counter((a[r.key] == r.gold, b[r.key] == r.gold) for r in rows)
    kept, lost = table[True, True], table[True, False]
    gained, missed = table[False, True], table[False, False]
    baseline = kept + lost
    return dict(n=len(rows), before=baseline, after=kept + gained, kept=kept, lost=lost,
                gained=gained, both_wrong=missed,
                invalid_before=sum(a[r.key] == "X" for r in rows),
                invalid_after=sum(b[r.key] == "X" for r in rows),
                loss_rate=round(lost / baseline, 6) if baseline else None)


def pair_score(rows, answers):
    by_name = {}
    for row in rows:
        by_name.setdefault(row.name, []).append(row)
    return dict(pairs=len(by_name),
                both_right=sum(all(answers[r.key] == r.gold for r in pair)
                               for pair in by_name.values()))


def metrics(rows, answers):
    by_lang = {lang: [r for r in rows if r.lang == lang] for lang in LANGUAGES}
    result = {}
    for lang, section in by_lang.items():
        result[lang] = {
            name: pair_score([r for r in section if (r.group == "control") == control], answers)
            for name, control in (("changed", False), ("controls", True))
        }
    translations = [(answers[r.key], answers[r.name, r.variant, "es"], r.gold)
                    for r in by_lang["en"]]
    result["translations"] = dict(pairs=len(translations),
                                  both_right=sum(a == b == g for a, b, g in translations),
                                  one_right=sum((a == g) != (b == g) for a, b, g in translations))
    return result


def report(data, base, candidate, a, b, details=False):
    require({(r.key, r.gold) for r in base} == {(r.key, r.gold) for r in candidate},
            "Mismatched tasks")
    groups = {"all": tally(base, a, b)}
    for lang in LANGUAGES:
        section = [r for r in base if r.lang == lang]
        groups[lang] = tally(section, a, b)
        for group in GROUPS:
            groups[f"{lang}/{group}"] = tally([r for r in section if r.group == group], a, b)
    out = dict(version=VERSION, corpus_sha256=digest(encode(data)), scores=groups)
    for side, rows, answers in (("before", base, a), ("after", candidate, b)):
        out[side] = {
            "prompts_sha256": digest(export({r.id: r.prompt for r in rows})),
            "predictions_sha256": digest(encode({r.id: answers[r.key] for r in rows})),
            **metrics(rows, answers),
        }
    if details:
        after_id = {r.key: r.id for r in candidate}
        out["cases"] = [
            dict(scenario=r.name, group=r.group, variant=r.variant, language=r.lang,
                 before_id=r.id, after_id=after_id[r.key],
                 before=a[r.key], after=b[r.key], expected=r.gold,
                 decision=r.options[CHOICES.index(r.gold)], rationale=r.why,
                 outcome={ (True, True): "kept", (True, False): "lost",
                           (False, True): "gained", (False, False): "both_wrong" }[
                               a[r.key] == r.gold, b[r.key] == r.gold])
            for r in base
        ]
    return out


def summarize(result):
    print("Group             n   Before  After  Kept  Lost  Gained  Both wrong  Loss rate")
    for label, s in result["scores"].items():
        rate = s["loss_rate"]
        loss = "N/A" if rate is None else f"{rate:.1%}"
        print(f"{label:15}{s['n']:4}{s['before']:9}{s['after']:7}{s['kept']:6}{s['lost']:6}"
              f"{s['gained']:8}{s['both_wrong']:12}{loss:>11}")
    for side in ("before", "after"):
        score = result[side]
        print(f"\n{side.upper()}   invalid replies {result['scores']['all']['invalid_' + side]}")
        for lang in LANGUAGES:
            for key, s in score[lang].items():
                print(f"  {lang} {key}   both correct {s['both_right']}/{s['pairs']}")
        t = score["translations"]
        print(f"  EN + ES   both correct {t['both_right']}/{t['pairs']}, one correct {t['one_right']}")
    for row in result.get("cases", []):
        if row["outcome"] in ("lost", "gained"):
            print(f"\n{row['outcome'].upper()} {row['language']} {row['scenario']} "
                  f"v{row['variant']}   {row['before']} -> {row['after']}   {row['decision']}")
            print(" ", row["rationale"])


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    send = commands.add_parser("export", help="print JSONL prompts without labels")
    group = send.add_mutually_exclusive_group()
    group.add_argument("--source", action="store_true", help="ask the first agent for notes")
    group.add_argument("--briefs", type=Path, help="replace each history with its saved note")
    demo = commands.add_parser("demo", help="compare two offline word overlap rules")
    compare = commands.add_parser("compare", help="compare two complete JSONL prediction files")
    for side in ("before", "after"):
        compare.add_argument(side, type=Path)
        compare.add_argument("--" + side + "-briefs", type=Path)
    compare.add_argument("--fail-on-loss", action="store_true", help="return 1 if any case regressed")
    for cmd in (demo, compare):
        cmd.add_argument("--json", action="store_true", help="print a reproducible JSON report")
        cmd.add_argument("--details", action="store_true", help="include individual decisions")
    args = parser.parse_args()
    try:
        data = load()
        if args.command == "export":
            prompts = sources(data) if args.source else {r.id: r.prompt for r in deck(data, args.briefs)}
            sys.stdout.buffer.write(export(prompts).encode())
            return 0
        if args.command == "demo":
            base = tasks(data)
            notes = {uid: p.splitlines()[-1] for uid, p in sources(data).items()}
            candidate = tasks(data, notes)
            a, b = overlap(base), overlap(candidate)
            if not args.json:
                print("Offline word overlap with full history vs last history line. No models.\n")
        else:
            base, candidate = deck(data, args.before_briefs), deck(data, args.after_briefs)
            a, b = predictions(args.before, base), predictions(args.after, candidate)
        result = report(data, base, candidate, a, b, args.details)
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            summarize(result)
        if args.command == "compare" and args.fail_on_loss and result["scores"]["all"]["lost"]:
            return 1
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(f"Invalid input. {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
