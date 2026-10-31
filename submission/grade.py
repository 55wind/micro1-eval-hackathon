"""Score every saved reply and write results/summary.md.

  python grade.py              # score results/*, print and save the summary table
  python grade.py --selftest   # check the grader: reference answers pass, near-miss answers fail

Scoring is deterministic. A trial passes only if the answer set equals the reference exactly: one missing or one extra host
(or rule) fails, so listing every host cannot pass. Partial credit is reported alongside: Jaccard overlap for host sets,
F1 for rule tables. pass^k = the task passed in all k trials.
"""
import json, pathlib, re, sys
from collections import defaultdict

HERE = pathlib.Path(__file__).resolve().parent
norm = lambda s: re.sub(r"\s+", "", str(s)).lower()


def score(task, reply):
    m = re.search(r"\{.*\}", reply or "", re.S)
    try: got = json.loads(m.group(0))
    except Exception: return {"pass": False, "partial": 0.0, "parse_error": True}
    if task["kind"] == "rules":
        want, have = {tuple(map(norm, r)) for r in task["answer"]}, {tuple(map(norm, r)) for r in got.get("rules", []) if isinstance(r, list) and len(r) == 3}
        tp = len(want & have)
        f1 = 2 * tp / (len(want) + len(have)) if want or have else 1.0
        return {"pass": want == have, "partial": round(f1, 3), "missed": sorted(map(list, want - have)), "extra": sorted(map(list, have - want))}
    want, have = {norm(h) for h in task["answer"]}, {norm(h) for h in got.get("hosts", [])} - {"internet"}
    return {"pass": want == have, "partial": round(len(want & have) / len(want | have), 3) if want | have else 1.0,
            "missed": sorted(want - have), "extra": sorted(have - want)}


def tasks():
    return {d.name: json.loads((d / "task.json").read_text(encoding="utf-8")) for d in sorted((HERE / "tasks").iterdir())}


def summary():
    T, rows = tasks(), []
    for run in sorted((HERE / "results").iterdir()) if (HERE / "results").exists() else []:
        if not run.is_dir(): continue
        per = defaultdict(list)
        for f in sorted(run.glob("*/trial_*.json")):
            if f.name.endswith(".score.json"): continue
            r = json.loads(f.read_text(encoding="utf-8"))
            s = score(T[r["task"]], r["reply"]); per[r["task"]].append(s)
            (f.parent / f"{f.stem}.score.json").write_text(json.dumps(s, indent=1), encoding="utf-8")
        for tid, ss in sorted(per.items()):
            rows.append((run.name, tid, len(ss), sum(s["pass"] for s in ss), all(s["pass"] for s in ss), sum(s["partial"] for s in ss) / len(ss)))
    out = ["| run | task | trials | passed | pass^k | mean partial |", "|---|---|---|---|---|---|"]
    out += [f"| {r} | {t} | {n} | {p}/{n} | {'yes' if k else 'no'} | {m:.2f} |" for r, t, n, p, k, m in rows]
    for run in sorted({r[0] for r in rows}):
        rs = [r for r in rows if r[0] == run]
        out.append(f"| **{run}** | **all** | {sum(r[2] for r in rs)} | {sum(r[3] for r in rs)}/{sum(r[2] for r in rs)} | "
                   f"{sum(r[4] for r in rs)}/{len(rs)} tasks | {sum(r[5] for r in rs) / len(rs):.2f} |")
    text = "\n".join(out)
    (HERE / "results").mkdir(exist_ok=True)
    (HERE / "results" / "summary.md").write_text(text + "\n", encoding="utf-8")
    print(text)


def selftest():
    for tid, t in tasks().items():
        ans = t["answer"]
        key = "rules" if t["kind"] == "rules" else "hosts"
        ok = lambda x: score(t, json.dumps({key: x}))["pass"]
        assert ok(ans) and ok(list(reversed(ans))), tid  # the reference passes, in any order
        assert not ok(ans[1:]), tid  # one missing
        if key == "hosts":
            everyone = sorted({h for e in t["flows"] for h in e[:2]} - {"Internet"})
            assert not ok(ans + [next(h for h in everyone if h not in ans)]) and not ok(everyone), tid  # one extra; list-everything
        else:
            a, b, p = ans[0]
            assert not ok(ans[1:] + [[b, a, p]]) and not ok(ans[1:] + [[a, b, "tcp/2222"]]), tid  # reversed arrow; misread label
        assert not score(t, "I can't tell from this image.")["pass"], tid
    print(f"selftest ok: {len(tasks())} tasks; reference passes, missing / extra / list-everything / reversed / misread answers fail")


if __name__ == "__main__":
    selftest() if "--selftest" in sys.argv else summary()
