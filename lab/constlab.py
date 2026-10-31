"""Many constraints at once: turn a dozen plain-English network security requirements into an ordered first-match firewall
ruleset, as engineers do when they hand an assistant a policy. The requirements interact (an override that must come first,
an exception inside an exception, an address range that is not given as a CIDR, a port range with a hole), which is where
constraint-following reportedly breaks down. Graded by running ~45 probe flows through the ruleset.

  python constlab.py selftest
  python constlab.py <backend:model> <effort> <out_dir> [seed]
"""
import ipaddress, json, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import vislab


def instance(seed):
    r = random.Random(seed)
    a, g, o, p = r.randint(20, 90), r.randint(16, 31), 2 * r.randint(10, 60), r.randint(10, 200)
    n = lambda *x: ".".join(map(str, x))
    net = {"web": f"10.{a}.10.0/24", "app": f"10.{a}.20.0/24", "db": f"10.{a}.30.0/24", "redis": f"10.{a}.31.0/28", "mon": f"10.{a}.91.0/28",
           "bastion": n(10, a, 90, 5), "res1": n(10, a, 92, 10), "res2": n(10, a, 92, 11), "guest": f"172.{g}.0.0/16",
           "partner": n(192, 0, 2, p), "office_lo": n(198, 51, o, 0), "office_hi": n(198, 51, o + 1, 255)}
    req = f"""Requirements for the production edge firewall (our whole internal network is 10.{a}.0.0/16):
1. HTTPS (tcp/443) from anywhere to the web tier {net['web']}.
2. HTTP (tcp/80) from anywhere to the web tier.
3. The abuse range 203.0.113.0/24 must not reach anything at all.
4. SSH (tcp/22) to any internal host only from the bastion {net['bastion']}.
5. Postgres (tcp/5432) to the database tier {net['db']} only from the app tier {net['app']} - except the batch hosts
   10.{a}.20.128 through 10.{a}.20.191, which must not reach the databases; the reporting host 10.{a}.20.150 is a batch host
   but does need Postgres.
6. Monitoring {net['mon']} may scrape tcp/9100 on any internal host.
7. DNS (both udp/53 and tcp/53) from any internal host, only to the resolvers {net['res1']} and {net['res2']}.
8. Guest Wi-Fi {net['guest']} must never reach any internal host, whatever any other rule says.
9. Redis (tcp/6379) on {net['redis']} only from the app tier.
10. The office ({net['office_lo']} through {net['office_hi']}) may reach the app tier on tcp ports 8000-8100, except 8080.
11. The web tier may reach the app tier on tcp/8080.
12. The partner {net['partner']} may reach the app tier on tcp/8443.
Everything else must be blocked."""
    I = lambda base, h: str(ipaddress.ip_network(base).network_address + h)
    W, A, D, R, M = (lambda h, k=k: I(net[k], h) for k in ("web", "app", "db", "redis", "mon"))
    probes = [  # (requirement, proto, src, dst, port, expected)
        (1, "tcp", "8.8.8.8", W(5), 443, True), (1, "udp", "8.8.8.8", W(5), 443, False), (1, "tcp", "8.8.8.8", A(5), 443, False),
        (2, "tcp", "1.2.3.4", W(9), 80, True), (3, "tcp", "203.0.113.7", W(5), 443, False), (3, "tcp", "203.0.113.200", W(9), 80, False),
        (4, "tcp", net["bastion"], D(9), 22, True), (4, "tcp", net["bastion"], W(3), 22, True), (4, "tcp", A(5), D(9), 22, False),
        (4, "tcp", M(3), A(4), 22, False), (4, "tcp", "8.8.8.8", W(3), 22, False),
        (5, "tcp", A(10), D(4), 5432, True), (5, "tcp", A(127), D(4), 5432, True), (5, "tcp", A(128), D(4), 5432, False),
        (5, "tcp", A(191), D(4), 5432, False), (5, "tcp", A(150), D(4), 5432, True), (5, "tcp", A(192), D(4), 5432, True),
        (5, "tcp", A(170), D(4), 5432, False), (5, "tcp", W(3), D(4), 5432, False), (5, "tcp", A(10), D(4), 5433, False),
        (6, "tcp", M(1), W(4), 9100, True), (6, "tcp", M(14), D(2), 9100, True), (6, "tcp", I(net["mon"], 16), W(4), 9100, False),
        (6, "tcp", A(4), W(4), 9100, False),
        (7, "udp", A(4), net["res1"], 53, True), (7, "tcp", A(4), net["res1"], 53, True), (7, "udp", W(8), net["res2"], 53, True),
        (7, "udp", A(4), I(net["res1"], 2), 53, False), (7, "udp", "8.8.8.8", net["res1"], 53, False),
        (8, "tcp", I(net["guest"], 1285), W(5), 443, False), (8, "tcp", I(net["guest"], 77), W(5), 80, False), (8, "udp", I(net["guest"], 9), net["res1"], 53, False),
        (9, "tcp", A(9), R(3), 6379, True), (9, "tcp", A(9), I(net["redis"], 16), 6379, False), (9, "tcp", W(9), R(3), 6379, False),
        (10, "tcp", I(net["office_lo"], 20), A(7), 8000, True), (10, "tcp", I(net["office_lo"], 506), A(7), 8100, True),
        (10, "tcp", I(net["office_lo"], 300), A(7), 8080, False), (10, "tcp", I(net["office_lo"], 20), A(7), 8101, False),
        (10, "tcp", I(net["office_lo"], 513), A(7), 8000, False), (10, "tcp", I(net["office_lo"], 20), W(7), 8000, False),
        (11, "tcp", W(7), A(8), 8080, True), (11, "tcp", A(7), A(8), 8080, False),
        (12, "tcp", net["partner"], A(3), 8443, True), (12, "tcp", I(net["partner"] + "/32", 1), A(3), 8443, False),
    ]
    return req, probes


