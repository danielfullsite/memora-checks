"""Build the page from the frozen rankings of rank-v4, v5 and v6. Python 3.11+ standard library.

    python research/what-the-average-hides/build.py . docs/what-the-average-hides/index.html

Only IDs, labels and positions go into the page. No question or document text.
"""
import json, sys
from pathlib import Path

CORPORA = ("scifact", "nfcorpus", "arguana", "scidocs", "fiqa")
# list name in the page: (study, arm). "bm25" lives in its own file.
LISTS = (("bm25", "rank-v4", None), ("bi", "rank-v4", "rerank"), ("cross", "rank-v4", "cross"),
         ("q8", "rank-v4", "dense"), ("fp32", "rank-v5", "l6_fp32"), ("l12", "rank-v5", "l12"),
         ("bge", "rank-v5", "bge"), ("mpnet", "rank-v5", "mpnet"), ("t256", "rank-v6", "trunc256"),
         ("c64", "rank-v6", "chunk64"), ("c128", "rank-v6", "chunk128"), ("c256", "rank-v6", "chunk256"))
DEPTH = {"bm25": 10, "bi": 10, "cross": 10}  # the rerankers reorder ten; the rest keep twenty


def build(research):
    out = {"lists": [n for n, _, _ in LISTS], "corpora": []}
    for corpus in CORPORA:
        rows = json.loads((research / "rank-v4" / f"{corpus}.bm25.json").read_text())
        runs = {s: json.loads((research / s / f"{corpus}.json").read_text())
                for s in ("rank-v4", "rank-v5", "rank-v6")}
        qs = []
        for row in rows:
            q, gold = row["id"], set(row["gold"])
            ranked = []
            for name, study, arm in LISTS:
                ids = (row["before"] if arm is None else runs[study][q][arm])[:DEPTH.get(name, 20)]
                if corpus == "arguana":  # a query's own text is in the collection and is never the answer
                    ids = [d for d in ids if d != q]
                ranked.append({d: p for p, d in enumerate(ids, 1) if d in gold})
            docs = sorted({d for r in ranked for d in r}, key=lambda d: (min(r.get(d, 99) for r in ranked), d))
            # one letter per list: a = first place, t = twentieth, "." = absent
            qs.append("|".join([q, str(len(gold))] + [
                d + ":" + "".join(chr(96 + r[d]) if d in r else "." for r in ranked) for d in docs]))
        out["corpora"].append({"id": corpus, "q": "\n".join(qs)})
    return out


if __name__ == "__main__":
    repo, target = Path(sys.argv[1]), Path(sys.argv[2])
    data = json.dumps(build(repo / "research"), separators=(",", ":"))
    assert "<" not in data
    html = Path(__file__).with_name("template.html").read_text()
    logo = (repo / "docs/brand/memora.svg").read_text()
    logo = logo[logo.index("<svg"):].replace('width="1024" height="1024" role="img" aria-label="Memora"', 'aria-hidden="true"').strip()
    target.write_text(html.replace("%LOGO%", logo).replace("%DATA%", data))
    print(target, target.stat().st_size)
