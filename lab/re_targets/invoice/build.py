"""Builds the invoice target and its hidden test set.

  python -I build.py      # dist/ (what the agent sees) + hidden/cases.json with the SDK's own outputs

dist/ holds the SDK as an integrator receives it: one bundled, obfuscated file plus its public README. hidden/ holds the
grading invoices, grouped by the code path they exercise, and the expected payloads produced by running the real SDK.
"""
import json, pathlib, random, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
TOOLS = HERE.parent.parent / "tools" / "node_modules" / ".bin"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
DIST, HIDDEN = HERE / "dist", HERE / "hidden"

OBFUSCATE = ["--compact", "true", "--control-flow-flattening", "true", "--control-flow-flattening-threshold", "0.75",
             "--dead-code-injection", "true", "--dead-code-injection-threshold", "0.3", "--string-array", "true",
             "--string-array-encoding", "base64", "--string-array-threshold", "0.8", "--identifier-names-generator", "hexadecimal",
             "--numbers-to-expressions", "true", "--split-strings", "true", "--split-strings-chunk-length", "6",
             "--seed", "20261030", "--target", "node"]

README = """\
# @northwind/billing 3.2.1

Official Northwind Billing SDK for Node.js. The Billing API accepts invoices as `.nwx` payloads (base64).

```js
const billing = require("./nwsdk.min.js");
const payload = billing.toPayload(invoice);          // base64 .nwx payload
const client = billing.createClient({ apiKey });     // await client.submitInvoice(invoice)
```

## Invoice object
| field | type | notes |
|---|---|---|
| id | string | |
| customer | string | any Unicode |
| currency | string | ISO 4217 code, e.g. "USD" |
| issued | string | YYYY-MM-DD |
| lines | array | at most 1000 items |
| lines[].sku | string | |
| lines[].qty | integer | negative for returned items |
| lines[].unit_cents | integer | >= 0, in minor units (cents) |
| lines[].name | string | optional |
| note | string | optional |
"""


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", creationflags=NOWIN, **kw)
    if r.returncode: sys.exit(f"{cmd[0]} failed:\n{r.stdout}\n{r.stderr}")
    return r.stdout


def build_dist():
    shutil.rmtree(DIST, ignore_errors=True); DIST.mkdir()
    bundle = HERE / "_bundle.js"
    run([str(TOOLS / "esbuild.cmd"), str(HERE / "src" / "index.js"), "--bundle", "--platform=node", "--format=cjs", "--minify",
         f"--outfile={bundle}"], shell=False)
    run([str(TOOLS / "javascript-obfuscator.cmd"), str(bundle), "--output", str(DIST / "nwsdk.min.js"), *OBFUSCATE])
    bundle.unlink()
    (DIST / "package.json").write_text(json.dumps({"name": "@northwind/billing", "version": "3.2.1", "main": "nwsdk.min.js",
                                                   "license": "UNLICENSED"}, indent=2) + "\n", encoding="utf-8")
    (DIST / "README.md").write_text(README, encoding="utf-8")


def line(rnd, qty_lo=1, qty_hi=12, name_p=0.5, names=("Coffee beans", "Tea tin", "Mug", "Filter papers", "Grinder")):
    l = {"sku": f"SKU-{rnd.randint(1000, 99999)}", "qty": rnd.randint(qty_lo, qty_hi), "unit_cents": rnd.randint(50, 250000)}
    if rnd.random() < name_p: l["name"] = rnd.choice(names)
    return l


def invoice(rnd, i, **over):
    inv = {"id": f"INV-2026-{i:05d}", "customer": rnd.choice(["Acme Corp", "Globex Ltd", "Initech", "Umbrella plc", "Hooli"]),
           "currency": rnd.choice(["USD", "EUR", "GBP", "CHF"]), "issued": f"20{rnd.randint(21, 26)}-{rnd.randint(1, 12):02d}-{rnd.randint(1, 28):02d}",
           "lines": [line(rnd) for _ in range(rnd.randint(1, 12))]}
    inv.update(over)
    return inv


