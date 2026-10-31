"""Reference solution for the signer target: a Python port of src/sync/signer.js. Never shown to the agent."""
import datetime
import hashlib
import hmac
import re
import urllib.parse

SCHEME, SCOPE = "LDG1-HMAC-SHA256", "ledgerly_request"
SIGNED = ["content-type", "host", "x-ledgerly-device", "x-ledgerly-workspace"]


def enc(s):
    return urllib.parse.quote(s.encode("utf-8"), safe="-_.~")


def remove_dot_segments(path):  # RFC 3986 section 5.2.4, which WHATWG URL parsing follows for these inputs
    out = []
    for seg in path.split("/")[1:]:
        if seg == "..":
            if out: out.pop()
        elif seg != ".":
            out.append(seg)
    trailing = path.endswith("/.") or path.endswith("/..")
    return "/" + "/".join(out) + ("/" if trailing and out else "")


def js_order(s):  # JavaScript compares strings by UTF-16 code units
    return s.encode("utf-16-be")


def sign_request(req):
    parts = urllib.parse.urlsplit(req["url"])
    host = parts.hostname.lower() + (f":{parts.port}" if parts.port not in (None, 443) else "")
    path = remove_dot_segments(parts.path or "/")
    canon_path = "/".join(enc(urllib.parse.unquote(seg)) for seg in path.split("/"))
    pairs = sorted(urllib.parse.parse_qsl(parts.query, keep_blank_values=True), key=lambda kv: js_order(kv[0]))
    canon_query = "&".join(f"{enc(k)}={enc(v)}" for k, v in pairs)
    h = {"host": host}
    for k, v in (req.get("headers") or {}).items():
        name = k.strip().lower()
        if name in SIGNED:
            h[name] = re.sub(r"\s+", " ", str(v).strip())
    names = sorted(h)
    block = "".join(f"{n}:{h[n]}\n" for n in names)
    body = req.get("body")
    body_hash = hashlib.sha256(body.encode("utf-8")).hexdigest() if body else "UNSIGNED-EMPTY"
    when = (datetime.datetime(1970, 1, 1) + datetime.timedelta(seconds=req["timestamp"] // 1000)).strftime("%Y%m%dT%H%M%SZ")
    day = when[:8]
    canonical = "\n".join([req["method"].upper(), canon_path, canon_query, block, ";".join(names), body_hash])
    to_sign = "\n".join([SCHEME, when, f"{day}/{SCOPE}", hashlib.sha256(canonical.encode("utf-8")).hexdigest()])
    mac = lambda key, data: hmac.new(key, data.encode("utf-8"), hashlib.sha256).digest()
    key = mac(mac(("LDG1" + req["secret"]).encode("utf-8"), day), SCOPE)
    sig = hmac.new(key, to_sign.encode("utf-8"), hashlib.sha256).hexdigest()
    return {"authorization": f"{SCHEME} Credential={req['key_id']}/{day}/{SCOPE}, SignedHeaders={';'.join(names)}, Signature={sig}",
            "x-ledgerly-date": when}
