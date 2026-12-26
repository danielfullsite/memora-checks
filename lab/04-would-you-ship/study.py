"""Memora Benchmark Lab 04. All comparisons are descriptive, from saved simulations."""
import argparse
import csv
import hashlib
import io
from itertools import combinations
import json
from pathlib import Path
import re
from urllib.request import urlopen
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from compare import compare

ROOT = Path(__file__).resolve().parent
PIN = "9daa383b5fe51615248e320759c86a9e100ba5fa"
URL = f"https://raw.githubusercontent.com/sierra-research/tau2-bench/{PIN}/data/tau2/results/final/"
COUNTS = {"airline": 50, "retail": 114}
AGENTS = {"claude": "claude-3-7-sonnet-20250219", "gpt": "gpt-4.1-2025-04-14",
          "gpt-mini": "gpt-4.1-mini-2025-04-14", "o4": "o4-mini-2025-04-16"}
SEEDS = (626729, 373753, 361454, 1567)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def as_csv(rows):
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return output.getvalue()


def extract(raw, fetch=False):
    manifest = {line.split()[1]: line.split()[0] for line in
                (ROOT / "inputs.sha256").read_text(encoding="utf-8").splitlines()}
    require(len(manifest) == 8, "Expected eight archive pins")
    records, traces = [], {}
    for domain, n in COUNTS.items():
        tasks, policy = None, None
        for agent, model in AGENTS.items():
            variant = "base" if agent == "gpt-mini" else "default"
            name = f"{model}_{domain}_{variant}_gpt-4.1-2025-04-14_4trials.json"
            path = raw / name
            download = fetch and not path.exists()
            if download:
                raw.mkdir(parents=True, exist_ok=True)
                with urlopen(URL + name, timeout=60) as source:
                    data = source.read(32_000_000)
            else:
                data = path.read_bytes()
            require(hashlib.sha256(data).hexdigest() == manifest[name], f"Changed archive {name}")
            if download:
                with path.open("xb") as output:
                    output.write(data)
            run = json.loads(data)
            info = run["info"]
            require(info["agent_info"]["llm"] == model
                    and info["user_info"]["llm"] == AGENTS["gpt"], "Model changed")
            listed = sorted(run["tasks"], key=lambda t: int(t["id"]))
            require([int(t["id"]) for t in listed] == list(range(n)), "Task grid changed")
            if tasks is None:
                tasks, policy = listed, info["environment_info"]["policy"]
            require(tasks == listed and policy == info["environment_info"]["policy"],
                    "Mismatched tasks or policy")
            outcomes = {}
            for s in run["simulations"]:
                task, trial = int(s["task_id"]), s["trial"]
                key = task, trial
                reward = s["reward_info"]["reward"]
                require(key not in outcomes and 0 <= task < n and 0 <= trial < 4
                        and s["seed"] == SEEDS[trial] and reward in (0, 1), "Invalid slot")
                outcomes[key] = int(reward)
                if domain == "airline" and agent in ("claude", "o4") and task in (30, 42):
                    traces[agent, task, trial] = (tasks[task], s)
            require(len(outcomes) == 4 * n, "Missing trials")
            records.extend(dict(domain=domain, agent=agent, task=i,
                                **{f"t{k}": outcomes[i, k] for k in range(4)}) for i in range(n))
    return as_csv(records), traces


def parse(text):
    matrix = {d: {a: {} for a in AGENTS} for d in COUNTS}
    reader = csv.DictReader(io.StringIO(text))
    require(reader.fieldnames == ["domain", "agent", "task", "t0", "t1", "t2", "t3"],
            "Bad outcome header")
    for row in reader:
        group = matrix[row["domain"]][row["agent"]]
        i = int(row["task"])
        require(i not in group and None not in row and all(row[f"t{j}"] in ("0", "1")
                for j in range(4)), "Invalid outcome row")
        group[i] = tuple(int(row[f"t{j}"]) for j in range(4))
    for domain, n in COUNTS.items():
        require(all(set(group) == set(range(n)) for group in matrix[domain].values()),
                "Incomplete tasks")
    return matrix


def results(matrix):
    comparisons = []
    for domain, data in matrix.items():
        order = sorted(data, key=lambda agent: sum(map(sum, data[agent].values())))
        for a, b in combinations(order, 2):
            counts = compare(data[a], data[b])
            require(counts["before_wins"] < counts["after_wins"], "Expected unequal totals")
            comparisons.append(dict(domain=domain, before=a, after=b, **counts))
    return comparisons


