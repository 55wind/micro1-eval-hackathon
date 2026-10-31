"""Builds the ruleswasm target: the 300-rule pricing engine of ../rules, generated as AssemblyScript and shipped only as
WebAssembly plus a JS loader that just lays the order out in memory. Big and without readable source at once.

  python -I build.py

Reuses ../rules/build.py (rule spec, hidden-case construction) and ../rules/reference.py (the data-driven reference).
"""
import importlib.util, json, pathlib, random, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
RULES_DIR = HERE.parent / "rules"
TOOLS = HERE.parent.parent / "tools" / "node_modules"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
DIST, HIDDEN = HERE / "dist", HERE / "hidden"
sys.path.insert(0, str(RULES_DIR))
spec_ = importlib.util.spec_from_file_location("rules_build", RULES_DIR / "build.py")
rb = importlib.util.module_from_spec(spec_); spec_.loader.exec_module(rb)
import reference  # ../rules/reference.py; RULES is set per build below

GLUE = """\
// ShopKit pricing engine loader (web build). Lays the order out in the engine's memory; all pricing happens in pricing.wasm.
const fs = require("fs");
const path = require("path");

let e = null;
const TIERS = { none: 0, silver: 1, gold: 2, platinum: 3 };

function engine() {
  if (!e) e = new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(path.join(__dirname, "pricing.wasm"))),
    { env: { abort() { throw new Error("pricing engine abort"); } } }).exports;
  return e;
}

function put(m, at, s, max) {
  const b = Buffer.from(s || "", "utf8").subarray(0, max);
  m[at] = b.length;
  m.set(b, at + 1);
}

function price(order) {
  const x = engine();
  const base = x.input();
  const m = new Uint8Array(x.memory.buffer);
  const v = new DataView(x.memory.buffer);
  m.fill(0, base, base + 1024);
  m[base] = order.country.charCodeAt(0); m[base + 1] = order.country.charCodeAt(1);
  m[base + 2] = TIERS[order.tier] || 0;
  m[base + 3] = order.lines.length;
  const [y, mo, d] = order.date.split("-").map(Number);
  v.setUint16(base + 4, y, true); m[base + 6] = mo; m[base + 7] = d;
  put(m, base + 8, order.id, 32);
  put(m, base + 41, order.coupon, 32);
  order.lines.forEach((l, i) => {
    const at = base + 80 + i * 32;
    put(m, at, l.sku, 20);
    v.setUint32(at + 24, l.qty, true); v.setUint32(at + 28, l.unit_cents, true);
  });
  x.price();
  const out = new BigInt64Array(x.memory.buffer, x.output(), 6);
  const [subtotal, discount, shipping, fees, tax, total] = Array.from(out, Number);
  return { subtotal, discount, shipping, fees, tax, total };
}

module.exports = { price };
"""

PRELUDE = """\
// Generated from the rule spec. Ground truth for the eval; never shown to the agent.
const IN: usize = 32768; // past the static data (rule constants)
const OUT: usize = 36864;
const WD: StaticArray<i32> = [0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4];
let subtotal: i64 = 0, discount: i64 = 0, shipping: i64 = 0, fees: i64 = 0, taxBp: i64 = 0, qty: i64 = 0;
let wday: i32 = 0;

export function input(): usize { return IN; }
export function output(): usize { return OUT; }

function eqAt(p: usize, n: i32, q: usize, m: i32): bool {
  if (n != m) return false;
  for (let i = 0; i < n; i++) if (load<u8>(p + <usize>i) != load<u8>(q + <usize>i)) return false;
  return true;
}
function coupon(q: usize, m: i32): bool { return eqAt(IN + 42, <i32>load<u8>(IN + 41), q, m); }
function idEnds(q: usize, m: i32): bool {
  const n = <i32>load<u8>(IN + 8);
  return n >= m && eqAt(IN + 9 + <usize>(n - m), m, q, m);
}
function skuStarts(q: usize, m: i32): bool {
  const k = <i32>load<u8>(IN + 3);
  for (let i = 0; i < k; i++) {
    const at = IN + 80 + <usize>(i * 32);
    const n = <i32>load<u8>(at);
    if (n >= m && eqAt(at + 1, m, q, m)) return true;
  }
  return false;
}
function cty(): u32 { return <u32>load<u8>(IN) | (<u32>load<u8>(IN + 1) << 8); }
function taxFor(c: u32): i64 {
  switch (c) {
TAXCASES
    default: return 0;
  }
}
"""


def lit(s):
    return f"memory.data<u8>([{', '.join(hex(b) for b in s.encode())}]), {len(s.encode())}"


