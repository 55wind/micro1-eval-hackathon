"""Reference solution for the invoice target: a Python port of src/format.js. Never shown to the agent; it proves the
task is solvable and that the grader accepts a correct answer."""
import base64
import datetime
import unicodedata

CURRENCIES = ["USD", "EUR", "GBP", "JPY", "KRW", "CHF"]
ZERO_DECIMAL = {"JPY", "KRW"}
EPOCH = datetime.date(2020, 1, 1)


def varint(n, out):
    while True:
        b, n = n % 128, n // 128
        out.append(b | 0x80 if n else b)
        if not n:
            return


def zigzag(n):
    return n * 2 if n >= 0 else -n * 2 - 1


def utf8(s):
    return list(unicodedata.normalize("NFC", s).encode("utf-8"))


def put_str(s, out):
    b = utf8(s)
    varint(len(b), out)
    out += b


def crc16(data):
    c = 0xFFFF
    for b in data:
        c ^= b << 8
        for _ in range(8):
            c = ((c << 1) ^ 0x1021) & 0xFFFF if c & 0x8000 else (c << 1) & 0xFFFF
    return c


def js_round_div100(a):  # JavaScript Math.round(a / 100): halves go up, towards +infinity
    q, r = divmod(a, 100)
    return q + (1 if r >= 50 else 0)


def encode_invoice(inv):
    lines = inv.get("lines") or []
    out = [0x4E, 0x57, 0x58]
    v2 = len(lines) > 255
    out.append(2 if v2 else 1)
    amounts = [l["qty"] * l["unit_cents"] for l in lines]
    if inv["currency"] in ZERO_DECIMAL:
        amounts = [js_round_div100(a) for a in amounts]
    flags = 0
    if inv.get("note"):
        flags |= 1
    if any(a < 0 for a in amounts):
        flags |= 2
    text = inv["customer"] + (inv.get("note") or "") + "".join(l.get("name") or "" for l in lines)
    if any(ord(c) > 0x7F for c in text):
        flags |= 4
    out.append(flags)
    put_str(inv["id"], out)
    cust = utf8(inv["customer"])
    varint(len(cust), out)
    out += [b ^ ((0x5A + i * 7) & 0xFF) for i, b in enumerate(cust)]
    if inv["currency"] in CURRENCIES:
        out.append(CURRENCIES.index(inv["currency"]))
    else:
        out.append(0xFF)
        out += [ord(c) & 0x7F for c in inv["currency"]]
    days = (datetime.date.fromisoformat(inv["issued"]) - EPOCH).days
    out += [days & 0xFF, (days >> 8) & 0xFF]
    out += [len(lines) & 0xFF, (len(lines) >> 8) & 0xFF] if v2 else [len(lines)]
    for l, a in zip(lines, amounts):
        put_str(l["sku"], out)
        varint(zigzag(l["qty"]), out)
        varint(zigzag(a), out)
        if l.get("name"):
            out.append(1)
            put_str(l["name"], out)
        else:
            out.append(0)
    if flags & 1:
        put_str(inv["note"], out)
    c = crc16(out)
    out += [c >> 8, c & 0xFF]
    return base64.b64encode(bytes(out)).decode()
