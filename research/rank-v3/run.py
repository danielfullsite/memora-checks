"""Compare against Memora v2 BM25 rankings. Run from research/rank-v3."""
import hashlib,json,urllib.request,zipfile
from pathlib import Path
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

v2=Path("../rank-v2")
def fetch(path,url,sha):
    if not path.exists():
        urllib.request.urlretrieve(url,path)
    assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
    return str(path)

hub="https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/"
model=fetch(Path("mini.onnx"),hub+"onnx/model_quint8_avx2.onnx","b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21")
tok=Tokenizer.from_file(fetch(Path("tokenizer.json"),hub+"tokenizer.json","be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037"))
tok.enable_truncation(max_length=128)
tok.enable_padding()
opts=ort.SessionOptions()
opts.intra_op_num_threads=4
net=ort.InferenceSession(model,opts,providers=["CPUExecutionProvider"])

def encode(texts):
    out=[]
    for start in range(0,len(texts),32):
        batch=tok.encode_batch(texts[start:start+32])
        mask=np.array([x.attention_mask for x in batch],dtype=np.int64)
        hidden=net.run(None,{"input_ids":np.array([x.ids for x in batch],dtype=np.int64),
            "attention_mask":mask,"token_type_ids":np.zeros_like(mask)})[0]
        vectors=(hidden.astype(np.float64)*mask[:,:,None]).sum(1)/mask.sum(1)[:,None]
        out.extend(vectors/np.linalg.norm(vectors,axis=1,keepdims=True))
        if start%1024==0:print(start,len(texts),flush=True)
    return np.array(out)

for name,sha in [("scifact","536e14446a0ba56ed1398ab1055f39fe852686ecad24a6306c80c490fa8e0165"),
                 ("nfcorpus","efe5be03f8c5b86a5870102d0599d227c8c6e2484328e68c6522560385671b0b")]:
    src=fetch(v2/(name+".zip"),"https://public.ukp.informatik.tu-darmstadt.de/thakur/BEIR/datasets/"+name+".zip",sha)
    with zipfile.ZipFile(src) as z:
        docs={r["_id"]:r["title"]+" "+r["text"] for r in map(json.loads,z.open(name+"/corpus.jsonl"))}
        qs={r["_id"]:r["text"] for r in map(json.loads,z.open(name+"/queries.jsonl"))}
    rows=json.loads((v2/(name+".json")).read_text())
    ids=sorted(docs)
    scores=encode([qs[r["id"]] for r in rows]) @ encode([docs[x] for x in ids]).T
    output={}
    for r,sim in zip(rows,scores):
        cosine=dict(zip(ids,sim))
        dense=sorted(ids,key=lambda x:-cosine[x])[:20]
        lex=r["before"]
        fusion={}
        for ranking in (lex,dense):
            for i,d in enumerate(ranking,1):
                fusion[d]=fusion.get(d,0)+1/(60+i)
        hybrid=sorted(fusion,key=lambda x:(-fusion[x],x))[:10]
        rerank=sorted(lex[:10],key=lambda x:(-cosine[x],x))
        output[r["id"]]=dict(dense=dense,hybrid=hybrid,rerank=rerank)
    Path(name+".json").write_text(json.dumps(output,separators=(",",":"))+"\n")
