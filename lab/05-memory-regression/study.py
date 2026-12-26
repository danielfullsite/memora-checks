"""Reproduce Lab 05 and verify the downloadable offline kit from a source checkout."""
import argparse
import json
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import benchmark as bm

ROOT = bm.ROOT
CORPUS = "504584e6312869c2da5bfdd4d4fb4c6272b656d38bae339811cca4adb293995c"
EXPORT = "0637566cd206384e466a568ecf7ffcf08ace65802b8a15e06b295e4e2885cc54"


def reproduce():
    data = bm.load()
    bm.require(bm.digest(bm.encode(data)) == CORPUS, "Changed corpus. Version before editing.")
    full = bm.tasks(data)
    prompts = bm.export({r.id: r.prompt for r in full})
    bm.require(bm.digest(prompts) == EXPORT, "Changed prompts")
    notes = {uid: p.splitlines()[-1] for uid, p in bm.sources(data).items()}
    bm.require(len(notes) == 72 and max(map(len, notes.values())) <= 240, "Bad note set")
    short = bm.tasks(data, notes)
    demo = bm.report(data, full, short, bm.overlap(full), bm.overlap(short), details=True)
    html = (ROOT / "explorer.html").read_text(encoding="utf-8")
    start = '<script id="cases" type="application/json">'
    bm.require(html.count(start) == 1 and "</script>" in html.split(start)[1], "Missing data")
    tail = html.split(start)[1].partition("</script>")[2]
    cases = bm.encode(data).replace("<", "\\u003c")
    return {
        "prompts.jsonl": prompts,
        "demo.json": json.dumps(demo, indent=2, ensure_ascii=False) + "\n",
        "explorer.html": html.split(start)[0] + start + cases + "</script>" + tail,
    }


def package(write):
    for name, body in reproduce().items():
        path = ROOT / name
        if write:
            path.write_bytes(body.encode())
        bm.require(path.read_text(encoding="utf-8") == body, f"{name} differs")
    files = ["explorer.html", "CHECK.md", "prompts.jsonl", "benchmark.py", "demo.json",
             "test_benchmark.py", "audit.mjs", "CITATION.cff", "challenge.svg", "challenge-es.svg"]
    files += [g + ".json" for g in bm.GROUPS]
    kit = {f: (ROOT / f).read_text(encoding="utf-8").encode() for f in files}
    for name in ("LICENSE", "NOTICE"):
        kit[name] = (ROOT.parents[1] / name).read_text(encoding="utf-8").encode()
    archive = ROOT / "memora-lab-05.zip"
    if write:
        with ZipFile(archive, "w") as dest:
            for name, content in kit.items():
                info = ZipInfo(name, (2026, 12, 26, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                dest.writestr(info, content, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(archive) as src:
        bm.require(src.namelist() == list(kit), "Unexpected ZIP contents")
        for name, content in kit.items():
            bm.require(src.read(name) == content, f"ZIP mismatch for {name}")
    print("Verified 36 scenarios, 144 prompts, demo, interactive quiz data and offline ZIP.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="rebuild the exports, quiz data and ZIP")
    mode.add_argument("--check", action="store_true", help="verify frozen artifacts (default)")
    package(parser.parse_args().write)
