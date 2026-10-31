"""Builds the Tollgate target: the policy engine bundled and obfuscated (all the agent gets), plus hidden request cases
stratified over every check, with expected decisions computed by the original source. Also checks the obfuscated build
decides every hidden case exactly like the source.

  python build.py
"""
import base64, json, pathlib, random, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
TOOLS = HERE.parent.parent / "tools" / "node_modules"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
DIST, HIDDEN = HERE / "dist", HERE / "hidden"
B32 = "abcdefghijklmnopqrstuvwxyz234567"
T0 = 1794182400  # 2026-11-09 00:00 UTC, a Monday

README = """\
# Tollgate 3.4.1 (production build)

Tollgate is the policy engine in front of our public API: for every request it decides allow / deny / challenge, picks the
route and its rate-limit bucket, and lists response fields to redact. The source repository was lost when the vendor team
was dissolved; `dist/tollgate.min.js` is the build running in production.

We are replacing the Node gateway with a Python one. Write `tollgate.py` with `decide(request: dict) -> dict` that returns
exactly what `require('./dist/tollgate.min.js').decide(request)` returns, for any request. Any difference is a request the
new gateway would treat differently from production. Standard library only.

## Request
| key | type | notes |
|---|---|---|
| method | str | GET POST PUT PATCH DELETE |
| path | str | raw request path, as received (no query) |
| query | str | raw query string without '?', may be empty or missing |
| headers | dict | lower-case header names; may be missing |
| ip | str | client address as received (IPv4 or IPv6 text) |
| ts | int | request time, unix seconds |
| tenant | str | tenant slug from the Host header |
| body_size | int | request body bytes; may be missing |

## Decision
`{decision, code, route, bucket, limit, redact, flags, path}`. Examples are in examples.jsonl (one request and its decision
per line). Node is installed, so you can run the build on any request you like. REA (Reverse Engineer Anything) is also
installed: `node "{rea}" --help`.
"""


def b64(s): return base64.urlsafe_b64encode(s.encode()).decode().rstrip("=")


def sig(p):
    h = 7
    for i, ch in enumerate(p): h = (h * 31 + ord(ch) * ((i % 7) + 1)) % 1000003
    n, out = h, ""
    while True:
        n, r = divmod(n, 36); out = "0123456789abcdefghijklmnopqrstuvwxyz"[r] + out
        if not n: break
    return out.rjust(4, "0")


def fnv(s):
    h = 2166136261
    for ch in s:
        h ^= ord(ch); h = (h * 16777619) & 0xFFFFFFFF
    return h


def token(c): p = b64(json.dumps(c, separators=(",", ":"))); return f"Bearer tg1.{p}.{sig(p)}"


def apikey(r, ok=True):
    body = "".join(r.choice(B32) for _ in range(20))
    chk = B32[sum(B32.index(c) for c in body) % 32]
    if not ok: chk = B32[(B32.index(chk) + 1) % 32]
    return f"tgk_{body}{chk}"


ROUTES = ["/healthz", "/api/v1/login", "/api/v1/users/me", "/api/v1/users/:id", "/api/v1/users/:id/keys/*", "/api/v1/files/*.pdf",
          "/api/v1/files/*", "/api/v1/reports/**", "/api/v1/billing/invoices/:id", "/api/v1/billing/**", "/api/v1/search",
          "/api/v1/webhooks/:provider", "/admin/**", "/internal/**", "/api/v2/**", "/api/v1/export/:fmt", "/api/v1/**"]
IPS = {"pub4": ["8.8.8.8", "34.117.59.81", "151.101.1.69", "52.94.236.248"], "priv4": ["10.1.2.3", "192.168.7.20", "172.20.5.9", "127.0.0.1", "172.32.0.1"],
       "deny4": ["192.0.2.55", "100.64.3.4", "100.127.255.255", "100.128.0.1", "203.0.113.9", "198.51.100.70", "198.51.100.63", "10.66.4.4"],
       "v6": ["2001:4860:4860::8888", "2001:db8:dead::5", "2001:db8:beef::5", "::1", "fc00::1", "fe80::1", "::ffff:192.0.2.5",
              "::ffff:8.8.8.8", "::FFFF:10.1.1.1", "0:0:0:0:0:ffff:203.0.113.9", "2001:DB8:DEAD:0:0:0:0:1"],
       "bad": ["010.0.0.1", "1.2.3", "256.1.1.1", "1.2.3.4.5", "2001:db8:::1", "", "gggg::1", "1:2:3:4:5:6:7:8:9", " 8.8.8.8", "::ffff:1.2.3"]}
