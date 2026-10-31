"""Reference solution for the rules target: interprets hidden/spec.json as data (the JS engine is generated from the same
spec as code). Never shown to the agent. skip= drops one rule, which the build uses to prove each case isolates its rule."""
import datetime
import json
import pathlib

_SPEC = pathlib.Path(__file__).resolve().parent / "hidden" / "spec.json"
RULES = json.loads(_SPEC.read_text(encoding="utf-8")) if _SPEC.is_file() else []
TAX = {"US": 725, "CA": 1300, "GB": 2000, "DE": 1900, "FR": 2000, "NL": 2100, "SE": 2500, "NO": 2500, "CH": 810, "LI": 810,
       "JP": 1000, "KR": 1000, "AU": 1000, "NZ": 1500, "BR": 1700, "MX": 1600}


def trunc_div(a, b):
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def holds(c, o, s):
    k, v = c["kind"], c.get("v")
    return {"country": lambda: o["country"] in v, "tier": lambda: o.get("tier") == v, "coupon": lambda: o.get("coupon") == v,
            "sku_prefix": lambda: any(l["sku"].startswith(v) for l in o["lines"]), "min_qty": lambda: sum(l["qty"] for l in o["lines"]) >= v,
            "min_subtotal": lambda: s["subtotal"] >= v, "weekday": lambda: (datetime.date.fromisoformat(o["date"]).weekday() + 1) % 7 == v,
            "monthday": lambda: o["date"][5:] == v, "id_suffix": lambda: o["id"].endswith(v), "line_count": lambda: len(o["lines"]) == v}[k]()


def fired(o):
    s = {"subtotal": sum(l["qty"] * l["unit_cents"] for l in o["lines"])}
    return [r["id"] for r in RULES if all(holds(c, o, s) for c in r["when"])]


def price(o, skip=None):
    sub = sum(l["qty"] * l["unit_cents"] for l in o["lines"])
    s = {"subtotal": sub, "discount": 0, "shipping": 799 if sub < 5000 else 0, "fees": 0, "tax_bp": TAX.get(o["country"], 0)}
    for r in RULES:
        if r["id"] == skip or not all(holds(c, o, s) for c in r["when"]): continue
        t, v = r["then"]["kind"], r["then"].get("v")
        if t == "pct": s["discount"] += trunc_div((s["subtotal"] - s["discount"]) * v, 10000)
        elif t == "fixed": s["discount"] += v
        elif t == "ship_add": s["shipping"] += v
        elif t == "fee": s["fees"] += v
        elif t == "tax_add": s["tax_bp"] += v
        if r["stop"]: break
    disc = min(s["discount"], sub)
    taxable = sub - disc
    tax = trunc_div(taxable * s["tax_bp"], 10000)
    return {"subtotal": sub, "discount": disc, "shipping": s["shipping"], "fees": s["fees"], "tax": tax, "total": taxable + s["shipping"] + s["fees"] + tax}
