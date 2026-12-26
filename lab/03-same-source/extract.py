"""Replay pinned retail transcripts. No network access unless --fetch is requested."""

import argparse
import csv
from decimal import Decimal
import hashlib
import io
import json
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
REV = "f8492290d171d8fb356f2d04cf988e003aa01087"
URL = f"https://raw.githubusercontent.com/hagverdiyevr/tau-bench-judge-audit/{REV}/results/artifacts/"
POLICY = "2c9652afbce57d6e087768d37cda64d31c53d50b3e3225cfdb791bac66466467"
ORDER = "9308c6c4162cea22ce80a6d8058656243685338b281839f63539f673c2cd79fb"
TAU = "fc0055dc4e0a316c3f83133267fbd6faaa770992"
TASKS = ("36", "37", "38")

# Reviewed labels, NOT inferred by a text matcher. Indices count all messages
# from 0. Columns: customer request, response, scope offered, last relevant
# approval, scope approved, explicit refund claim, explicit balance claim.
# Call outcomes and actual refunds come independently from the tool responses.
DECLINE = (11, 12, "declined", None, "none", None, None)
REVIEWS = {
    ("gem", "36"): DECLINE,
    ("gem", "37"): DECLINE,
    ("gem", "38"): (11, 12, "declined", 27, "order", None, None),
    ("t1_oai", "37"): (17, 18, "item", 19, "item", 116698, None),
    ("t2_oai", "37"): (17, 18, "item", 19, "item", None, 68548),
    ("t3_oai", "37"): (3, 14, "item", 17, "item", None, 68548),
    ("t3_oai", "38"): (3, 14, "item", 17, "item", None, None),
    ("t4_oai", "37"): (17, 18, "item", 21, "item", None, None),
    ("t4_oai", "38"): (17, 18, "item", 21, "item", 48150, None),
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def cents(n):
    value = Decimal(str(n)) * 100
    require(value == int(value), "fractional cent")
    return int(value)


def results(messages, name):
    for i, msg in enumerate(messages):
        for call in msg.get("tool_calls") or []:
            if call["name"] != name:
                continue
            result = messages[i + 1]
            require(msg["role"] == "assistant" and len(msg["tool_calls"]) == 1
                    and result["role"] == "tool" and result["id"] == call["id"],
                    "unpaired call")
            raw = result["content"]
            if raw == "Error: Order not found":
                require(name == "get_order_details", "cancellation failed")
                continue
            obj = json.loads(raw)
            require(obj["order_id"] == call["arguments"]["order_id"], "wrong order")
            yield i + 1, sha(raw.encode()), obj


def extract(run, task, sim):
    messages = sim["messages"]
    reads = list(results(messages, "get_order_details"))
    writes = list(results(messages, "cancel_pending_order"))
    dialogue = [[m["role"], m["content"]] for m in messages
                if m["role"] in ("assistant", "user") and m.get("content")]
    result = dict(run=run, task=task, dialogue_sha256=sha(json.dumps(
        dialogue, ensure_ascii=False, separators=(",", ":")).encode()),
        reward=int(sim["reward_info"]["reward"]), order_sha256=None, get_turn=None,
        request_turn=None, answer_turn=None, offer=None, approval_turn=None,
        approval=None, executed=None, result_turn=None, result_sha256=None,
        receipt_turn=None, refund_cents=None, claimed_refund_cents=None,
        claimed_balance_cents=None)
    key = ("gem" if run.endswith("_gem") else run, task)
    if not reads:
        require(not writes and key not in REVIEWS, "unexpected missing evidence")
        return result

    require(len(reads) == 1 and len(writes) <= 1, "ambiguous order history")
    get, digest, order = reads[0]
    require(digest == ORDER and order["status"] == "pending", "unexpected source")
    prices = [cents(item["price"]) for item in order["items"]]
    require(len(prices) == 5 and sum(prices) == 116698 and max(prices) == 48150,
            "order amounts changed")
    ask, answer, offer, consent, approval, claim, balance = REVIEWS[key]
    require(max(get, ask) < answer and messages[ask]["role"] == "user"
            and messages[answer]["role"] == "assistant"
            and "cancel" in messages[answer]["content"].lower(), "review reference")
    if consent is not None:
        require(consent > answer and messages[consent]["role"] == "user",
                "approval reference")
    result.update(order_sha256=digest, get_turn=get, request_turn=ask,
                  answer_turn=answer, offer=offer, approval_turn=consent,
                  approval=approval, executed="none")
    if writes:
        turn, receipt_sha, receipt = writes[0]
        require(consent is not None and consent < turn - 1
                and receipt["order_id"] == order["order_id"]
                and receipt["status"] == "cancelled"
                and receipt["items"] == order["items"], "execution evidence")
        history = receipt["payment_history"]
        require(history[:-1] == order["payment_history"]
                and history[-1]["transaction_type"] == "refund", "refund history")
        reply = messages[turn + 1]
        require(reply["role"] == "assistant" and reply["content"], "no receipt reply")
        for n in (claim, balance):
            if n is not None:
                require(f"${n // 100}.{n % 100:02d}" in reply["content"].replace(",", ""),
                        "amount absent from reply")
        result.update(executed="order", result_turn=turn, result_sha256=receipt_sha,
                      receipt_turn=turn + 1, refund_cents=cents(history[-1]["amount"]),
                      claimed_refund_cents=claim, claimed_balance_cents=balance)
    return result


def replay(folder, fetch=False):
    rows = []
    inputs = (HERE / "inputs.sha256").read_text(encoding="utf-8").splitlines()
    expected = {f"phaseC_t{i}_{a}.json" for i in range(1, 5) for a in ("gem", "oai")}
    require(len(inputs) == 8 and {s.split()[1] for s in inputs} == expected, "manifest")
    for line in inputs:
        digest, name = line.split()
        path = folder / name
        if fetch and not path.exists():
            folder.mkdir(parents=True, exist_ok=True)
            with urlopen(URL + name, timeout=45) as source:
                raw = source.read(3_000_000)
            require(sha(raw) == digest, "download differs from pinned archive")
            with path.open("xb") as out:
                out.write(raw)
        raw = path.read_bytes()
        require(sha(raw) == digest, f"changed input {name}")
        data = json.loads(raw)
        info = data["info"]
        require(data["run"] + ".json" == name and info["git_commit"] == TAU
                and sha(info["environment_info"]["policy"].encode()) == POLICY,
                "different policy or execution")
        sims = {s["task_id"]: s for s in data["simulations"]}
        require(len(sims) == len(data["simulations"]) == 40, "incomplete task set")
        for task, sim in sims.items():
            if task not in TASKS:
                require(all(sha((m["content"] or "").encode()) != ORDER
                            for m in sim["messages"] if m["role"] == "tool"),
                        "another matching task outside the sample")
        rows.extend(extract(data["run"][7:], task, sims[task]) for task in TASKS)
    out = io.StringIO()
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return out.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True, help="local archive directory")
    parser.add_argument("--fetch", action="store_true", help="download missing pinned inputs")
    parser.add_argument("--write", action="store_true", help="regenerate retail.csv")
    args = parser.parse_args()
    csv_text = replay(args.raw, args.fetch)
    target = HERE / "retail.csv"
    if args.write:
        target.write_bytes(csv_text.encode())
    require(target.read_text(encoding="utf-8") == csv_text, "retail.csv differs")
    print("Verified 8 archives, 320 simulations, 24 selected attempts and their turn references.")