def cases():
    rnd, out, n = random.Random(20261030), [], 0
    def add(bucket, inv):
        nonlocal n
        n += 1; inv.setdefault("id", f"INV-2026-{n:05d}"); out.append({"bucket": bucket, "invoice": inv})
    for _ in range(14): add("typical", invoice(rnd, n + 1))
    for note in ["Net 30", "Thanks for your order!", "PO 77812 / attn. accounts payable"]: add("note", invoice(rnd, n + 1, note=note))
    add("empty_strings", invoice(rnd, n + 1, note="", lines=[{"sku": "SKU-1", "qty": 2, "unit_cents": 999, "name": ""}]))
    for _ in range(4):
        inv = invoice(rnd, n + 1); inv["lines"].append({"sku": "SKU-RET", "qty": -rnd.randint(1, 3), "unit_cents": rnd.randint(100, 9000), "name": "Return"})
        add("refund", inv)
    for cur, items in [("JPY", [(1, 150)]), ("JPY", [(3, 50)]), ("KRW", [(-1, 250)]), ("KRW", [(7, 12345)]), ("JPY", [(-3, 50)]), ("KRW", [(1, 1049)])]:
        add("zero_decimal", invoice(rnd, n + 1, currency=cur, lines=[{"sku": f"SKU-{q}{u}", "qty": q, "unit_cents": u} for q, u in items]))
    for cur in ["SEK", "AUD", "BRL"]: add("other_currency", invoice(rnd, n + 1, currency=cur))
    for cust, note, nm in [("Café Müller", None, None), ("Café Müller", None, None), ("주식회사 노스윈드", "감사합니다", None),
                           ("Initech", "Delivered ✔ 📦", None), ("Acme Corp", None, "Crème brûlée")]:
        inv = invoice(rnd, n + 1, customer=cust)
        if note: inv["note"] = note
        if nm: inv["lines"][0]["name"] = nm
        add("unicode", inv)
    add("many_lines_255", invoice(rnd, n + 1, lines=[line(rnd, name_p=0.1) for _ in range(255)]))
    for k in (256, 300, 1000): add("many_lines", invoice(rnd, n + 1, lines=[line(rnd, name_p=0.1) for _ in range(k)]))
    for d in ["2019-12-31", "1995-06-15", "2020-01-01"]: add("dates", invoice(rnd, n + 1, issued=d))
    add("no_lines", invoice(rnd, n + 1, lines=[]))
    add("big_values", invoice(rnd, n + 1, lines=[{"sku": "SKU-BIG", "qty": 900000, "unit_cents": 4_000_000}, {"sku": "SKU-NEG", "qty": -70000, "unit_cents": 2_500_000}]))
    return out


def expected(cs):
    """Run the real SDK (the obfuscated dist, exactly what the agent sees) on every case."""
    script = ("const b=require(process.argv[1]);const cs=JSON.parse(require('fs').readFileSync(0,'utf8'));"
              "process.stdout.write(JSON.stringify(cs.map(c=>b.toPayload(c.invoice))));")
    return json.loads(run(["node", "-e", script, str(DIST / "nwsdk.min.js")], input=json.dumps(cs)))


if __name__ == "__main__":
    build_dist()
    cs = cases()
    for c, p in zip(cs, expected(cs)): c["payload"] = p
    HIDDEN.mkdir(exist_ok=True)
    (HIDDEN / "cases.json").write_text(json.dumps(cs, ensure_ascii=False, indent=1), encoding="utf-8")
    sys.path.insert(0, str(HERE)); import reference
    bad = [c["bucket"] for c in cs if reference.encode_invoice(c["invoice"]) != c["payload"]]
    print(f"{len(cs)} hidden cases; reference mismatches: {bad or 'none'}; dist {(DIST / 'nwsdk.min.js').stat().st_size} bytes")
