"""Run against Tuner fixtures/support_dialogs.csv. No model or index needed."""
import csv
import re
import sys
from collections import defaultdict
from itertools import islice

groups = defaultdict(list)
with open(sys.argv[1], encoding="utf-8", newline="") as f:
    for row in islice(csv.DictReader(f), 80):
        answer = re.sub(r" *\[\[score=\d+\]\]", "", row["answer"])
        groups[answer].append(row["question"])
sizes = list(map(len, groups.values()))
n = sum(sizes)
assert n == 80 and len(set(q for group in groups.values() for q in group)) == n
print("questions", n, "answer groups", len(groups), "sizes", sizes)
# Counterfactual: a correct group is retrieved first, with a fixed order inside each group.
for k in (1, 3, 5):
    print("hit@", k, sum(min(k, size) for size in sizes) / n)
print("MRR", sum(sum(1/r for r in range(1, size+1)) for size in sizes)/n)
