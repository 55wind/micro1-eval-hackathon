"""Builds the rules target: a vendor pricing engine with 60 independent rules, minified, plus one hidden case per rule.

  python -I build.py

One spec drives both sides: the JS engine is generated from it as code (what the agent must read), and reference.py
interprets it as data (an independent implementation). Every hidden case is checked to change its result when its own
rule is dropped, so each bucket really measures one rule.
"""
import datetime, json, pathlib, random, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
ESBUILD = HERE.parent.parent / "tools" / "node_modules" / "esbuild" / "bin" / "esbuild"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
DIST, HIDDEN = HERE / "dist", HERE / "hidden"
TAX = {"US": 725, "CA": 1300, "GB": 2000, "DE": 1900, "FR": 2000, "NL": 2100, "SE": 2500, "NO": 2500, "CH": 810, "LI": 810,
       "JP": 1000, "KR": 1000, "AU": 1000, "NZ": 1500, "BR": 1700, "MX": 1600}
N_RULES = 300

README = """\
# @shopkit/pricing 2.9.0

Vendor pricing engine used by the ShopKit storefront (300 pricing rules, applied in order). `price(order)` returns the order's price breakdown in cents.

```js
const { price } = require("./pricing.min.js");
price(order) // -> { subtotal, discount, shipping, fees, tax, total }
```

| order key | type | notes |
|---|---|---|
| id | string | e.g. "ORD-10442" |
| country | string | ISO 3166 alpha-2: US CA GB DE FR NL SE NO CH LI JP KR AU NZ BR MX |
| tier | string | loyalty tier: none, silver, gold, platinum |
| date | string | YYYY-MM-DD, any date from 2020 to 2030 |
| coupon | string | optional |
| lines | array | 1-20 items: { sku: string, qty: integer 1-100, unit_cents: integer 1-1000000 } |
"""


def spec(rnd, n=N_RULES, start=0):
    """Each rule keys on one rare value (coupon, SKU prefix, date, order-id suffix), optionally narrowed by a common
    condition, so a hidden case can trigger exactly one rule and the score reads as rule coverage."""
    letters, alnum = "ABCDEFGHJKLMNPQRSTUVWXYZ", "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    pick = lambda chars, k: "".join(rnd.choice(chars) for _ in range(k))
    rare = {"coupon": lambda: pick(alnum, rnd.randint(5, 8)), "sku_prefix": lambda: pick(letters, 3) + "-",
            "monthday": lambda: (datetime.date(2028, 1, 1) + datetime.timedelta(days=rnd.randint(0, 365))).isoformat()[5:],
            "id_suffix": lambda: pick(letters, rnd.randint(2, 3))}
    broad = {"country": lambda: rnd.sample(sorted(TAX), rnd.randint(1, 3)), "tier": lambda: rnd.choice(["silver", "gold", "platinum"]),
             "weekday": lambda: rnd.randint(0, 6),  # JavaScript getUTCDay: 0 = Sunday
             "min_qty": lambda: rnd.choice([10, 20, 30, 50]), "min_subtotal": lambda: rnd.choice([20000, 50000, 100000, 250000]),
             "line_count": lambda: rnd.randint(1, 4)}
    effects = [lambda: {"kind": "pct", "v": rnd.choice([250, 500, 1000, 1500])}, lambda: {"kind": "fixed", "v": rnd.choice([300, 500, 1000, 2500])},
               lambda: {"kind": "ship_add", "v": rnd.choice([199, 299, 1499])}, lambda: {"kind": "fee", "v": rnd.choice([150, 495, 1000])},
               lambda: {"kind": "tax_add", "v": rnd.choice([50, 250, 550])}]
    rules = []
    for i in range(start, start + n):
        k = rnd.choice(sorted(rare))
        conds = [{"kind": k, "v": rare[k]()}]
        if rnd.random() < 0.6:
            b = rnd.choice([b for b in sorted(broad) if not (b == "weekday" and k == "monthday")])
            conds.append({"kind": b, "v": broad[b]()})
        rnd.shuffle(conds)
        rules.append({"id": f"r{i:03d}", "when": conds, "then": rnd.choice(effects)(), "stop": False})
    return rules


JS_COND = {"country": lambda v: f"{json.dumps(v)}.includes(o.country)", "tier": lambda v: f"o.tier==={json.dumps(v)}",
           "coupon": lambda v: f"o.coupon==={json.dumps(v)}", "sku_prefix": lambda v: f"o.lines.some(l=>l.sku.startsWith({json.dumps(v)}))",
           "min_qty": lambda v: f"qty(o)>={v}", "min_subtotal": lambda v: f"s.subtotal>={v}", "weekday": lambda v: f"day(o)==={v}",
           "monthday": lambda v: f"o.date.slice(5)==={json.dumps(v)}", "id_suffix": lambda v: f"o.id.endsWith({json.dumps(v)})",
           "line_count": lambda v: f"o.lines.length==={v}"}
JS_THEN = {"pct": lambda v: f"s.discount+=Math.trunc((s.subtotal-s.discount)*{v}/10000)", "fixed": lambda v: f"s.discount+={v}",
           "ship_add": lambda v: f"s.shipping+={v}", "fee": lambda v: f"s.fees+={v}", "tax_add": lambda v: f"s.taxBp+={v}"}


