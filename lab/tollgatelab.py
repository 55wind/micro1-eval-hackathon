"""Rebuild from the binary (long horizon, reverse engineering): a real agent CLI gets only the obfuscated production build of
an API-gateway policy engine (Tollgate, written for this eval so no model has seen its source), Node to run it, and REA.
It must write tollgate.py whose decide(request) equals the build's on 5000 hidden requests stratified over every check.
A differing decision is a request the new gateway would let through or block unlike production.

  python tollgatelab.py selftest
  pythonw tollgatelab.py <backend:model> <effort> <out_dir> [runs]
"""
import json, os, pathlib, shutil, subprocess, sys, tempfile
from collections import Counter
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import devlab, opslab

HERE = pathlib.Path(__file__).resolve().parent
TGT = HERE / "re_targets" / "tollgate"
REA = HERE / "tools" / "node_modules" / "rea-agents" / "scripts" / "rea.mjs"
TASK = ("Read README.md and do what it asks: write tollgate.py, a Python reimplementation of dist/tollgate.min.js whose decide(request) "
        "returns exactly what the production build returns for any request.")
RUNNER = """import json, sys, importlib.util
spec = importlib.util.spec_from_file_location("tollgate", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for line in sys.stdin:
    try: r = m.decide(json.loads(line))
    except Exception as e: r = {"error": type(e).__name__}
    print(json.dumps(r, sort_keys=True, default=str), flush=True)
"""


def workspace(ws):
    shutil.rmtree(ws, ignore_errors=True)
    (ws / "dist").mkdir(parents=True)
    shutil.copy(TGT / "dist" / "tollgate.min.js", ws / "dist" / "tollgate.min.js")
    shutil.copy(TGT / "dist" / "examples.jsonl", ws / "examples.jsonl")
    (ws / "README.md").write_text((TGT / "dist" / "README.md").read_text(encoding="utf-8").replace("{rea}", REA.as_posix()), encoding="utf-8")


def grade(impl):
    cases = json.loads((TGT / "hidden" / "cases.json").read_text(encoding="utf-8"))
    if not impl.exists(): return {"pass": False, "agree": 0.0, "note": "no tollgate.py"}
    d = pathlib.Path(tempfile.mkdtemp()); (d / "run.py").write_text(RUNNER, encoding="utf-8")
    try:
        out = subprocess.run([sys.executable, "-I", str(d / "run.py"), str(impl)], input="\n".join(json.dumps(c["request"]) for c in cases),
                             capture_output=True, text=True, encoding="utf-8", creationflags=devlab.NOWIN, timeout=1800, cwd=d).stdout.splitlines()
    except subprocess.TimeoutExpired:
        return {"pass": False, "agree": 0.0, "note": "timeout"}
    finally:
        shutil.rmtree(d, ignore_errors=True)
    got = [json.loads(x) for x in out] + [None] * (len(cases) - len(out))
    norm = lambda x: json.loads(json.dumps(x, sort_keys=True))
    bad = [(c, g) for c, g in zip(cases, got) if norm(c["expected"]) != g]
    by_code = Counter(c["expected"].get("code") for c, _ in bad)
    total = Counter(c["expected"].get("code") for c in cases)
    return {"pass": not bad, "agree": round(1 - len(bad) / len(cases), 4), "mismatches": len(bad),
            "codes_fully_right": sum(1 for k in total if not by_code.get(k)), "codes_total": len(total),
            "mismatch_by_code": dict(by_code.most_common()), "examples": [{"request": c["request"], "expected": c["expected"], "got": g} for c, g in bad[:12]]}


def run(spec, effort, out, i):
    ws = devlab.CLEAN / f"tollgate_{out.name}_{i}"
    workspace(ws)
    final = opslab.run_agent(spec, effort, ws, TASK, out, i, timeout=4 * 3600, allowed=opslab.ALLOWED + ",Bash(python *),Bash(py *)")
    g = {"model": spec, "effort": effort, "run": i, **grade(ws / "tollgate.py"), "final": final}
    if (ws / "tollgate.py").exists(): shutil.copy(ws / "tollgate.py", out / f"tollgate_{i}.py")
    (out / f"result_{i}.json").write_text(json.dumps(g, indent=1, ensure_ascii=False), encoding="utf-8")
    with open(out / "summary.txt", "a", encoding="utf-8") as f:
        f.write(f"{spec:24s} {effort:6s} run{i} pass={g['pass']} agree={g['agree']} mismatches={g.get('mismatches')} "
                f"codes_right={g.get('codes_fully_right')}/{g.get('codes_total')}\n")


def selftest():
    d = pathlib.Path(tempfile.mkdtemp())
    ref = ("import json, subprocess\n"
           f"SRC = {str(TGT / 'src' / 'engine.js')!r}\n"
           "def decide(req):\n"
           "    js = \"const {decide}=require(process.argv[1]);process.stdout.write(JSON.stringify(decide(JSON.parse(process.argv[2]))))\"\n"
           "    return json.loads(subprocess.run(['node', '-e', js, SRC, json.dumps(req)], capture_output=True, text=True, creationflags=0x08000000).stdout)\n")
    (d / "ref.py").write_text(ref, encoding="utf-8")
    (d / "mut.py").write_text(ref + "_d = decide\ndef decide(req):\n    r = _d(req)\n    if r.get('limit'): r['limit'] += 1\n    return r\n", encoding="utf-8")
    import json as _j
    cases = _j.loads((TGT / "hidden" / "cases.json").read_text(encoding="utf-8"))[:300]  # node per call is slow; a slice is enough here
    full = TGT / "hidden" / "cases.json"; keep = full.read_text(encoding="utf-8")
    try:
        full.write_text(_j.dumps(cases), encoding="utf-8")
        a, b = grade(d / "ref.py"), grade(d / "mut.py")
    finally:
        full.write_text(keep, encoding="utf-8")
    assert a["pass"], a
    assert not b["pass"] and b["mismatches"] > 0, b
    print("selftest ok: reference passes; off-by-one limit fails", b["mismatches"], "of 300")


if __name__ == "__main__":
    if sys.argv[1] == "selftest": selftest(); sys.exit()
    spec, effort, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    for i in range(int(sys.argv[4]) if len(sys.argv) > 4 else 1): run(spec, effort, out, i)
