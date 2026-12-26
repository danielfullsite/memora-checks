"""Offline replay of research/rank-v6. Python 3.11+ standard library. Run from research/rank-v6.

Baseline: the rank-v5 arm l6_fp32 (all-MiniLM-L6-v2 fp32, first 128 tokens), read from ../rank-v5/<corpus>.json.
Per arm and corpus prints [macro recall@10, MRR@10] for the baseline and for the arm, then the paired counts:
n = queries, same = judged-hit set at 10 identical and nonempty in both, down/up = first judged hit later/earlier
within that subset, out3/in3 = crossings of position 3, top1 = queries whose first returned document changed,
overlap = mean size of the top-10 intersection. Compare with results.txt.
"""
import json, sys
from pathlib import Path
from statistics import mean

CORPORA = ("scifact", "nfcorpus", "arguana", "scidocs", "fiqa")
ARMS = ("trunc256", "chunk64", "chunk128", "chunk256")

def hits(ids, gold):
    return {d: p for p, d in enumerate(ids[:10], 1) if d in gold}

def measure(pairs):
    kept = [(a, b) for a, b, _, _ in pairs if a and a.keys() == b.keys()]
    pos = [(min(a.values()), min(b.values())) for a, b in kept]
    return dict(n=len(pairs), same=len(pos), down=sum(i < j for i, j in pos), up=sum(i > j for i, j in pos),
                out3=sum(i <= 3 < j for i, j in pos), in3=sum(j <= 3 < i for i, j in pos),
                top1=sum(x[0] != y[0] for _, _, x, y in pairs),
                overlap=round(mean(len(set(x[:10]) & set(y[:10])) for _, _, x, y in pairs), 2))

for arm in ARMS:
    all_pairs = []
    for corpus in CORPORA:
        if not Path(corpus + ".json").exists():
            continue
        rows = json.loads(Path("../rank-v4", corpus + ".bm25.json").read_text())
        base = json.loads(Path("../rank-v5", corpus + ".json").read_text())
        data = json.loads(Path(corpus + ".json").read_text())
        assert len(data) == len(rows) == len(base)
        pairs = []
        for row in rows:
            gold = set(row["gold"]); before = base[row["id"]]["l6_fp32"]; after = data[row["id"]][arm]
            assert len(set(after)) == len(after) == 20
            pairs.append((hits(before, gold), hits(after, gold), before, after, len(gold)))
        all_pairs.extend(p[:4] for p in pairs)
        def metrics(idx):
            return [round(mean(len(p[idx]) / p[4] for p in pairs), 6),
                    round(mean(1 / min(p[idx].values()) if p[idx] else 0 for p in pairs), 6)]
        print(arm, corpus, metrics(0), metrics(1), measure([p[:4] for p in pairs]))
    print(arm, "combined", measure(all_pairs))