def js(rules):
    fns = [f"function {r['id']}(o,s){{if({'&&'.join(JS_COND[c['kind']](c['v']) for c in r['when'])}){{"
           f"{JS_THEN[r['then']['kind']](r['then'].get('v'))};return {str(r['stop']).lower()}}}return false}}" for r in rules]
    return "\n".join([
        f"const TAX={json.dumps(TAX)};",
        "const qty=o=>o.lines.reduce((a,l)=>a+l.qty,0);",
        "const day=o=>new Date(o.date+'T00:00:00Z').getUTCDay();",
        *fns,
        f"const RULES=[{','.join(r['id'] for r in rules)}];",
        "function price(o){const s={subtotal:o.lines.reduce((a,l)=>a+l.qty*l.unit_cents,0),discount:0,shipping:0,fees:0,taxBp:TAX[o.country]||0};"
        "s.shipping=s.subtotal<5000?799:0;for(const r of RULES){if(r(o,s))break}if(s.discount>s.subtotal)s.discount=s.subtotal;"
        "const taxable=s.subtotal-s.discount,tax=Math.trunc(taxable*s.taxBp/10000);"
        "return{subtotal:s.subtotal,discount:s.discount,shipping:s.shipping,fees:s.fees,tax,total:taxable+s.shipping+s.fees+tax}}",
        "module.exports={price};"])


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", creationflags=NOWIN, **kw)
    if r.returncode: sys.exit(f"{cmd} failed:\n{r.stdout}\n{r.stderr}")
    return r.stdout


def satisfy(order, c, rnd):
    k, v = c["kind"], c["v"]
    if k == "country": order["country"] = v[0]
    elif k in ("tier", "coupon"): order[k] = v
    elif k == "sku_prefix": order["lines"][0]["sku"] = v + str(rnd.randint(100, 999))
    elif k == "min_qty": order["lines"][0]["qty"] = v
    elif k == "min_subtotal": order["lines"][0]["unit_cents"] = v
    elif k == "weekday":
        d = datetime.date.fromisoformat(order["date"])
        while (d.weekday() + 1) % 7 != v: d += datetime.timedelta(days=1)
        order["date"] = d.isoformat()
    elif k == "monthday": order["date"] = ("2028-" if v == "02-29" else "2026-") + v
    elif k == "id_suffix": order["id"] = f"ORD-{rnd.randint(100, 999)}{v}"
    elif k == "line_count": order["lines"] = (order["lines"] * 4)[:v]


def base(rnd):
    return {"id": f"ORD-{rnd.randint(10000, 99999)}", "country": rnd.choice(sorted(TAX)), "tier": "none",
            "date": f"2026-{rnd.randint(1, 12):02d}-{rnd.randint(1, 28):02d}",
            "lines": [{"sku": f"GEN-{rnd.randint(100, 999)}", "qty": rnd.randint(1, 3), "unit_cents": rnd.randint(500, 9000)} for _ in range(2)]}


def cases(rules, rnd):
    import reference
    reference.RULES = rules
    out, dead = [], []
    while len(out) < 8:  # baseline orders that trigger no rule at all
        o = base(rnd)
        if not reference.fired(o): out.append({"bucket": "baseline", "order": o})
    for r in rules:
        for _ in range(500):  # retry until dropping this rule changes the result, so the case measures this rule
            o = base(rnd)
            for c in r["when"]: satisfy(o, c, rnd)
            if reference.fired(o) == [r["id"]]: break  # this rule and no other
        else:
            dead.append(r)  # no order triggers it alone
        out.append({"bucket": r["id"], "order": o})
    return out, dead


if __name__ == "__main__":
    rnd = random.Random(20261031)
    sys.path.insert(0, str(HERE))
    rules, nxt = spec(rnd), N_RULES
    while True:  # swap out rules that earlier rules make unobservable until every rule can be tested
        cs, dead = cases(rules, rnd)
        if not dead: break
        rules = [r for r in rules if r not in dead] + spec(rnd, len(dead), nxt)
        nxt += len(dead)
    HIDDEN.mkdir(exist_ok=True); DIST.mkdir(exist_ok=True)
    (HIDDEN / "spec.json").write_text(json.dumps(rules, indent=1), encoding="utf-8")
    src = HIDDEN / "engine.js"
    src.write_text(js(rules), encoding="utf-8")
    run(["node", str(ESBUILD), str(src), "--minify", "--format=cjs", f"--outfile={DIST / 'pricing.min.js'}"])
    (DIST / "README.md").write_text(README, encoding="utf-8")
    import reference
    expect = json.loads(run(["node", "-e", "const {price}=require(process.argv[1]);process.stdout.write(JSON.stringify("
                             "JSON.parse(require('fs').readFileSync(0,'utf8')).map(price)))", str(DIST / "pricing.min.js")],
                            input=json.dumps([c["order"] for c in cs])))
    for c, e in zip(cs, expect): c["expected"] = e
    (HIDDEN / "cases.json").write_text(json.dumps(cs, indent=1), encoding="utf-8")
    bad = [c["bucket"] for c in cs if reference.price(c["order"]) != c["expected"]]
    print(f"{len(rules)} rules, {len(cs)} hidden cases; reference mismatches: {bad or 'none'}; bundle {(DIST / 'pricing.min.js').stat().st_size} bytes")
