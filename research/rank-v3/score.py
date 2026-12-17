"""Offline replay. Python 3.11+ standard library."""
import json
from pathlib import Path
from statistics import mean

def measure(pairs):
    total=len(pairs)
    kept=[(a,b) for a,b in pairs if a and a.keys()==b.keys()]
    pos=[(min(a.values()),min(b.values())) for a,b in kept]
    return dict(n=total, same=len(pos), down=sum(i<j for i,j in pos),
                up=sum(i>j for i,j in pos), out3=sum(i<=3<j for i,j in pos),
                in3=sum(j<=3<i for i,j in pos))

for mode in ["dense","hybrid","rerank"]:
    all_pairs=[]
    for corpus in ("scifact","nfcorpus"):
        base=json.loads(Path("../rank-v2",corpus+".json").read_text())
        data=json.loads(Path(corpus+".json").read_text())
        assert len(data)==len(base)==(300 if corpus=="scifact" else 323)
        pairs=[]
        for row in base:
            v=data[row["id"]]
            lexical=row["before"]
            assert len(set(v["dense"]))==len(v["dense"])==20
            assert sorted(lexical[:10])==sorted(v["rerank"])
            scores={}
            for ranking in (lexical,v["dense"]):
                for i,d in enumerate(ranking,1):
                    scores[d]=scores.get(d,0)+1/(60+i)
            assert sorted(scores,key=lambda d:(-scores[d],d))[:10]==v["hybrid"]
            def hits(ids):
                return {d:p for p,d in enumerate(ids[:10],1) if d in row["gold"]}
            pairs.append((hits(lexical),hits(v[mode])))
        all_pairs.extend(pairs)
        def metrics(idx):
            return [round(mean(len(p[idx])/len(row["gold"]) for p,row in zip(pairs,base)),6),
                    round(mean(1/min(p[idx].values()) if p[idx] else 0 for p in pairs),6)]
        print(mode,corpus,metrics(0),metrics(1),measure(pairs))
    print(mode,"combined",measure(all_pairs))
