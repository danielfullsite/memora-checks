"""Build v0.2.0 Memora input files from both datasets."""
import json
from pathlib import Path
before,after=[],[]
for name in ('scifact','nfcorpus'):
    run=json.loads(Path(name+'.json').read_text())
    for q in json.loads(Path('../rank-v2',name+'.json').read_text()):
        key=name+'-'+q['id']
        before.append(dict(id=key,k=10,relevant=q['gold'],retrieved=q['before'][:10]))
        after.append(dict(id=key,retrieved=run[q['id']]['rerank']))
for path,data in [('baseline.json',before),('candidate.json',after)]:
    with open(path,'x') as f:
        json.dump(data,f)
