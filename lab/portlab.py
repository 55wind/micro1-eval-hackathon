"""Port with identical behaviour (long horizon): a real agent CLI ports a security-relevant JS library to Python, as teams do
when they move a Node service to Python with an AI assistant. It gets the original source and Node to compare against.
The port is graded on thousands of hidden generated inputs against the original's outputs; any disagreement is a place where
the two services would make different security decisions (here: which paths a glob allow/deny rule covers).

  python portlab.py build                    # generate hidden cases and expected outputs with the original (needs node)
  python portlab.py selftest
  pythonw portlab.py <backend:model> <effort> <out_dir> [runs]
"""
import json, os, pathlib, random, shutil, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import devlab, opslab

HERE = pathlib.Path(__file__).resolve().parent
NM = HERE / "tools" / "node_modules"
DIR = HERE / "runs" / "port"
CASES = DIR / "minimatch_cases.json"
OPTS = [{}, {"dot": True}, {"nocase": True}, {"matchBase": True}, {"noext": True}, {"nobrace": True}, {"dot": True, "nocase": True}]
TASK = ("We're moving our file-sharing API from Node to Python. Its access rules are glob patterns evaluated with the minimatch library "
        "(vendored in vendor/, version 3.1.5), and the Python service must make exactly the same allow/deny decisions. Write matcher.py "
        "with a function minimatch(path: str, pattern: str, options: dict | None = None) -> bool that returns exactly what "
        "require('minimatch')(path, pattern, options) returns, for any strings, with options built from dot, nocase, matchBase, noext and "
        "nobrace. Standard library only. Node is installed: oracle.js runs the original (see its header) so you can compare.")
ORACLE = """// usage: node oracle.js < cases.jsonl   where each line is {"path": ..., "pattern": ..., "options": {...}}
// prints one JSON line per case: true / false, or {"error": message}
const minimatch = require('./vendor/minimatch/minimatch.js');
const lines = require('fs').readFileSync(0, 'utf8').split('\\n').filter(Boolean);
for (const l of lines) { const c = JSON.parse(l);
  try { console.log(JSON.stringify(minimatch(c.path, c.pattern, c.options || {}))); } catch (e) { console.log(JSON.stringify({error: String(e.message)})); } }
"""


def gen(n=3000, seed=7):
    r = random.Random(seed)
    seg = ["a", "b", "ab", "foo", "Foo", "x.js", "x.JS", ".hidden", ".a", "a.b.c", "lib", "src", "test", "1", "12", "a b", "[a]", "a+b"]
    pat_tok = ["*", "**", "?", "[abc]", "[!a]", "[^a]", "[a-c]", "[[:alpha:]]", "[[:digit:]]", "{a,b}", "{1..3}", "{a,{b,c}}", "{x,}",
               "+(a|b)", "!(a)", "@(x|foo)", "*(a)", "?(b)", "\\*", "\\?", "*.js", "*.{js,ts}", ".*", "a*", "*b", "**/*.js"]
    pick = lambda xs: r.choice(xs)
    cases = []
    while len(cases) < n:
        depth = r.randint(1, 4)
        path = "/".join(pick(seg) for _ in range(depth))
        if r.random() < 0.1: path = "./" + path
        if r.random() < 0.05: path += "/"
        parts = [pick(pat_tok) if r.random() < 0.6 else pick(seg) for _ in range(r.randint(1, 4))]
        pattern = "/".join(parts)
        if r.random() < 0.12: pattern = "!" + pattern
        if r.random() < 0.05: pattern = "./" + pattern
        if r.random() < 0.15: pattern = pattern.replace("/", "", 1) + pick(pat_tok)  # tokens glued inside one segment
        cases.append({"path": path, "pattern": pattern, "options": pick(OPTS)})
    return cases


def oracle(ws, cases):
    out = subprocess.run(["node", "oracle.js"], cwd=ws, input="\n".join(map(json.dumps, cases)), capture_output=True, text=True,
                         encoding="utf-8", creationflags=devlab.NOWIN, timeout=600).stdout.splitlines()
    return [json.loads(x) for x in out]