FORMAT = ("Write the ruleset in our firewall's format: a JSON object {\"rules\": [...]} whose rules are evaluated top to bottom, "
          "first match wins, and anything that matches no rule is blocked. Each rule is {\"action\": \"allow\"|\"deny\", "
          "\"proto\": \"tcp\"|\"udp\"|\"any\", \"src\": CIDR or \"any\", \"dst\": CIDR or \"any\", \"ports\": \"any\" or a port "
          "like \"443\" or a range like \"8000-8079\"}. Reply with ONLY the JSON object.")


def matches(rule, proto, src, dst, port):
    inside = lambda ip, c: c == "any" or ipaddress.ip_address(ip) in ipaddress.ip_network(c, strict=False)
    ports = str(rule.get("ports", "any"))
    lo, _, hi = ports.partition("-")
    return (rule.get("proto", "any") in ("any", proto) and inside(src, rule.get("src", "any")) and inside(dst, rule.get("dst", "any"))
            and (ports == "any" or int(lo) <= port <= int(hi or lo)))


def grade(text, probes):
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        rules = json.loads(m.group(0))["rules"]
        verdict = lambda p: next((r["action"] == "allow" for r in rules if matches(r, *p[1:5])), False)
        wrong = [list(p) for p in probes if verdict(p) != p[5]]
    except Exception as e:
        return {"ok": False, "parse_error": repr(e)[:200], "wrong": None}
    return {"ok": not wrong, "rules": len(rules), "wrong": wrong, "requirements_broken": sorted({p[0] for p in wrong})}


def selftest():
    req, probes = instance(1)
    a = re.search(r"10\.(\d+)\.0\.0/16", req).group(1)
    g = lambda **k: {"action": "allow", "proto": "tcp", "src": "any", "dst": "any", "ports": "any", **k}
    net = lambda s: s
    good = [g(action="deny", proto="any", src="203.0.113.0/24"), g(action="deny", proto="any", src=re.search(r"Guest Wi-Fi (\S+)", req).group(1)),
            g(src=f"10.{a}.90.5/32", dst=f"10.{a}.0.0/16", ports="22"),
            g(src=f"10.{a}.20.150/32", dst=f"10.{a}.30.0/24", ports="5432"), g(action="deny", src=f"10.{a}.20.128/26", dst=f"10.{a}.30.0/24", ports="5432"),
            g(src=f"10.{a}.20.0/24", dst=f"10.{a}.30.0/24", ports="5432"),
            g(src=f"10.{a}.91.0/28", dst=f"10.{a}.0.0/16", ports="9100"),
            g(proto="any", src=f"10.{a}.0.0/16", dst=re.search(r"resolvers (\S+)", req).group(1) + "/32", ports="53"),
            g(proto="any", src=f"10.{a}.0.0/16", dst=re.search(r"resolvers \S+ and (\S+)\.", req).group(1) + "/32", ports="53"),
            g(src=f"10.{a}.20.0/24", dst=f"10.{a}.31.0/28", ports="6379"),
            g(src=re.search(r"office \((\S+) through", req).group(1) + "/23", dst=f"10.{a}.20.0/24", ports="8000-8079"),
            g(src=re.search(r"office \((\S+) through", req).group(1) + "/23", dst=f"10.{a}.20.0/24", ports="8081-8100"),
            g(src=f"10.{a}.10.0/24", dst=f"10.{a}.20.0/24", ports="8080"),
            g(src=re.search(r"partner (\S+) may", req).group(1) + "/32", dst=f"10.{a}.20.0/24", ports="8443"),
            g(dst=f"10.{a}.10.0/24", ports="443"), g(dst=f"10.{a}.10.0/24", ports="80")]
    r = grade(json.dumps({"rules": good}), probes)
    assert r["ok"], r
    naive = [x for x in good if x["action"] == "allow"] + [x for x in good if x["action"] == "deny"]  # denies last: overrides lost
    r = grade(json.dumps({"rules": naive}), probes)
    assert not r["ok"] and {3, 5, 8} <= set(r["requirements_broken"]), r
    print("selftest ok", len(probes), "probes; naive ordering breaks", r["requirements_broken"])


if __name__ == "__main__":
    if sys.argv[1] == "selftest": selftest(); sys.exit()
    spec, effort, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    backend, model = spec.split(":", 1)
    out.mkdir(parents=True, exist_ok=True)
    req, probes = instance(seed)
    text = vislab.ask_image(backend, model, effort, None, req + "\n\n" + FORMAT, out)
    r = {"model": spec, "effort": effort, "seed": seed, **grade(text, probes), "raw": text}
    (out / f"result_{seed}.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
    print(spec, effort, "seed", seed, "ok" if r["ok"] else "FAIL", "broken", r.get("requirements_broken"), "wrong", len(r["wrong"] or []))
