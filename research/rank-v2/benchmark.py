"""Memora rank budget v2. Python 3.11+, standard library. Run from this directory."""
import collections, hashlib, json, math, re, sys, urllib.request, zipfile
from pathlib import Path

HASH = {"scifact":"536e14446a0ba56ed1398ab1055f39fe852686ecad24a6306c80c490fa8e0165",
        "nfcorpus":"efe5be03f8c5b86a5870102d0599d227c8c6e2484328e68c6522560385671b0b"}
URL = "https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/"
def tokens(text):
    return re.findall("[a-z0-9]+", text.lower())

def run(name):
    path = Path(name+".zip")
    if not path.exists():
        urllib.request.urlretrieve(URL+path.name, path)
    if hashlib.sha256(path.read_bytes()).hexdigest()!=HASH[name]:
        raise ValueError("Archive changed: "+name)
    with zipfile.ZipFile(path) as z:
        def lines(file):
            return z.read(name+"/"+file).decode().splitlines()
        qrels = collections.defaultdict(set)
        for line in lines("qrels/test.tsv")[1:]:
            q,d,s=line.split()
            if int(s)>0: qrels[q].add(d)
        queries = {r["_id"]:r["text"] for r in map(json.loads,lines("queries.jsonl"))}
        docs = {}
        df = collections.Counter()
        for r in map(json.loads, lines("corpus.jsonl")):
            tf = collections.Counter(tokens(r["title"]+" "+r["text"]))
            docs[r["_id"]] = (tf,tf.total())
            df.update(tf.keys())
    n=len(docs)
    avg=sum(length for tf,length in docs.values())/n
    assert (n,len(qrels))=={"scifact":(5183,300),"nfcorpus":(3633,323)}[name]
    runs=[]
    for q,gold in sorted(qrels.items()):
        assert gold <= docs.keys()
        terms={w:math.log((n+1)/(df[w]+0.5)) for w in sorted(set(tokens(queries[q])))}
        scores=[]
        for doc,(tf,length) in docs.items():
            matched=[(tf[w],idf) for w,idf in terms.items() if w in tf]
            if not matched: continue
            pair=[sum(idf*(f*2.2)/(f+1.2*(1-b+b*length/avg)) for f,idf in matched)
                  for b in (0.75,0)]
            scores.append((doc,*pair))
        a,b=([s[0] for s in sorted(scores,key=lambda s:(-s[i],s[0]))[:20]] for i in (1,2))
        runs.append(dict(id=q,gold=sorted(gold),before=a,after=b))
    return runs

def measure(rows,k):
    result=collections.Counter()
    for r in rows:
        gold=set(r["gold"])
        a,b=r["before"][:k],r["after"][:k]
        x,y=gold.intersection(a),gold.intersection(b)
        i,j=(next((p for p,d in enumerate(z,1) if d in gold),0) for z in (a,b))
        result["before"]+=len(x)/len(gold)
        result["after"]+=len(y)/len(gold)
        result["same_hits"]+=bool(x) and x==y
        result["down"]+=bool(x) and x==y and i<j
        result["up"]+=bool(x) and x==y and i>j
        result["lost3"]+=bool(x) and x==y and i<=3<j
        result["gained3"]+=bool(x) and x==y and j<=3<i
    return dict(k=k,n=len(rows),**{s:round(v/len(rows),8) if s in ("before","after") else v for s,v in result.items()})

if __name__=="__main__":
    for name in HASH:
        path=Path(name+".json")
        if "--offline" in sys.argv:
            rows=json.loads(path.read_text())
        else:
            rows=run(name)
            path.write_text(json.dumps(rows,separators=(",",":"))+"\n")
        print(name)
        for k in (5,10,20):
            print(json.dumps(measure(rows,k),sort_keys=True))
