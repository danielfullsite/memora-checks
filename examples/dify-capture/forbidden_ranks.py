# SPDX-License-Identifier: Apache-2.0
"""An offline Dify example. Report forbidden passage ranks for one saved pair."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "integrations" / "dify"))
from memora_dify.policy import evaluate


def _expand(before, after):
    # Inputs have already passed the adapter's schema and paired-label checks.
    # Derive exact matches for a *fixed* rule once for both sides. Never infer
    # relevance, a revision, or a forbidden rule from the retrieved passages.
    baseline = {row["id"]: row for row in before}
    for row in after:
        other = baseline[row["id"]]
        rules = [s for s in row["forbidden"] if s.endswith("#*")]
        if not rules:
            continue
        prefixes = set()
        for rule in rules:
            revision = rule[:-2]
            if not revision.strip() or "#" in revision or "*" in revision:
                raise ValueError("Use an explicit revision followed by #*.")
            prefixes.add(revision)

        def matches(source):
            revision, sep, passage = source.partition("#")
            return bool(sep and passage.strip() and revision in prefixes)

        if any(matches(source) for source in row["relevant"]):
            raise ValueError("A required passage matches a forbidden revision.")
        labels = set(row["forbidden"])
        for capture in (other, row):
            labels.update(s for s in capture["retrieved"] if s and matches(s))
        # Evaluate the very same set on both sides. The adapter still enforces
        # its limits, including the maximum of 100 forbidden IDs per question.
        row["forbidden"] = other["forbidden"] = sorted(labels)


def report(before_json, after_json, k, *, require_known_sources=False, revision_rules=False):
    if type(revision_rules) is not bool:
        raise ValueError("revision_rules must be a boolean.")
    decision = evaluate(before_json, after_json, k, require_known_sources=require_known_sources)
    if "k" not in decision:
        return {"decision": decision, "forbidden_ranks": []}
    after = json.loads(after_json)
    if revision_rules:
        before = json.loads(before_json)
        _expand(before, after)
        decision = evaluate(json.dumps(before, ensure_ascii=False), json.dumps(after, ensure_ascii=False),
                            k, require_known_sources=require_known_sources)
    ranks = []
    if decision["findings"]:
        hits = {f["id"]: set(f["forbidden_retrieved"]) for f in decision["findings"]}
        for row in after:
            forbidden = hits.get(row["id"])
            if forbidden:
                for rank, source in enumerate(row["retrieved"][:decision["k"]], 1):
                    if source in forbidden:
                        ranks.append({"id": row["id"], "source": source, "rank": rank})
    return {"decision": decision, "forbidden_ranks": ranks}


if __name__ == "__main__":
    labels = {
        "id": "shipping",
        "relevant": ["policy@2#main"],
        "forbidden": ["policy@1#*"],
        "abstain": False,
    }
    before = [{**labels, "retrieved": ["policy@2#main", "faq", "hours"]}]
    after = [{**labels, "retrieved": ["policy@2#main", "policy@1#returns", "faq"]}]
    result = report(json.dumps(before), json.dumps(after), 3, revision_rules=True)
    print(json.dumps(result, indent=2))
    sys.exit({"PASS": 0, "BLOCK": 1, "INVALID": 2}[result["decision"]["verdict"]])
