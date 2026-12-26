"""Recount the page's figures straight from the study files, without build.py, and compare them with the published ones.

    python research/what-the-average-hides/recount.py . counts.json
"""
import json, sys
from pathlib import Path
R = Path(sys.argv[1]) / "research"
J = lambda s, c: json.loads((R / s / f"{c}.json").read_text())
CS = ["scifact", "nfcorpus", "arguana", "scidocs", "fiqa"]
P = {"crossencoder": (None, ("rank-v4", "cross"), 10), "biencoder": (None, ("rank-v4", "rerank"), 10)}
for n, a in (("mpnet", "mpnet"), ("bge", "bge"), ("minilm12", "l12"), ("fp32", "l6_fp32")): P[n] = (("rank-v4", "dense"), ("rank-v5", a), 20)
for n, a in (("read256", "trunc256"), ("chunks256", "chunk256"), ("chunks128", "chunk128"), ("chunks64", "chunk64")): P[n] = (("rank-v5", "l6_fp32"), ("rank-v6", a), 20)
F = {(s, c): J(s, c) for s in ("rank-v4", "rank-v5", "rank-v6") for c in CS}
B = {c: J("rank-v4", c + ".bm25") for c in CS}
out = {}
for name, (old, new, depth) in P.items():
    res = {str(k): dict(lost=[], gained=[], kept=0, none=0) for k in (1, 3, 5, 10)}; ra = rb = 0
    ranks = {}
    for c in CS:
        for row in B[c]:
            q, g = row["id"], set(row["gold"])
            a = [d for d in (row["before"] if old is None else F[old[0], c][q][old[1]])[:depth] if not (c == "arguana" and d == q)]
            b = [d for d in F[new[0], c][q][new[1]][:depth] if not (c == "arguana" and d == q)]
            ra += len(g.intersection(a[:10])) / len(g); rb += len(g.intersection(b[:10])) / len(g)
            fa = next((i for i, d in enumerate(a, 1) if d in g), 0); fb = next((i for i, d in enumerate(b, 1) if d in g), 0)
            ranks[c + "/" + q] = [fa, fb]
            for k in (1, 3, 5, 10):
                A, Z = any(d in g for d in a[:k]), any(d in g for d in b[:k]); r = res[str(k)]
                if A and Z: r["kept"] += 1
                elif A: r["lost"].append(c + "/" + q)
                elif Z: r["gained"].append(c + "/" + q)
                else: r["none"] += 1
    out[name] = dict(k=res, recall=[f"{ra/3672:.3f}", f"{rb/3672:.3f}"], ranks=ranks)
json.dump(out, open(sys.argv[2], "w"))
t = {n: (len(o["k"]["3"]["lost"]), len(o["k"]["3"]["gained"]), o["recall"]) for n, o in out.items()}
print(t)
# figures already published after the ArguAna correction
assert t["crossencoder"][:2] == (182, 386) and t["biencoder"][:2] == (184, 432)
assert t["mpnet"] == (323, 376, ["0.511", "0.530"]) and t["fp32"] == (104, 83, ["0.511", "0.509"])
assert t["minilm12"][2] == ["0.511", "0.512"] and t["bge"][2] == ["0.511", "0.493"]
assert [t[n][2][1] for n in ("read256", "chunks64", "chunks128", "chunks256")] == ["0.518", "0.487", "0.500", "0.516"]
kept = lambda n: out[n]["k"]["3"]["kept"]
assert kept("crossencoder") + 182 == 1500 and kept("crossencoder") + 386 == 1704
assert kept("mpnet") + 323 == 1799 and kept("mpnet") + 376 == 1852 and kept("fp32") + 83 == 1778
print("published figures match")
