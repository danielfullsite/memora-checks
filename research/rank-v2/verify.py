"""Independent top-10 check against original BEIR judgments and fixed report counts."""
import json,zipfile,collections
from pathlib import Path
for name,n,counts in [('scifact',300,[228,35,18,9,3]),('nfcorpus',323,[161,22,19,4,4])]:
    with zipfile.ZipFile(name+'.zip') as z:
        gold=collections.defaultdict(set)
        for line in z.read(name+'/qrels/test.tsv').decode().splitlines()[1:]:
            q,d,s=line.split()
            if int(s)>0:gold[q].add(d)
    rows=json.loads(Path(name+'.json').read_text())
    assert len(rows)==n and set(gold)=={r['id'] for r in rows}
    total=[0]*5
    for r in rows:
        labels=gold[r['id']]
        assert labels==set(r['gold'])
        ranks=[]
        for attr in ('before','after'):
            docs=r[attr][:10]
            assert len(set(docs))==len(docs)
            ranks.append({d:docs.index(d)+1 for d in labels if d in docs})
        x,y=ranks
        if x and x.keys()==y.keys():
            i,j=min(x.values()),min(y.values())
            total=[a+b for a,b in zip(total,[1,j>i,j<i,i<=3<j,j<=3<i])]
    assert total==counts
    print(name,total)