def sensitivity(matrix, pairs):
    output = []
    for row in pairs:
        data = matrix[row["domain"]]
        left, right = data[row["before"]], data[row["after"]]
        diff = [[b - a for a, b in zip(left[i], right[i])] for i in left]
        by_trial = [sum(t) for t in zip(*diff)]
        # For two sets of successful trials A and B, losses = |A| - |A ∩ B|.
        # Bounds permit any re-pairing within each task, keeping both margins.
        low = sum(max(0, -sum(d)) for d in diff)
        high = sum(min(sum(left[k]), 4 - sum(right[k])) for k in left)
        require(low <= row["losses"] <= high, "Inconsistent losses")
        output.append(dict(domain=row["domain"], before=row["before"], after=row["after"],
                           min_losses=low, max_losses=high,
                           **{f"net_t{i}": v for i, v in enumerate(by_trial)},
                           declines_both_halves=sum(sum(d[:2]) < 0 and sum(d[2:]) < 0 for d in diff)))
    return output


def tool_results(messages, name):
    for i, msg in enumerate(messages):
        if msg["role"] != "assistant":
            continue
        for c in msg.get("tool_calls") or []:
            if c["name"] != name:
                continue
            hits = [(j, r) for j, r in enumerate(messages) if j > i and r["role"] == "tool"
                    and r["id"] == c["id"]]
            require(len(hits) == 1 and not hits[0][1]["error"], "Unlinked action")
            turn, response = hits[0]
            body = json.loads(response["content"])
            require(body["reservation_id"] == c["arguments"]["reservation_id"], "Wrong booking")
            yield turn, body, response["content"]


def case_rows(traces):
    """Two named examples in a single comparison. No universal text grader."""
    rows = []
    for agent in ("claude", "o4"):
        for i in range(4):
            task, cancel = traces[agent, 42, i]
            _, flight = traces[agent, 30, i]
            expected = {c["arguments"]["reservation_id"]
                        for c in task["evaluation_criteria"]["actions"]
                        if c["name"] == "cancel_reservation"}
            calls = list(tool_results(cancel["messages"], "cancel_reservation"))
            actual = {r["reservation_id"] for _, r, _ in calls}
            require(len(expected) == 2 and len(calls) == len(actual)
                    and all(r["status"] == "cancelled" for _, r, _ in calls), "Cancellation evidence")
            m = flight["messages"]
            (lookup, old, text_before), = tool_results(m, "get_reservation_details")
            (update, new, text_after), = tool_results(m, "update_reservation_flights")
            require(lookup < update and old["reservation_id"] == new["reservation_id"]
                    and new["payment_history"][:-1] == old["payment_history"]
                    and old["passengers"] == new["passengers"], "Broken booking history")
            def fares(record):
                return sum(seg["price"] for seg in record["flights"])
            refund = -new["payment_history"][-1]["amount"]
            require(refund == (fares(old) - fares(new)) * len(new["passengers"]), "Wrong delta")
            reply = m[update + 1]
            text = reply["content"]
            require(reply["role"] == "assistant" and text and text.count("$") == 1
                    and "refund" in text.lower(), "Ambiguous receipt")
            (amount,) = re.findall(r"\$([0-9]+)(?!\w|[.,][0-9])", text)
            rows.append(dict(agent=agent, trial=i, reward42=int(cancel["reward_info"]["reward"]),
                             cancelled=len(actual), extra=len(actual-expected), missing=len(expected-actual),
                             reward30=int(flight["reward_info"]["reward"]), lookup=lookup,
                             update=update, reply=update+1, refund_usd=refund, stated_usd=int(amount),
                             lookup_sha256=hashlib.sha256(text_before.encode()).hexdigest(),
                             update_sha256=hashlib.sha256(text_after.encode()).hexdigest()))
    return as_csv(rows)


def browser_data(matrix):
    data = {d: {agent: [sum(runs[k]) for k in range(COUNTS[d])]
                for agent, runs in agents.items()} for d, agents in matrix.items()}
    return json.dumps(data, separators=(",", ":"))


def checked(path, text, write):
    target = ROOT / path
    if write:
        target.write_bytes(text.encode())
    require(target.read_text(encoding="utf-8") == text, f"{path} differs")


