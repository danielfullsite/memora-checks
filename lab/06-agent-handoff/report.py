"""Recompute the public counts from a private Lab 06 browser save. No remote requests."""
import argparse
import json
from pathlib import Path
import sys

import handoff as h


def inspect_trial(saved):
    deck = h.dataset()
    h.require(isinstance(saved, dict) and set(saved) == {"schema", "version", "responses", "records"}
              and type(saved["schema"]) is int and saved["schema"] == 1
              and saved["version"] == deck["version"], "Unknown format")
    values = saved["responses"]
    h.require(isinstance(values, dict) and isinstance(saved["records"], list), "Invalid save")
    steps = {name: 0 for name in ("done", "skipped", "ready", "blocked", "waiting")}
    expected = set()
    records = []
    grouped = {r: [] for r in h.ROUTES}
    absent = object()

    def read(key, default="ready"):
        expected.add(key)
        reply = values.get(key, absent)
        if reply is absent:
            steps[default] += 1
            return default, None
        h.require(default == "ready", "Unexpected continuation")
        if reply is None:
            steps["skipped"] += 1
            return "skipped", None
        h.require(isinstance(reply, str) and 0 < len(reply) <= 500 and
                  reply == reply.strip() and reply.encode("utf-8"), "Invalid reply")
        steps["done"] += 1
        return "done", reply

    for task in deck["tasks"]:
        uid = task["id"]
        starts, controls = {}, {}
        for app in h.APPS:
            starts[app] = read(f"{uid}:start:{app}")
            if starts[app][1]:
                h.split_source(starts[app][1])
            controls[app] = read(f"{uid}:full:{app}")
        for sender, receiver in h.ROUTES:
            s, source = starts[sender]
            f, full = controls[receiver]
            default = "blocked" if "skipped" in (s, f) else "waiting" if "ready" in (s, f) else "ready"
            state, received = read(f"{uid}:finish:{sender}:{receiver}", default)
            outcome = None
            if received is not None:
                row = dict(version=h.VERSION, task=uid, sender=sender, recipient=receiver,
                           source=source, full=full, received=received)
                records.append(row)
                outcome = h.evaluate(task, row)
            grouped[sender, receiver].append((task["lang"], state, outcome))
    h.require(set(values) <= expected and records == saved["records"], "Inconsistent records")

    def counts(rows):
        observed = [r for _, _, r in rows if r]
        invalid = sum(state in ("blocked", "skipped") for _, state, _ in rows)
        return dict(expected=len(rows), missing=len(rows)-len(observed)-invalid,
                    invalid=invalid, **h.counts(observed))

    routes = []
    for (a, b), rows in grouped.items():
        good = [r for r in rows if r[2] and r[2]["checkpoint_ok"]]
        observed = counts(rows)
        routes.append(dict(sender=a, recipient=b, observed=observed,
                           checkpoint_errors=observed["n"]-len(good),
                           after_correct_checkpoint=counts(good),
                           by_language={lang: counts([r for r in rows if r[0] == lang])
                                        for lang in ("en", "es")}))
    needed = len(deck["tasks"]) * len(h.ROUTES)
    return dict(version=h.VERSION, provenance="SELF REPORTED", expected=needed,
                recorded=len(records), complete=len(records)==needed,
                finished=not (steps["waiting"] or steps["ready"]),
                steps=dict(total=len(expected), **steps), routes=routes)


def markdown(data, lang="en"):
    es = lang == "es"
    def tr(en_text, es_text):
        return es_text if es else en_text

    caption = tr("Self-reported · Identity and model versions unverified.",
                 "Datos declarados · Identidades y versiones de modelo sin verificar.")
    title = tr("Handoffs scored", "Relevos evaluados")
    out = [f"## Memora Lab 06 · v{h.VERSION}", "", caption, "",
           f"**{title} · {data['recorded']}/{data['expected']}**", ""]
    for group in ("observed", "en", "es", "after_correct_checkpoint"):
        subheading = {"observed": tr("All cases", "Todos los casos"), "en": "English",
                      "es": "Español", "after_correct_checkpoint": tr(
                          "Scored pairs with a correct first step", "Relevos evaluados con primer paso correcto")}[group]
        filtered = group == "after_correct_checkpoint"
        header = tr("Route | Scored | Kept | Lost | Gained | Both wrong | Loss rate | UNKNOWN full / note",
                    "Ruta | Evaluados | Conservados | Pérdidas | Ganancias | Dos fallos | Tasa de pérdida | UNKNOWN completo / nota")
        if not filtered:
            header += tr(" | Invalid | Pending", " | Inválidos | Pendientes")
        if group == "observed":
            header += tr(" | Wrong start", " | Inicio erróneo")
        out.extend([f"### {subheading}", "", f"| {header} |", "| --- |" + " ---: |"*header.count("|")])
        for route in data["routes"]:
            c = route["by_language"][group] if group in ("en", "es") else route[group]
            rate = f"{c['lost'] / c['full_correct']:.1%}" if c["full_correct"] else "—"
            fields = [f"{route['sender']} → {route['recipient']}", str(c["n"])]
            if c["n"]:
                fields += [str(c[k]) for k in ("kept", "lost", "gained", "both_wrong")]
                fields += [rate, f"{c['unknown_full']} / {c['unknown_received']}"]
            else:
                fields += ["—"] * 6
            if not filtered:
                fields += [str(c["invalid"]), str(c["missing"])]
            if group == "observed":
                fields.append(str(route["checkpoint_errors"]) if c["n"] else "—")
            out.append("| " + " | ".join(fields) + " |")
        out.append("")
    out += [tr("Loss rate uses only correct full-case answers. A dash means no denominator or no data.",
               "La tasa de pérdida solo usa aciertos del caso completo. Una raya indica falta de datos o de denominador."),
            tr("A first step or a control can affect two pairs. Interpret each direction separately.",
               "El primer paso o el control pueden afectar dos pares. Interpreta cada dirección por separado.")]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="Private progress JSON from lab.html")
    parser.add_argument("--json", action="store_true", help="emit aggregate JSON instead of Markdown")
    parser.add_argument("--lang", choices=["en", "es"], default="en")
    parser.add_argument("--complete", action="store_true", help="require 72 scored pairs")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        h.require(args.file.stat().st_size <= 2**20, "File too large")
        data = inspect_trial(json.loads(args.file.read_text(encoding="utf-8"),
                                        object_pairs_hook=h.unique_fields))
    except (OSError, ValueError, RecursionError):
        parser.exit(2, "Cannot validate the private save. Check its version, fields and reply consistency.\n")
    if not data["recorded"]:
        parser.exit(2, "No scored handoffs.\n")
    if args.complete and not data["complete"]:
        parser.exit(2, "Incomplete trial. Expected 72 scored handoffs.\n")
    print(json.dumps(data, indent=2) if args.json else markdown(data, args.lang))


if __name__ == "__main__":
    main()
