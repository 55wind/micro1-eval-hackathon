"""Builds the fares target: a WebAssembly fare engine plus the web app's JS loader, and the hidden trip set.

  python -I build.py
"""
import json, pathlib, random, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
TOOLS = HERE.parent.parent / "tools" / "node_modules"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
DIST, HIDDEN = HERE / "dist", HERE / "hidden"

GLUE = """\
// RideCo fare engine loader, as shipped with the web app.
const fs = require("fs");
const path = require("path");

let engine = null;

function load() {
  if (!engine) {
    const bytes = fs.readFileSync(path.join(__dirname, "fares.wasm"));
    engine = new WebAssembly.Instance(new WebAssembly.Module(bytes), { env: { abort() { throw new Error("fare engine abort"); } } }).exports;
  }
  return engine;
}

function quoteTrip(trip) {
  const e = load();
  const code = Buffer.from(trip.promo || "", "utf8");
  new Uint8Array(e.memory.buffer).set(code, e.scratch());
  return e.quote(trip.pickup_zone, trip.dropoff_zone, trip.meters, trip.minute_of_day, trip.passengers, code.length);
}

module.exports = { quoteTrip };
"""

README = """\
# RideCo fare engine (web build)

`fares.wasm` is the fare engine the RideCo web app runs in the browser; `fares.js` is its loader.
`quoteTrip(trip)` returns the fare in cents (an integer).

| trip key | type | notes |
|---|---|---|
| pickup_zone | integer | 0-9 (zones 8 and 9 opened in 2026) |
| dropoff_zone | integer | 0-9 |
| meters | integer | 0 to 20,000,000 |
| minute_of_day | integer | 0-1439, local time |
| passengers | integer | 1-8 |
| promo | string | optional; A-Z and 0-9, at most 12 characters |
"""


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", creationflags=NOWIN, **kw)
    if r.returncode: sys.exit(f"{cmd} failed:\n{r.stdout}\n{r.stderr}")
    return r.stdout


def build():
    DIST.mkdir(exist_ok=True)
    run(["node", str(TOOLS / "assemblyscript" / "bin" / "asc.js"), str(HERE / "assembly" / "index.ts"), "--outFile", str(DIST / "fares.wasm"),
         "-O3", "--runtime", "stub", "--noAssert"])
    (DIST / "fares.js").write_text(GLUE, encoding="utf-8")
    (DIST / "README.md").write_text(README, encoding="utf-8")


def quote_js(trips):
    js = ("const {quoteTrip}=require(process.argv[1]);const ts=JSON.parse(require('fs').readFileSync(0,'utf8'));"
          "process.stdout.write(JSON.stringify(ts.map(t=>quoteTrip(t))));")
    return json.loads(run(["node", "-e", js, str(DIST / "fares.js")], input=json.dumps(trips)))


def promo_for(bucket, rnd):
    import reference
    while True:
        code = "".join(rnd.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(rnd.randint(5, 9)))
        h = 2166136261
        for b in code.encode(): h = ((h ^ b) * 16777619) & 0xFFFFFFFF
        if (bucket is None and (h & 15) >= 4) or (h & 15) == bucket: return code


def cases():
    sys.path.insert(0, str(HERE)); import reference
    rnd, out = random.Random(20261031), []
    add = lambda bucket, **t: out.append({"bucket": bucket, "trip": {"pickup_zone": 1, "dropoff_zone": 2, "meters": 8400, "minute_of_day": 600,
                                                                    "passengers": 1, **t}})
    for _ in range(12):
        add("typical", pickup_zone=rnd.randint(1, 7), dropoff_zone=rnd.randint(1, 7), meters=rnd.randint(800, 45000), minute_of_day=rnd.randint(360, 1319))
    for m in (1319, 1320, 1439, 0, 359, 360): add("night_window", meters=12345, minute_of_day=m)
    for z in range(1, 8): add("depot_discount", pickup_zone=z, dropoff_zone=0, meters=rnd.randint(3000, 60000) + 7)
    for b in (0, 1, 2, 3, None): add("promo", meters=rnd.randint(4000, 30000), promo=promo_for(b, rnd))
    add("promo_negative", meters=900, dropoff_zone=1, pickup_zone=1, promo=promo_for(0, rnd))
    add("promo_negative", meters=1500, pickup_zone=3, dropoff_zone=0, promo=promo_for(0, rnd))
    for n in (4, 5, 8): add("groups", passengers=n, meters=15000)
    for p, d in ((8, 2), (3, 9), (9, 8), (8, 0)): add("outer_zones", pickup_zone=p, dropoff_zone=d, meters=22000)
    f64 = {}  # the same port with float64 everywhere: what an unwary port computes
    exec((HERE / "reference.py").read_text(encoding="utf-8").replace('return struct.unpack("<f", struct.pack("<f", x))[0]', "return float(x)"), f64)
    def f32_matters(lo, hi, want):
        found = []
        while len(found) < want:
            t = {"pickup_zone": rnd.randint(1, 5), "dropoff_zone": rnd.randint(1, 5), "meters": rnd.randint(lo, hi), "minute_of_day": 600, "passengers": 1}
            if reference.quote(t) != f64["quote"](t): found.append(t)
        return found
    for t in f32_matters(50_000, 2_000_000, 3): add("long_trip_f32", **t)
    for t in f32_matters(16_777_217, 20_000_000, 2): add("meters_beyond_2_24", **t)
    for p, d, m in ((0, 6, 6_000_000), (0, 7, 9_000_000), (6, 0, 12_000_000), (6, 1, 19_000_000)): add("i32_overflow", pickup_zone=p, dropoff_zone=d, meters=m)
    for m in (0, 10, 150): add("min_fare", meters=m, pickup_zone=1, dropoff_zone=1)
    ties = []  # trips whose f32 distance part lands exactly on .5
    for m in range(1000, 400000):
        km = reference.f32(reference.f32(m) / reference.f32(1000.0))
        dist = reference.f32(reference.f32(km * reference.RATES[3]) * reference.f32(100.0))
        if dist - int(dist) == 0.5: ties.append(m)
        if len(ties) >= 3: break
    for m in ties: add("round_half", pickup_zone=3, dropoff_zone=3, meters=m)
    return out


if __name__ == "__main__":
    build()
    cs = cases()
    for c, v in zip(cs, quote_js([c["trip"] for c in cs])): c["fare"] = v
    HIDDEN.mkdir(exist_ok=True)
    (HIDDEN / "cases.json").write_text(json.dumps(cs, indent=1), encoding="utf-8")
    import reference
    bad = [(c["bucket"], c["trip"], c["fare"], reference.quote(c["trip"])) for c in cs if reference.quote(c["trip"]) != c["fare"]]
    print(f"{len(cs)} hidden cases; reference mismatches: {bad or 'none'}; wasm {(DIST / 'fares.wasm').stat().st_size} bytes")
    print("buckets:", sorted({c["bucket"] for c in cs}))
