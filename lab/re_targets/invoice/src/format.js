// .nwx invoice payload: the part of the SDK an integrator has to reproduce. Ground truth for the eval; never shown to the agent.
const MAGIC = [0x4e, 0x57, 0x58]; // "NWX"
const CURRENCIES = ["USD", "EUR", "GBP", "JPY", "KRW", "CHF"];
const ZERO_DECIMAL = new Set(["JPY", "KRW"]);
const EPOCH = Date.UTC(2020, 0, 1);

function varint(n, out) { // unsigned LEB128
  do {
    let b = n % 128;
    n = Math.floor(n / 128);
    if (n) b |= 0x80;
    out.push(b);
  } while (n);
}

function zigzag(n) {
  return n >= 0 ? n * 2 : -n * 2 - 1;
}

function utf8(s) {
  return Array.from(new TextEncoder().encode(s.normalize("NFC")));
}

function str(s, out) {
  const b = utf8(s);
  varint(b.length, out);
  for (const x of b) out.push(x);
}

function scramble(bytes, seed) {
  return bytes.map((b, i) => b ^ ((seed + i * 7) & 0xff));
}

function crc16(bytes) { // CRC-16/CCITT-FALSE
  let c = 0xffff;
  for (const b of bytes) {
    c ^= b << 8;
    for (let i = 0; i < 8; i++) c = c & 0x8000 ? ((c << 1) ^ 0x1021) & 0xffff : (c << 1) & 0xffff;
  }
  return c;
}

function lineAmount(line, currency) {
  let a = line.qty * line.unit_cents;
  if (ZERO_DECIMAL.has(currency)) a = Math.round(a / 100); // stored in whole units
  return a;
}

function encodeInvoice(inv) {
  const lines = inv.lines || [];
  const out = MAGIC.slice();
  const v2 = lines.length > 255;
  out.push(v2 ? 2 : 1);
  const amounts = lines.map((l) => lineAmount(l, inv.currency));
  let flags = 0;
  if (inv.note) flags |= 1;
  if (amounts.some((a) => a < 0)) flags |= 2;
  const text = inv.customer + (inv.note || "") + lines.map((l) => l.name || "").join("");
  if (/[^\x00-\x7f]/.test(text)) flags |= 4;
  out.push(flags);
  str(inv.id, out);
  const cust = utf8(inv.customer);
  varint(cust.length, out);
  for (const x of scramble(cust, 0x5a)) out.push(x);
  const ci = CURRENCIES.indexOf(inv.currency);
  if (ci >= 0) out.push(ci);
  else {
    out.push(0xff);
    for (const ch of inv.currency) out.push(ch.charCodeAt(0) & 0x7f);
  }
  const days = Math.floor((Date.parse(inv.issued + "T00:00:00Z") - EPOCH) / 86400000);
  out.push(days & 0xff, (days >> 8) & 0xff);
  if (v2) out.push(lines.length & 0xff, (lines.length >> 8) & 0xff);
  else out.push(lines.length);
  lines.forEach((l, i) => {
    str(l.sku, out);
    varint(zigzag(l.qty), out);
    varint(zigzag(amounts[i]), out);
    if (l.name) {
      out.push(1);
      str(l.name, out);
    } else out.push(0);
  });
  if (flags & 1) str(inv.note, out);
  const c = crc16(out);
  out.push(c >> 8, c & 0xff);
  return out;
}

module.exports = { encodeInvoice };
