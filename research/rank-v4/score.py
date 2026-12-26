"""Offline replay of research/rank-v4. Python 3.11+ standard library. Run from research/rank-v4.

Per corpus and arm, prints [macro recall@10, MRR@10] for BM25 and for the arm, then the
paired counts over queries whose judged-hit set at 10 is identical and nonempty in both lists:
n = queries, same = that subset, down/up = first judged hit later/earlier, out3/in3 = crossings
of position 3. Compare the output with results.txt.
"""
import json, sys
from pathlib import Path
from statistics import mean

CORPORA = ("scifact", "nfcorpus", "arguana", "scidocs", "fiqa")
ARMS = ("dense", "hybrid", "rerank", "cross")

def hits(ids, gold):
    return {d: p for p, d in enumerate(ids[:10], 1) if d in gold}

def measure(pairs):
    kept = [(a, b) for a, b in pairs if a and a.keys() == b.keys()]
    pos = [(min(a.values()), min(b.values())) for a, b in kept]
    return dict(n=len(pairs), same=len(pos), down=sum(i < j for i, j in pos), up=sum(i > j for i, j in pos),
                out3=sum(i <= 3 < j for i, j in pos), in3=sum(j <= 3 < i for i, j in pos))

def load(corpus):
    if corpus in ("scifact", "nfcorpus"):
        rows = json.loads(Path("../rank-v2", corpus + ".json").read_text())
    else:
        rows = json.loads(Path(corpus + ".bm25.json").read_text())
    return rows, json.loads(Path(corpus + ".json").read_text())

if __name__ == "__main__":
    for arm in ARMS:
        all_pairs = []
        for corpus in CORPORA:
            if not Path(corpus + ".json").exists():
                continue
            rows, data = load(corpus)
            assert len(data) == len(rows)
            pairs = []
            for row in rows:
                v = data[row["id"]]; lex = row["before"]; gold = set(row["gold"])
                assert len(set(v["dense"])) == len(v["dense"]) == 20
                assert sorted(lex[:10]) == sorted(v["rerank"]) == sorted(v["cross"])
                fusion = {}
                for ranking in (lex, v["dense"]):
                    for i, d in enumerate(ranking, 1):
                        fusion[d] = fusion.get(d, 0) + 1 / (60 + i)
                assert sorted(fusion, key=lambda d: (-fusion[d], d))[:10] == v["hybrid"]
                pairs.append((hits(lex, gold), hits(v[arm], gold), len(gold)))
            all_pairs.extend((a, b) for a, b, _ in pairs)
            def metrics(idx):
                return [round(mean(len(p[idx]) / p[2] for p in pairs), 6),
                        round(mean(1 / min(p[idx].values()) if p[idx] else 0 for p in pairs), 6)]
            print(arm, corpus, metrics(0), metrics(1), measure([(a, b) for a, b, _ in pairs]))
        print(arm, "combined", measure(all_pairs))
