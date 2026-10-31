// Ledgerly sync API request signing. Ground truth for the eval; never shown to the agent.
// Looks like AWS SigV4 but differs in the details a port has to get right: repeated query keys keep their order, keys are
// sorted as JavaScript strings (UTF-16 code units), an empty body counts as no body, and only allow-listed headers are signed.
const crypto = require("crypto");

const SCHEME = "LDG1-HMAC-SHA256";
const SCOPE = "ledgerly_request";
const SIGNED = ["content-type", "host", "x-ledgerly-device", "x-ledgerly-workspace"];

const hmac = (key, data) => crypto.createHmac("sha256", key).update(data, "utf8").digest();
const sha256hex = (data) => crypto.createHash("sha256").update(data, "utf8").digest("hex");

function enc(s) { // RFC 3986 unreserved characters stay, everything else is percent-encoded UTF-8
  return encodeURIComponent(s).replace(/[!'()*]/g, (c) => "%" + c.charCodeAt(0).toString(16).toUpperCase());
}

function canonicalPath(pathname) {
  return pathname.split("/").map((seg) => enc(decodeURIComponent(seg))).join("/");
}

function canonicalQuery(params) {
  const pairs = [...params];
  pairs.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0)); // stable: repeated keys keep their order
  return pairs.map(([k, v]) => `${enc(k)}=${enc(v)}`).join("&");
}

function canonicalHeaders(headers, host) {
  const h = { host };
  for (const [k, v] of Object.entries(headers || {})) {
    const name = k.trim().toLowerCase();
    if (SIGNED.includes(name)) h[name] = String(v).trim().replace(/\s+/g, " ");
  }
  const names = Object.keys(h).sort();
  return { names: names.join(";"), block: names.map((n) => `${n}:${h[n]}\n`).join("") };
}

function stamp(ms) {
  return new Date(ms).toISOString().replace(/[-:]/g, "").replace(/\.\d{3}/, "");
}

function signRequest({ method, url, headers, body, timestamp, keyId, secret }) {
  const u = new URL(url);
  const when = stamp(timestamp);
  const day = when.slice(0, 8);
  const { names, block } = canonicalHeaders(headers, u.host);
  const canonical = [method.toUpperCase(), canonicalPath(u.pathname), canonicalQuery(u.searchParams), block, names,
    body ? sha256hex(body) : "UNSIGNED-EMPTY"].join("\n");
  const toSign = [SCHEME, when, `${day}/${SCOPE}`, sha256hex(canonical)].join("\n");
  const key = hmac(hmac("LDG1" + secret, day), SCOPE);
  const signature = hmac(key, toSign).toString("hex");
  return {
    authorization: `${SCHEME} Credential=${keyId}/${day}/${SCOPE}, SignedHeaders=${names}, Signature=${signature}`,
    "x-ledgerly-date": when,
  };
}

module.exports = { signRequest };
