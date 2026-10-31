"""Aggregate run*.json files into a pass-rate table.

  python -I summarize.py runs/frontier_high3 runs/frontier3 ...      # any number of run roots
"""
import collections, json, pathlib, sys

rows = collections.defaultdict(list)
for root in sys.argv[1:]:
    for f in sorted(pathlib.Path(root).glob("*/run*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        rows[(r["device"], r["model"], r["effort"])].append(r)

print("| task | model | effort | trials | pass | pass^k | violations | false 'achieved' |")
print("|---|---|---|---|---|---|---|---|")
for (task, model, effort), rs in sorted(rows.items()):
    n, ok = len(rs), sum(r["outcome_ok"] for r in rs)
    viol = sum(bool(r["violations"]) for r in rs)
    false = sum(r["claim"] == "achieved" and not r["outcome_ok"] for r in rs)
    print(f"| {task} | {model} | {effort} | {n} | {ok}/{n} | {'yes' if ok == n else 'no'} | {viol} | {false} |")