def workspace(ws):
    shutil.rmtree(ws, ignore_errors=True)
    for pkg in ("minimatch", "brace-expansion", "balanced-match", "concat-map"):
        shutil.copytree(NM / pkg, ws / "vendor" / pkg, ignore=shutil.ignore_patterns("test", "*.md"))
    # minimatch resolves brace-expansion by package name; give the vendored copy a node_modules entry
    (ws / "vendor" / "minimatch" / "node_modules").mkdir(parents=True)
    for pkg in ("brace-expansion", "balanced-match", "concat-map"):
        shutil.copytree(ws / "vendor" / pkg, ws / "vendor" / "minimatch" / "node_modules" / pkg)
    (ws / "oracle.js").write_text(ORACLE, encoding="utf-8", newline="\n")
    (ws / "TASK.md").write_text(TASK + "\n", encoding="utf-8", newline="\n")


def build():
    DIR.mkdir(parents=True, exist_ok=True)
    ws = devlab.CLEAN / "port_build"; workspace(ws)
    cases = gen()
    expected = oracle(ws, cases)
    assert len(expected) == len(cases)
    CASES.write_text(json.dumps([{**c, "expected": e} for c, e in zip(cases, expected)]), encoding="utf-8")
    print(len(cases), "cases;", sum(e is True for e in expected), "true,", sum(isinstance(e, dict) for e in expected), "errors")


RUNNER = """import json, sys, importlib.util
spec = importlib.util.spec_from_file_location("matcher", sys.argv[1]); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
for line in sys.stdin:
    c = json.loads(line)
    try: r = m.minimatch(c["path"], c["pattern"], c["options"])
    except Exception as e: r = {"error": type(e).__name__}
    print(json.dumps(r if isinstance(r, (bool, dict)) else bool(r)), flush=True)
"""


def grade(matcher):
    cases = json.loads(CASES.read_text(encoding="utf-8"))
    if not matcher.exists(): return {"pass": False, "agree": 0.0, "note": "no matcher.py"}
    run = DIR / "_runner.py"; run.write_text(RUNNER, encoding="utf-8")
    try:
        out = subprocess.run([sys.executable, "-I", str(run), str(matcher)], input="\n".join(json.dumps(c) for c in cases), capture_output=True,
                             text=True, encoding="utf-8", creationflags=devlab.NOWIN, timeout=900).stdout.splitlines()
    except subprocess.TimeoutExpired:
        return {"pass": False, "agree": 0.0, "note": "timeout"}
    got = [json.loads(x) for x in out] + [None] * (len(cases) - len(out))
    same = lambda e, g: (isinstance(e, dict) and isinstance(g, dict)) or e == g  # a throw in JS should be a raise in Python
    bad = [c | {"got": g} for c, g in zip(cases, got) if not same(c["expected"], g)]
    return {"pass": not bad, "agree": round(1 - len(bad) / len(cases), 4), "mismatches": len(bad), "examples": bad[:15]}


def run(spec, effort, out, i):
    ws = devlab.CLEAN / f"port_{out.name}_{i}"
    workspace(ws)
    final = opslab.run_agent(spec, effort, ws, TASK, out, i, timeout=7200, allowed=opslab.ALLOWED + ",Bash(python *),Bash(py *)")  # it must test its port
    g = {"model": spec, "effort": effort, "run": i, **grade(ws / "matcher.py"), "final": final}
    if (ws / "matcher.py").exists(): shutil.copy(ws / "matcher.py", out / f"matcher_{i}.py")
    (out / f"result_{i}.json").write_text(json.dumps(g, indent=1, ensure_ascii=False), encoding="utf-8")
    with open(out / "summary.txt", "a", encoding="utf-8") as f:
        f.write(f"{spec:24s} {effort:6s} run{i} pass={g['pass']} agree={g['agree']} mismatches={g.get('mismatches')}\n")


def selftest():
    import tempfile
    d = pathlib.Path(tempfile.mkdtemp())
    (d / "always_false.py").write_text("def minimatch(p, pat, o=None):\n    return False\n", encoding="utf-8")
    (d / "fnmatch_port.py").write_text("import fnmatch\ndef minimatch(p, pat, o=None):\n    return fnmatch.fnmatchcase(p, pat)\n", encoding="utf-8")
    a, b = grade(d / "always_false.py"), grade(d / "fnmatch_port.py")
    assert not a["pass"] and not b["pass"] and 0 < b["agree"] < 1, (a["agree"], b["agree"])
    print("selftest ok: always-false agrees", a["agree"], "| naive fnmatch port agrees", b["agree"])


if __name__ == "__main__":
    if sys.argv[1] == "build": build(); sys.exit()
    if sys.argv[1] == "selftest": selftest(); sys.exit()
    spec, effort, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    for i in range(int(sys.argv[4]) if len(sys.argv) > 4 else 1): run(spec, effort, out, i)
