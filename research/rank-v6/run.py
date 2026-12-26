"""Give the model more of each document, keep everything else. Run from research/rank-v6.

    python run.py <data_dir> [corpus ...]

The rank-v5 arm l6_fp32 saw only the first 128 tokens of title + body (the median BEIR document here is about
260 tokens long). This run keeps that model (all-MiniLM-L6-v2, fp32 ONNX, pinned by SHA-256) and changes only
what it reads, writing <corpus>.json with the dense top 20 per query of each arm:

    trunc256  the first 256 tokens, one vector per document
    chunk64   64-token windows, no overlap, document score = best window
    chunk128  128-token windows, no overlap, document score = best window
    chunk256  256-token windows, no overlap, document score = best window

Windows are cut on token boundaries with the model's own tokenizer, then re-encoded with the usual special
tokens. Masked mean pooling, L2 normalization, exact cosine in float64. Reads <corpus>.bm25.json from
../rank-v4 (query ids, judged documents) and the BEIR zip in <data_dir>.
"""
import hashlib, json, sys, time, urllib.request, zipfile
from pathlib import Path
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

DATA = Path(sys.argv[1])
MODELS = Path("models"); MODELS.mkdir(exist_ok=True)

def fetch(path, url, sha):
    if not path.exists():
        urllib.request.urlretrieve(url, path)
    assert hashlib.sha256(path.read_bytes()).hexdigest() == sha, path
    return str(path)

L6 = "https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/"
net = ort.InferenceSession(
    fetch(MODELS / "l6_fp32.onnx", L6 + "onnx/model.onnx", "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452"),
    providers=["CPUExecutionProvider"])
tok = Tokenizer.from_file(fetch(MODELS / "l6_tokenizer.json", L6 + "tokenizer.json",
                                "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037"))
INPUTS = {i.name for i in net.get_inputs()}
ARMS = {"trunc256": (256, False), "chunk64": (64, True), "chunk128": (128, True), "chunk256": (256, True)}

def pieces(text, size, split):
    """Character spans of the text, one per window of `size` tokens (or just the first window)."""
    tok.no_truncation(); tok.no_padding()
    offsets = tok.encode(text, add_special_tokens=False).offsets
    if not offsets:
        return [text[:1] or " "]
    spans = []
    for start in range(0, len(offsets), size):
        spans.append(text[offsets[start][0]:offsets[min(start + size, len(offsets)) - 1][1]])
        if not split:
            break
    return spans

def encode(texts, size):
    tok.enable_truncation(max_length=size + 2); tok.enable_padding()
    out = []
    for start in range(0, len(texts), 64):
        batch = tok.encode_batch(texts[start:start + 64])
        mask = np.array([x.attention_mask for x in batch], dtype=np.int64)
        feed = {"input_ids": np.array([x.ids for x in batch], dtype=np.int64), "attention_mask": mask}
        if "token_type_ids" in INPUTS:
            feed["token_type_ids"] = np.zeros_like(mask)
        hidden = net.run(None, feed)[0].astype(np.float64)
        vectors = (hidden * mask[:, :, None]).sum(1) / mask.sum(1)[:, None]
        out.extend(vectors / np.linalg.norm(vectors, axis=1, keepdims=True))
        if start % 16384 == 0: print(f"  encode {start}/{len(texts)}", flush=True)
    return np.array(out)

for name in sys.argv[2:] or ("scifact", "nfcorpus", "arguana", "scidocs", "fiqa"):
    t0 = time.time(); print(name, flush=True)
    with zipfile.ZipFile(DATA / (name + ".zip")) as z:
        docs = {r["_id"]: r["title"] + " " + r["text"] for r in map(json.loads, z.open(name + "/corpus.jsonl"))}
        qs = {r["_id"]: r["text"] for r in map(json.loads, z.open(name + "/queries.jsonl"))}
    rows = json.loads(Path("../rank-v4", name + ".bm25.json").read_text())
    ids = sorted(docs)
    output = {r["id"]: {} for r in rows}
    q_vec = encode([qs[r["id"]] for r in rows], 128)
    for arm, (size, split) in ARMS.items():
        owner, texts = [], []
        for i, d in enumerate(ids):
            for span in pieces(docs[d], size, split):
                owner.append(i); texts.append(span)
        print(f"  {arm}: {len(texts)} pieces for {len(ids)} documents", flush=True)
        piece_vec = encode(texts, size)
        owner = np.array(owner)
        for k, r in enumerate(rows):
            sim = piece_vec @ q_vec[k]
            best = np.full(len(ids), -2.0)
            np.maximum.at(best, owner, sim)
            top = np.argpartition(-best, 20)[:20]
            top = sorted(top, key=lambda i: (-best[i], ids[i]))
            output[r["id"]][arm] = [ids[i] for i in top]
        print(f"  {arm} done {time.time() - t0:.0f}s", flush=True)
    Path(name + ".json").write_text(json.dumps(output, separators=(",", ":")) + "\n")