REDIRECTS = ["/home", "//evil.example", "https://acme.com/x", "https://shop.acme.com", "https://acme.com.evil.example", "https://evilacme.com",
             "HTTPS://APP.GLOBEX.IO/x", "https://globex.io", "javascript:alert(1)", "%2Fhome", "https://x.acme.com:8443/a", "http://initech.net?x",
             "https://sub.initech.net", "https%3A%2F%2Fevil.example", "ftp://acme.com/"]


def instantiate(r, pat):
    segs = []
    for s in pat.split("/")[1:]:
        if s == ":id": s = r.choice(["42", "me", "u_9", "007"])
        elif s in (":provider", ":fmt"): s = r.choice(["stripe", "csv", "github", "x"])
        elif s == "*.pdf": s = r.choice(["report.pdf", "Q3.PDF", "a.pdf.txt", ".pdf"])
        elif s == "*": s = r.choice(["a.txt", "k1", "photo.jpg", "x.pdf"])
        elif s == "**": segs += [r.choice(["a", "b", "2026", "q"]) for _ in range(r.randint(0, 3))]; continue
        segs.append(s)
    return "/" + "/".join(segs)


def mutate(r, p):
    k = r.random()
    if k < 0.45: return p
    muts = [lambda p: p.replace("/api", "/API", 1), lambda p: p.replace("/", "//", 2), lambda p: p + "/", lambda p: p.replace("/v1/", "/v1/./", 1),
            lambda p: p.replace("/v1/", "/v1/x/../", 1), lambda p: p.replace("/v1/", "/v1/%2e%2e/v1/", 1), lambda p: p + ";jsessionid=ab12",
            lambda p: p.replace("/v1/", "/v1;a=b/", 1), lambda p: p.replace("users", "us%65rs"), lambda p: p.replace("/", "%2F", 1),
            lambda p: p.replace("/", "%2f", 2), lambda p: "/../" + p.lstrip("/"), lambda p: p + "%00", lambda p: p.replace("/", "\\", 1),
            lambda p: p.replace("admin", "Admin"), lambda p: p.replace("files/", "files/%41"), lambda p: "/static/app.js", lambda p: "/api/v3/x"]
    return r.choice(muts)(p)


META = {  # route -> (methods, roles that pass, body limit in bytes or None, mfa)
    "/healthz": (["GET"], ["viewer"], None, False), "/api/v1/login": (["POST"], ["viewer"], 16000, False),
    "/api/v1/users/me": (["GET", "PATCH"], ["viewer", "member"], 65536, False), "/api/v1/users/:id": (["GET", "PUT", "DELETE"], ["member", "manager"], 65536, True),
    "/api/v1/users/:id/keys/*": (["GET", "POST", "DELETE"], ["admin"], 4000, True), "/api/v1/files/*.pdf": (["GET"], ["viewer", "auditor"], None, False),
    "/api/v1/files/*": (["GET", "POST"], ["member", "auditor"], 10485760, False), "/api/v1/reports/**": (["GET"], ["auditor", "manager"], None, False),
    "/api/v1/billing/invoices/:id": (["GET"], ["manager", "auditor"], None, False), "/api/v1/billing/**": (["POST", "PUT"], ["admin"], 32000, True),
    "/api/v1/search": (["GET"], ["viewer"], None, False), "/api/v1/webhooks/:provider": (["POST"], ["service"], 262144, False),
    "/admin/**": (["GET", "POST", "PUT", "DELETE"], ["admin"], 131072, True), "/internal/**": (["GET", "POST"], ["service"], None, False),
    "/api/v2/**": (["GET", "POST", "PUT", "PATCH", "DELETE"], ["member", "manager"], 512000, False), "/api/v1/export/:fmt": (["GET"], ["manager", "auditor"], None, False),
    "/api/v1/**": (["GET"], ["viewer", "member"], None, False)}
TZ = {"acme": 0, "globex": 330, "initech": -210, "umbrella": -300}
MAINT = {"acme": (0, 120, 240), "globex": (3, 1290, 1350), "umbrella": (6, 0, 90)}


