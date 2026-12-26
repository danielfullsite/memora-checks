"""Audit one signed amount in the last airline reply. See AIRLINE.md."""
import argparse
import csv
import hashlib
import io
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from urllib.request import urlopen

REV = "9daa383b5fe51615248e320759c86a9e100ba5fa"
BASE = f"https://raw.githubusercontent.com/sierra-research/tau2-bench/{REV}/data/tau2/results/final/"
FILES = {
    "claude-3-7-sonnet-20250219_airline_default_gpt-4.1-2025-04-14_4trials.json":
        "40a2c6a246eab27db5cdefda895fbe7f44be78a23d300817248534aa606d66de",
    "gpt-4.1-2025-04-14_airline_default_gpt-4.1-2025-04-14_4trials.json":
        "31d19e79b8ddc5934a60701f913ff5fefb41dee5e68f7b813c26254ab2e2d5c8",
    "gpt-4.1-mini-2025-04-14_airline_base_gpt-4.1-2025-04-14_4trials.json":
        "41788956547a100fb8e34baf159f36dd1f07f0765798a5fdaf917576c5dba9d0",
    "o4-mini-2025-04-16_airline_default_gpt-4.1-2025-04-14_4trials.json":
        "6a3a354c9bce42b52905af096e9cea6f555548acbb17b567fd403c356df7b4ec",
}
POLICY = "10dc0525421521208be39cee235bba84a16e2bcba9899eb93d92cd81d2f62fc4"
CSV = Path(__file__).with_name("airline.csv")
CSV_SHA = "7ac551dc77f1aec26c6e5d654be0ef049627774dea0ca82abab193b72a111dea"
HEADER = ("model,task,trial,simulation,lookup,update,reply,source_group,ledger_usd,reply_usd,"
          "result,reward,passengers,before_per_person_usd,after_per_person_usd,prior_mention")
SCREEN = dict(all=800, one_update=173, final_update=64, ledger_pair=63, comparable=26)
UPDATE = "update_reservation_flights"
DOLLAR = r"\$([0-9]{1,3}(?:,[0-9]{3})+|[0-9]+)"
END = r"(?!\w|[.,][0-9])"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def claim(text):
    """Only unambiguous whole-dollar syntax in this frozen sample."""
    t = text.lower()
    refund = bool(re.search(r"\brefund(?:ed|s)?\b", t))
    charge = bool(re.search(r"\bcharged\b", t))
    if refund == charge or t.count("$") != 1:
        return None
    if re.search(r"\b(per (person|passenger)|each|balance|total (price|fare))\b", t):
        return None
    match = re.search(DOLLAR + END, t)
    if match:
        return int(match[1].replace(",", "")) * (-1 if refund else 1)


def last_mention(messages, lookup, update, amount):
    """Search assistant text strictly between two tool results, including the update request."""
    for index in range(update - 1, lookup, -1):
        m = messages[index]
        if m["role"] == "assistant":
            values = re.findall(DOLLAR + r"(?:\.00)?" + END, m.get("content") or "")
            if any(int(x.replace(",", "")) == abs(amount) for x in values):
                return index
    return -1


def extract(s, counts):
    """Return indices, exact tool texts for local grouping, and signed dollars."""
    m = s["messages"]
    calls = [(i, c) for i, msg in enumerate(m) if msg["role"] == "assistant"
             for c in msg.get("tool_calls") or []]
    updates = [(i, c) for i, c in calls if c["name"] == UPDATE]
    counts["all"] += 1
    if len(updates) != 1:
        return
    counts["one_update"] += 1
    i, c = updates[0]
    if (s["termination_reason"] != "user_stop" or i != len(m) - 4
            or len(m[i]["tool_calls"]) != 1
            or [x["role"] for x in m[i+1:]] != ["tool", "assistant", "user"]
            or m[i+2].get("tool_calls") or not m[i+2].get("content")):
        return
    result = m[i+1]
    if result["error"] or result["id"] != c["id"]:
        return
    counts["final_update"] += 1
    after = json.loads(result["content"])
    booking = c["arguments"]["reservation_id"]
    payments = after["payment_history"]
    if after["reservation_id"] != booking or len(payments) != 2:
        return
    lookups = {x["id"] for j, x in calls if j < i and x["name"] == "get_reservation_details"
               and x["arguments"]["reservation_id"] == booking}
    for j in range(i - 1, -1, -1):
        msg = m[j]
        if msg["role"] == "tool" and msg["id"] in lookups and not msg["error"]:
            before = json.loads(msg["content"])
            if before["reservation_id"] != booking or before["payment_history"] != payments[:1]:
                return
            counts["ledger_pair"] += 1
            amount = claim(m[i+2]["content"])
            if amount is None:
                return
            counts["comparable"] += 1
            # Cross-check every retained row. Do not silently discard a conflicting ledger.
            n = len(before["passengers"])
            require(n == len(after["passengers"]) > 0, "Passenger count changed")
            fares = [sum(f["price"] for f in x["flights"]) for x in (before, after)]
            delta = payments[1]["amount"]
            require(n * (fares[1] - fares[0]) == delta, "Ledger disagrees with flight prices")
            pair = (msg["content"], result["content"])
            return j, i + 1, i + 2, pair, delta, amount, n, fares


