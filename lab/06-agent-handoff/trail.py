#!/usr/bin/env python3
"""Check a local evidence index, optionally against four original files."""
import argparse
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
INDEX_SHA256 = "a3e3d5444dfa56281474aeb693d465ec58a32dcb2ba2aa77bf02d5b5221c0605"
REPO = "babeaver88/multi-agent"
COMMIT = "448c09ba6e2a3c09250cf382822dacf0c1e3cc11"
PREFIX = f"https://github.com/{REPO}/blob/{COMMIT}/"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def measure(parts):
    """Count visible features. Leave judgments about authority to the reader."""
    questions = re.findall(r"^([a-g])\) ", parts["questions"], re.M)
    replies = re.findall(r"^\(([a-g])\) ", parts["answers"], re.M)
    require(questions == replies == list("abcdefg"), "Check the lettered sections")

    rule = " ".join(parts["draft"].split()).split(": ", 1)[1].split(".", 1)[0]
    first = rule.replace(", or ", ", ").split(", ")
    repeated = re.search(r"\(([^()]+)\)", parts["repeat"])[1]
    require(rule == repeated, "The repeated trigger lists differ")
    old, added = re.findall(r"\(([^()]+)\)", parts["inventory"].split("\n")[2])
    carried = old.split("; ")
    require(carried == first[:-1] and first[-1] == "agent deadlock",
            "Check which original triggers appear in the later list")
    require("deadlock" in parts["ratification"] and "human" in parts["ratification"],
            "Check Gemini's closing conditions")
    require("deadlock" not in parts["inventory"] and "deadlocks" in parts["split"],
            "Check the distinction between the list and the separate rule")

    # GitHub line numbers follow LF. U+2028 bounds the quoted prompt inside L66.
    prompt = parts["prompt"].split("\u2028")[1]
    require(prompt == parts["copied"], "The review prompts differ")
    files = re.findall(r"`([A-Za-z_0-9]+\.txt)`", parts["inputs"])
    require(set(files) == {"deepseek_p1.txt", "Gemini_Chat_p1.txt"},
            "Check the reported inputs")
    clause = parts["excerpt"].removeprefix("> ").removesuffix(".")
    require(clause in parts["split"].replace("*", ""), "Check the quoted clause")
    return {
        "question_labels": len(questions),
        "reply_labels": len(replies),
        "claude_triggers": len(first),
        "gemini_repeated": len(repeated.split(", ")),
        "gemini_additions": parts["repeat"].count("•"),
        "deepseek_originals": len(carried),
        "deepseek_v12_additions": len(added.split("; ")),
        "deepseek_new": parts["inventory"].count("\n- "),
        "identical_prompt_characters": len(prompt),
        "chatgpt_reported_exports": len(files),
    }


def verify(root):
    frozen = (HERE / "trail.json").read_bytes()
    require(digest(frozen) == INDEX_SHA256, "The frozen index changed")
    index = json.loads(frozen)
    require(index["commit"] == COMMIT and index["repository"] == REPO,
            "Unexpected source revision")
    report = (HERE / "TRAIL.md").read_text(encoding="utf-8")
    parts = {}
    for source in index["sources"]:
        path = source["path"]
        if root:
            data = (root / path).read_bytes()
            require(digest(data) == source["sha256"], f"File mismatch in {path}")
            lines = data.decode("utf-8").split("\n")
        for key, (start, end, fingerprint) in source["anchors"].items():
            fragment = f"#L{start}" + (f"-L{end}" if end > start else "")
            link = f"[{key}]: {PREFIX}{path}{fragment}"
            require(link in report.splitlines() and f"][{key}]" in report,
                    f"Missing report anchor {key}")
            if root:
                excerpt = "\n".join(lines[start - 1:end])
                require(digest(excerpt.encode()) == fingerprint, f"Check {key}")
                parts[key] = excerpt
    counts = index["measurements"]
    if root:
        require(measure(parts) == counts, "Measurements differ from the index")
        print(f"PASS   Verified four source files and {len(parts)} spans. Recomputed counts.")
    else:
        print("PASS   Frozen index and report links checked offline. No raw files read.")
    print("Recorded counts")
    for key, value in counts.items():
        print(f"  {key:<30} {value}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="check the frozen index (default)")
    mode.add_argument("--raw", type=Path, metavar="CHECKOUT", help="also check local sources")
    try:
        verify(parser.parse_args().raw)
    except (OSError, ValueError, IndexError, TypeError) as error:
        parser.exit(1, f"FAIL   {error}\n")