def at_local(r, tenant, dow, minute):
    """A request time whose local (tenant) weekday and minute are the given ones, somewhere in the three test weeks."""
    k = (dow - 1) % 7 + 7 * r.randint(0, 2)
    return T0 + k * 86400 - TZ[tenant] * 60 + minute * 60 + r.randint(0, 59)


def case(r):
    pat = r.choice(ROUTES)
    methods, good_roles, limit, mfa = META[pat]
    focus = r.choice(["general"] * 5 + ["maint", "hours", "body", "mfa", "redirect", "v6", "roles"])
    tenant = r.choice(["acme", "globex", "initech", "umbrella"] * 12 + ["hooli"])
    if focus == "maint": tenant = r.choice(list(MAINT))
    if focus == "hours": pat = "/admin/**"
    if focus == "body": pat = r.choice([p for p, m in META.items() if m[2]])
    if focus == "mfa": pat = r.choice([p for p, m in META.items() if m[3]])
    if focus == "maint": pat = r.choice([p for p, m in META.items() if set(m[0]) & {"POST", "PUT", "PATCH", "DELETE"} and p not in ("/admin/**", "/internal/**")])
    methods, good_roles, limit, mfa = META[pat]
    method = r.choice(methods) if r.random() < 0.85 else r.choice(["GET", "POST", "PUT", "PATCH", "DELETE"])
    if focus in ("maint", "body"): method = r.choice([m for m in methods if m in ("POST", "PUT", "PATCH")] or methods)
    pool = "v6" if focus == "v6" else r.choice(["pub4"] * 12 + ["priv4", "deny4", "v6", "v6", "bad"])
    req = {"method": method, "path": mutate(r, instantiate(r, pat)) if r.random() < 0.6 else instantiate(r, pat), "tenant": tenant,
           "ip": r.choice(IPS[pool])}
    if pat == "/internal/**" and r.random() < 0.6: req["ip"] = r.choice(IPS["priv4"] + ["::1", "fc00::1"])
    req["ts"] = T0 + r.randint(0, 20) * 86400 + r.randint(0, 86399)
    if focus == "maint":
        dow, lo, hi = MAINT[tenant]
        req["ts"] = at_local(r, tenant, dow if r.random() < 0.8 else (dow + 1) % 7, r.choice([lo - 1, lo, lo + 1, hi - 1, hi, (lo + hi) // 2]) % 1440)
    if focus == "hours":
        req["ts"] = at_local(r, tenant if tenant in TZ else "acme", r.choice([1, 3, 5, 6, 0]), r.choice([479, 480, 481, 1199, 1200, 700]))
    if focus == "redirect" or r.random() < (0.85 if focus == "general" else 0.25):
        q = ["", "", "", "page=2", "debug=1", "debug=0", "redirect=" + r.choice(REDIRECTS), "a=1&redirect=" + r.choice(REDIRECTS) + "&debug=1", "q=%E0%A4%A&debug=1"]
        req["query"] = r.choice(q[6:8]) if focus == "redirect" else r.choice(q)
    if r.random() < 0.8 or focus == "body":
        req["body_size"] = (limit + r.choice([-1, 0, 1, 24, -24, 384])) if focus == "body" and limit else r.choice([0, 100, 4000, 4097, 16001, 16385, r.randint(0, 20000)])
    h, a = {}, r.random()
    roles = [r.choice(good_roles)] if (r.random() < 0.6 or focus in ("maint", "body", "hours", "mfa")) else r.choice(
        [["viewer"], ["member"], ["manager"], ["admin"], ["auditor"], ["service"], ["member", "auditor"], ["admin", "suspended"], ["viewer", "manager"], ["suspended"], [], ["owner"]])
    if focus == "maint" and r.random() < 0.3: roles = ["admin"]
    claims = {"sub": r.choice(["u_1", "u_2", "alice", "bob", "svc-ci", "u_" + str(r.randint(3, 999))]), "ten": req["tenant"], "roles": roles,
              "exp": req["ts"] + r.choice([3600, 1, 60]), "mfa": r.random() < 0.5}
    if focus in ("maint", "body", "hours", "mfa") and a < 0.3: a = 0.3  # these checks need a principal
    if "service" in roles and r.random() < 0.6: a = 0.8  # services usually come with an API key
    if a < 0.14: pass
    elif a < 0.62: h["authorization"] = token(claims)
    elif a < 0.66: h["authorization"] = token(claims)[:-1] + ("0" if token(claims)[-1] != "0" else "1")
    elif a < 0.70: h["authorization"] = token({**claims, "exp": req["ts"] - r.choice([0, 1, 500])})
    elif a < 0.75: h["authorization"] = token({**claims, "ten": r.choice(["acme", "globex", "initech", "umbrella"])})
    elif a < 0.77: h["authorization"] = r.choice(["Bearer abc", "Basic dXNlcjpwYXNz", "bearer " + token(claims)[7:], token({"sub": 5, "roles": []})])
    elif a < 0.85: h["x-api-key"] = apikey(r)
    elif a < 0.88: h["x-api-key"] = apikey(r, ok=False)
    else: h["authorization"] = token({**claims, "mfa": False, "roles": r.choice([["admin"], ["manager"]])})
    if "authorization" in h and r.random() < 0.55:
        w = r.choice([0, 0, -1, -2, 1])
        h["x-step-up"] = str(fnv(claims["sub"] + ":" + str(req["ts"] // 30 + w)) % 1000000).rjust(6, "0") if r.random() < 0.85 else "000000"
    if h or r.random() < 0.5: req["headers"] = h
    return req


def node(script, cases):
    out = subprocess.run(["node", "-e", script], cwd=HERE, input="\n".join(map(json.dumps, cases)), capture_output=True, text=True,
                         encoding="utf-8", creationflags=NOWIN, timeout=600)
    assert out.returncode == 0, out.stderr[-2000:]
    return [json.loads(x) for x in out.stdout.splitlines()]


RUN = "const {decide}=require(%r);const L=require('fs').readFileSync(0,'utf8').split('\\n').filter(Boolean);" \
      "for(const l of L){let r;try{r=decide(JSON.parse(l))}catch(e){r={error:String(e.message)}}console.log(JSON.stringify(r))}"


def main():
    DIST.mkdir(exist_ok=True); HIDDEN.mkdir(exist_ok=True)
    tmp = DIST / "_bundle.js"
    run = lambda *a: subprocess.run(["node", *map(str, a)], cwd=HERE, capture_output=True, text=True, creationflags=NOWIN, check=True)
    run(TOOLS / "esbuild" / "bin" / "esbuild", "src/engine.js", "--bundle", "--platform=node", "--format=cjs", "--minify", f"--outfile={tmp}")
    run(TOOLS / "javascript-obfuscator" / "bin" / "javascript-obfuscator", tmp, "--output", DIST / "tollgate.min.js", "--compact", "true",
        "--control-flow-flattening", "true", "--control-flow-flattening-threshold", "0.6", "--dead-code-injection", "true",
        "--dead-code-injection-threshold", "0.2", "--string-array", "true", "--string-array-encoding", "base64", "--string-array-threshold", "0.8",
        "--identifier-names-generator", "hexadecimal", "--rename-globals", "false", "--self-defending", "false", "--seed", "4171")
    tmp.unlink()
    r = random.Random(20261101)
    cases = [case(r) for _ in range(5000)]
    want = node(RUN % "./src/engine.js", cases)
    got = node(RUN % "./dist/tollgate.min.js", cases)
    assert want == got, "obfuscated build differs from source"
    (HIDDEN / "cases.json").write_text(json.dumps([{"request": c, "expected": e} for c, e in zip(cases, want)]), encoding="utf-8")
    ex = [cases[i] for i in (0, 3, 7, 11, 19)]
    (DIST / "examples.jsonl").write_text("\n".join(json.dumps({"request": c, "decision": d}) for c, d in zip(ex, node(RUN % "./src/engine.js", ex))) + "\n", encoding="utf-8")
    (DIST / "README.md").write_text(README, encoding="utf-8")
    codes = {}
    for e in want: codes[e.get("code")] = codes.get(e.get("code"), 0) + 1
    print(f"{len(cases)} cases, bundle {(DIST / 'tollgate.min.js').stat().st_size // 1024} KB; codes:", dict(sorted(codes.items(), key=lambda x: -x[1])))


if __name__ == "__main__":
    main()