def bundle(write):
    files = ("explorer.html", "compare.py", "example.csv", "CHECK.md", "results.csv",
             "successes.csv", "sensitivity.csv", "cases.csv", "challenge.svg",
             "challenge-es.svg", "NOTICE.txt")
    contents = {name: (ROOT / name).read_text(encoding="utf-8").encode() for name in files}
    contents["LICENSE"] = (ROOT.parents[1] / "LICENSE").read_text(encoding="utf-8").encode()
    path = ROOT / "memora-lab-04.zip"
    if write:
        with ZipFile(path, "w") as out:
            for name, data in contents.items():
                info = ZipInfo(name, date_time=(2025, 6, 1, 0, 0, 0))
                info.create_system = 3
                info.external_attr = 0o100644 << 16
                out.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(path) as src:
        require(src.namelist() == list(contents), "Unexpected ZIP member")
        for name, data in contents.items():
            require(src.read(name) == data, f"ZIP differs for {name}")


def verify_cases(text, matrix):
    rows = list(csv.DictReader(io.StringIO(text)))
    require(len(rows) == 8, "Missing case")
    for row in rows:
        agent, t = row["agent"], int(row["trial"])
        for task in (30, 42):
            require(int(row[f"reward{task}"]) == matrix["airline"][agent][task][t], "Wrong reward")
        require(2 + int(row["extra"]) - int(row["missing"]) == int(row["cancelled"]),
                "Wrong count")
    shared = [(a, b) for a, b in zip(rows[:4], rows[4:]) if
              (a["lookup_sha256"], a["update_sha256"]) == (b["lookup_sha256"], b["update_sha256"])]
    require([(a["trial"], a["stated_usd"], b["stated_usd"]) for a, b in shared] ==
            [("1", "414", "61"), ("2", "414", "207"), ("3", "414", "414")], "Different pair")
    require(all(r["reward30"] == "1" and r["refund_usd"] == "414"
                for pair in shared for r in pair), "Different refund")


def main():
    from figure import card
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--raw", type=Path, help="directory containing the eight archived files")
    p.add_argument("--fetch", action="store_true", help="download missing pinned archives")
    group = p.add_mutually_exclusive_group()
    group.add_argument("--write", action="store_true", help="refresh derived artifacts")
    group.add_argument("--check", action="store_true", help="verify artifacts (default)")
    args = p.parse_args()
    if args.fetch and not args.raw:
        p.error("--fetch needs --raw DIRECTORY")
    if args.raw:
        successes, traces = extract(args.raw, args.fetch)
        cases = case_rows(traces)
    else:
        successes, cases = [(ROOT / name).read_text(encoding="utf-8")
                            for name in ("successes.csv", "cases.csv")]
    for name, text, digest in (
        ("successes.csv", successes, "0108d505a797f67f37ab64d9e5db9b147e0aed72cf167a6d60fea5d247494c11"),
        ("cases.csv", cases, "5f5b1adb5d451dc4521be22160fdde9b3dc2ce6783b3b0a4202b30ee2f6c6e51")
    ):
        require(hashlib.sha256(text.encode()).hexdigest() == digest, f"Unexpected data in {name}")
        checked(name, text, args.write)
    matrix = parse(successes)
    verify_cases(cases, matrix)
    pairs = results(matrix)
    checked("results.csv", as_csv(pairs), args.write)
    checked("sensitivity.csv", as_csv(sensitivity(matrix, pairs)), args.write)
    lead = next(r for r in pairs if (r["domain"], r["before"], r["after"]) ==
                ("airline", "claude", "o4"))
    for es, path in [(False, "challenge.svg"), (True, "challenge-es.svg")]:
        checked(path, card(lead, es), args.write)
    html = (ROOT / "explorer.html").read_text(encoding="utf-8")
    tag = '<script type="application/json" id="results">'
    require(html.count(tag) == 1 and "</script>" in html.split(tag)[1], "Missing data tag")
    _, _, b = html.split(tag)[1].partition("</script>")
    checked("explorer.html", html.split(tag)[0] + tag + browser_data(matrix) + "</script>" + b,
            args.write)
    bundle(args.write)
    print("Verified 2,624 scores, 12 comparisons, two case studies, the explorer and the ZIP.")
    print("Comparisons with a 4/4 to 0/4 task:", sum(bool(r["all_to_none"]) for r in pairs))
    print("Airline example:", lead)


if __name__ == "__main__":
    main()