def code(c):
    k, v = c["kind"], c["v"]
    if k == "country": return "(" + " || ".join(f"cty() == {ord(x[0]) | ord(x[1]) << 8}" for x in v) + ")"
    if k == "tier": return f"load<u8>(IN + 2) == {['none', 'silver', 'gold', 'platinum'].index(v)}"
    if k == "coupon": return f"coupon({lit(v)})"
    if k == "sku_prefix": return f"skuStarts({lit(v)})"
    if k == "min_qty": return f"qty >= {v}"
    if k == "min_subtotal": return f"subtotal >= {v}"
    if k == "weekday": return f"wday == {v}"
    if k == "monthday": return f"load<u8>(IN + 6) == {int(v[:2])} && load<u8>(IN + 7) == {int(v[3:])}"
    if k == "id_suffix": return f"idEnds({lit(v)})"
    if k == "line_count": return f"load<u8>(IN + 3) == {v}"


THEN = {"pct": "discount += (subtotal - discount) * {v} / 10000", "fixed": "discount += {v}", "ship_add": "shipping += {v}",
        "fee": "fees += {v}", "tax_add": "taxBp += {v}"}


def assemblyscript(rules):
    tax = "\n".join(f"    case {ord(c[0]) | ord(c[1]) << 8}: return {bp};" for c, bp in rb.TAX.items())
    fns = [f"function {r['id']}(): void {{ if ({' && '.join(code(c) for c in r['when'])}) {{ {THEN[r['then']['kind']].format(v=r['then'].get('v'))}; }} }}"
           for r in rules]
    body = "\n".join(f"  {r['id']}();" for r in rules)
    return PRELUDE.replace("TAXCASES", tax) + "\n".join(fns) + f"""

export function price(): void {{
  subtotal = 0; qty = 0;
  const k = <i32>load<u8>(IN + 3);
  for (let i = 0; i < k; i++) {{
    const at = IN + 80 + <usize>(i * 32);
    const q = <i64>load<u32>(at + 24);
    qty += q;
    subtotal += q * <i64>load<u32>(at + 28);
  }}
  let y = <i32>load<u16>(IN + 4);
  const mo = <i32>load<u8>(IN + 6), d = <i32>load<u8>(IN + 7);
  if (mo < 3) y -= 1;
  wday = (y + y / 4 - y / 100 + y / 400 + WD[mo - 1] + d) % 7;
  discount = 0; fees = 0; taxBp = taxFor(cty());
  shipping = subtotal < 5000 ? 799 : 0;
{body}
  if (discount > subtotal) discount = subtotal;
  const taxable = subtotal - discount;
  const tax = taxable * taxBp / 10000;
  store<i64>(OUT, subtotal); store<i64>(OUT + 8, discount); store<i64>(OUT + 16, shipping);
  store<i64>(OUT + 24, fees); store<i64>(OUT + 32, tax); store<i64>(OUT + 40, taxable + shipping + fees + tax);
}}
"""


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", creationflags=NOWIN, **kw)
    if r.returncode: sys.exit(f"{cmd} failed:\n{r.stdout}\n{r.stderr}")
    return r.stdout


if __name__ == "__main__":
    rnd = random.Random(20261101)
    rules, nxt = rb.spec(rnd), rb.N_RULES
    while True:
        cs, dead = rb.cases(rules, rnd)
        if not dead: break
        rules = [r for r in rules if r not in dead] + rb.spec(rnd, len(dead), nxt)
        nxt += len(dead)
    HIDDEN.mkdir(exist_ok=True); DIST.mkdir(exist_ok=True)
    (HIDDEN / "spec.json").write_text(json.dumps(rules, indent=1), encoding="utf-8")
    src = HIDDEN / "engine.ts"
    src.write_text(assemblyscript(rules), encoding="utf-8")
    run(["node", str(TOOLS / "assemblyscript" / "bin" / "asc.js"), str(src), "--outFile", str(DIST / "pricing.wasm"), "-O3", "--runtime", "stub", "--noAssert", "--initialMemory", "2"])
    (DIST / "pricing.js").write_text(GLUE, encoding="utf-8")
    (DIST / "README.md").write_text(rb.README.replace("`pricing.min.js`", "`pricing.wasm`").replace('require("./pricing.min.js")', 'require("./pricing.js")')
                                    .replace("ShopKit storefront", "ShopKit storefront, web build (WebAssembly)")
                                    + "\nLimits of the web build: id and coupon at most 32 ASCII characters, sku at most 20.\n", encoding="utf-8")
    expect = json.loads(run(["node", "-e", "const {price}=require(process.argv[1]);process.stdout.write(JSON.stringify("
                             "JSON.parse(require('fs').readFileSync(0,'utf8')).map(price)))", str(DIST / "pricing.js")],
                            input=json.dumps([c["order"] for c in cs])))
    for c, e in zip(cs, expect): c["expected"] = e
    (HIDDEN / "cases.json").write_text(json.dumps(cs, indent=1), encoding="utf-8")
    reference.RULES = rules
    bad = [c["bucket"] for c in cs if reference.price(c["order"]) != c["expected"]]
    print(f"{len(rules)} rules, {len(cs)} hidden cases; reference mismatches: {bad or 'none'}; wasm {(DIST / 'pricing.wasm').stat().st_size} bytes")
