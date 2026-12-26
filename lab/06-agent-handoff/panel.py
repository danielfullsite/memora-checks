"""Prepare fresh-chat prompts and collect one private, self-reported trial locally."""
import argparse
import json
from pathlib import Path

import handoff as h


def write_once(path, content):
    if path.exists():
        h.require(path.read_bytes() == content.encode(), f"{path.name} changed. Start a new trial.")
    else:
        with path.open("xb") as out:
            out.write(content.encode())


def blank(path):
    if not path.exists():
        path.open("xb").close()


def read_reply(folder, key, issues):
    path = folder / (key + ".txt")
    try:
        h.require(path.stat().st_size <= 16384, "File too large")
        raw = path.read_text(encoding="utf-8").strip()
        h.require(0 < len(raw) <= 500, "Expected between 1 and 500 characters")
        if key.startswith("start-"):
            h.split_source(raw)
        return raw
    except (ValueError, OSError):
        issues.append(f"{folder.parent.name}/{key}.txt")
        return None


def collect(folder, task, step, issues):
    prompts, replies = folder / "prompts", folder / "replies"
    if step == "start":
        prompts.mkdir(parents=True, exist_ok=True)
        replies.mkdir(exist_ok=True)
    for app in h.APPS:
        for phase in ("start", "full"):
            key = f"{phase}-{app}"
            write_once(prompts / (key + ".txt"), task[phase] + "\n")
            blank(replies / (key + ".txt"))
    if step == "start":
        return
    source = {a: read_reply(replies, "start-" + a, issues) for a in h.APPS}
    full = {a: read_reply(replies, "full-" + a, issues) for a in h.APPS}
    # Freeze each task's control and note availability once it can generate a prompt.
    available = [(a, b) for a, b in h.ROUTES if source[a] and full[b]]
    snapshot = folder / "first.sha256"
    if not available and not snapshot.exists():
        return
    h.require(snapshot.exists() or step == "finish", "Run finish before scoring")
    write_once(snapshot, h.fingerprint([source, full]) + "\n")
    for a, b in available:
        key = f"finish-{a}-to-{b}"
        prompt = h.receiver_prompt(task, source[a])
        write_once(prompts / (key + ".txt"), prompt + "\n")
        blank(replies / (key + ".txt"))
        if step == "finish":
            yield key
            continue
        received = read_reply(replies, key, issues)
        if received:
            yield dict(task=task["id"], version=h.VERSION, sender=a, recipient=b,
                       source=source[a], full=full[b], received=received)


def run(step, folder, task_id=None):
    deck = h.dataset()
    tasks = [t for t in deck["tasks"] if task_id is None or t["id"] == task_id]
    h.require(tasks, "Unknown task. Use handoff.py list.")
    folder = folder.resolve()
    repo = next((d for d in h.ROOT.parents if (d / ".git").exists()), h.ROOT)
    h.require(not folder.is_relative_to(repo), "Keep trial data outside the checkout.")
    manifest = folder / "trial.json"
    meta = dict(dataset_sha256=h.fingerprint(deck), tasks=[t["id"] for t in tasks], apps=h.APPS)
    if step == "start":
        folder.mkdir(mode=0o700, parents=True, exist_ok=False)
        write_once(manifest, h.canonical(meta) + "\n")
        write_once(folder / "notes.txt", "Private trial. Record the UTC time, exact model labels, "
                   "memory and tool settings, run order, failures and interruptions. Omit personal data.\n")
    else:
        h.require(manifest.is_file() and manifest.read_bytes() == (h.canonical(meta) + "\n").encode(),
                  "Check the trial directory, task selection and dataset version")
    issues = []
    rows = [row for t in tasks for row in collect(folder / t["id"], t, step, issues)]
    if step == "start":
        return None
    coverage = dict(planned=len(tasks) * len(h.ROUTES), missing_or_invalid=issues)
    if step == "finish":
        h.require(rows, "No usable pairs. Check the first replies and log invalid attempts.")
        return dict(prepared=len(rows), **coverage)
    out = folder / "records"
    out.mkdir(exist_ok=True)
    names = {"{task}-{sender}-to-{recipient}.json".format(**r) for r in rows}
    h.require(all(f.name in names for f in out.glob("*.json")), "Previously scored record missing or unexpected")
    paths = []
    for row in rows:
        path = out / "{task}-{sender}-to-{recipient}.json".format(**row)
        write_once(path, h.canonical(row) + "\n")
        paths.append(path)
    if not paths:
        return dict(recorded=0, complete=False, **coverage)
    return dict(**h.compare(paths, details=True), **coverage)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("step", choices=("start", "finish", "score"))
    p.add_argument("folder", type=Path, help="new private directory outside the repository")
    p.add_argument("--task", help="one task ID, or omit for all 12. Use the same option in all steps.")
    args = p.parse_args()
    try:
        report = run(args.step, args.folder, args.task)
        if report:
            print(json.dumps(report, indent=2))
        if args.step != "score":
            print("Open each new prompt in a fresh chat with the named app. For finish-A-to-B, use B.")
            print("Paste the complete reply in the matching replies file. Keep all trial files private.")
    except (OSError, ValueError) as error:
        p.exit(2, f"Cannot run. {error}\n")