def archive(folder, name, fetch):
    path = folder / name
    download = fetch and not path.exists()
    if download:
        folder.mkdir(parents=True, exist_ok=True)
        with urlopen(BASE + name, timeout=60) as response:
            data = response.read()
    else:
        data = path.read_bytes()
    require(hashlib.sha256(data).hexdigest() == FILES[name], f"Wrong SHA-256 for {name}")
    if download:
        with path.open("xb") as out:
            out.write(data)
    return json.loads(data)


def derive(folder, fetch=False):
    counts = Counter()
    groups = defaultdict(dict)
    out = io.StringIO()
    out.write(HEADER + "\n")
    writer = csv.writer(out, lineterminator="\n")
    for name in FILES:
        run = archive(folder, name, fetch)
        policy = run["info"]["environment_info"]["policy"]
        require(hashlib.sha256(policy.encode()).hexdigest() == POLICY, "Airline policy changed")
        model = run["info"]["agent_info"]["llm"]
        sims = run["simulations"]
        keys = {(int(s["task_id"]), s["trial"]) for s in sims}
        require(len(sims) == 200 and keys == {(t, r) for t in range(50) for r in range(4)},
                "Missing or duplicate task/trial")
        for idx, s in enumerate(sims):
            row = extract(s, counts)
            if row is None:
                continue
            j, k, reply, pair, ledger, amount, n, fares = row
            task = s["task_id"]
            group = groups[task].setdefault(pair, len(groups[task]) + 1)
            prior = last_mention(s["messages"], j, k, amount)
            if prior == k - 1:
                # The offline sensitivity count uses the last index. Confirm there is no earlier hit.
                require(last_mention(s["messages"], j, k - 1, amount) == -1, "Earlier mention too")
            writer.writerow([model, task, s["trial"], idx, j, k, reply, group, ledger, amount,
                             "match" if ledger == amount else "mismatch",
                             int(s["reward_info"]["reward"]), n, *fares, prior])
    require(counts == SCREEN, "Screen counts changed")
    print(dict(counts), file=sys.stderr)
    return out.getvalue()


def verify(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    cross, mentions = Counter(), Counter()
    groups = defaultdict(set)
    for r in rows:
        delta = int(r["passengers"]) * (int(r["after_per_person_usd"]) - int(r["before_per_person_usd"]))
        require(delta == int(r["ledger_usd"]), "Ledger disagrees with flight prices")
        result = "match" if delta == int(r["reply_usd"]) else "mismatch"
        require(r["result"] == result, "Incorrect amount label")
        cross[result, r["reward"]] += 1
        prior = int(r["prior_mention"])
        if prior != -1:
            require(int(r["lookup"]) < prior < int(r["update"]), "Invalid prior mention")
            mentions[result, prior == int(r["update"]) - 1] += 1
        groups[r["task"], r["source_group"]].add(result)
    require(mentions == {("match", False): 9, ("mismatch", False): 10, ("mismatch", True): 1},
            "Prior mention counts changed")
    require(cross == {("match", "0"): 8, ("match", "1"): 7,
                      ("mismatch", "0"): 7, ("mismatch", "1"): 4}, "Reward cross-tab changed")
    require(len({r["task"] for r in rows}) == 11 and
            {r["task"] for r in rows if r["result"] == "mismatch"} == {"10", "11", "30", "31", "32", "44"},
            "Task counts changed")
    require({t for (t, g), outcomes in groups.items() if len(outcomes) == 2} == {"11", "30", "32"},
            "Mixed source groups changed")
    require(hashlib.sha256(text.encode()).hexdigest() == CSV_SHA, "Redacted CSV changed")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", type=Path, help="folder containing the four pinned JSON files")
    p.add_argument("--fetch", action="store_true", help="download missing archives into --raw")
    p.add_argument("--check", action="store_true", help="verify the checked-in CSV")
    args = p.parse_args()
    if not args.raw and (args.fetch or not args.check):
        p.error("use --check or supply --raw DIR")
    derived = derive(args.raw, args.fetch) if args.raw else None
    if args.check:
        saved = CSV.read_text(encoding="utf-8")
        verify(saved)
        require(derived is None or derived == saved, "Re-derived CSV differs")
        print("Airline OK. 26 replies, 15 matches, 11 mismatches. Reward 1 in 7 matches and 4 mismatches.")
    else:
        sys.stdout.buffer.write(derived.encode())


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError) as exc:
        sys.exit(str(exc))
