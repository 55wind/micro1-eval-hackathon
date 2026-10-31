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
