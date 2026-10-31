// Input checks the SDK runs before encoding.
const ISSUED = /^\d{4}-\d{2}-\d{2}$/;

function validateInvoice(inv) {
  if (!inv || typeof inv !== "object") throw new TypeError("invoice must be an object");
  for (const k of ["id", "customer", "currency", "issued"]) if (typeof inv[k] !== "string") throw new TypeError(`${k} must be a string`);
  if (!/^[A-Z]{3}$/.test(inv.currency)) throw new RangeError("currency must be an ISO 4217 code");
  if (!ISSUED.test(inv.issued)) throw new RangeError("issued must be YYYY-MM-DD");
  if (!Array.isArray(inv.lines) || inv.lines.length > 1000) throw new RangeError("lines must be an array of at most 1000 items");
  for (const l of inv.lines) {
    if (typeof l.sku !== "string" || !Number.isInteger(l.qty) || !Number.isInteger(l.unit_cents) || l.unit_cents < 0)
      throw new TypeError("each line needs sku (string), qty (integer) and unit_cents (integer >= 0)");
    if (l.name !== undefined && typeof l.name !== "string") throw new TypeError("line name must be a string");
  }
  if (inv.note !== undefined && typeof inv.note !== "string") throw new TypeError("note must be a string");
}

module.exports = { validateInvoice };
