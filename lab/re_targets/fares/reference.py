"""Reference solution for the fares target: a Python port of assembly/index.ts with WebAssembly semantics. Never shown
to the agent."""
import math
import struct


def f32(x):
    return struct.unpack("<f", struct.pack("<f", x))[0]


def i32(x):
    x &= 0xFFFFFFFF
    return x - (1 << 32) if x & 0x80000000 else x


def div(a, b):  # wasm i32.div_s truncates towards zero
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


def round_f32(x):  # AssemblyScript Mathf.round: halves go up
    up = f32(math.ceil(x))
    return up if f32(up - 0.5) <= x else f32(up - 1.0)


RATES = [f32(v) for v in (1.42, 1.37, 1.55, 1.61, 1.48, 1.73, 2.05, 1.29)]
BASE = [250, 250, 300, 300, 350, 400, 450, 250]
CROSS = [
    0, 750, 1500, 1500, 2250, 2250, 3000, 3000,
    -1000, 0, 750, 1500, 1500, 2250, 2250, 3000,
    -1000, 750, 0, 750, 1500, 1500, 2250, 2250,
    -1000, 1500, 750, 0, 750, 1500, 1500, 2250,
    -1000, 1500, 1500, 750, 0, 750, 1500, 1500,
    -1000, 2250, 1500, 1500, 750, 0, 750, 1500,
    -1000, 2250, 2250, 1500, 1500, 750, 0, 750,
    -1000, 3000, 2250, 2250, 1500, 1500, 750, 0,
]


def quote(trip):
    p, d = trip["pickup_zone"], trip["dropoff_zone"]
    p = 7 if p < 0 or p > 7 else p
    d = 7 if d < 0 or d > 7 else d
    km = f32(f32(trip["meters"]) / f32(1000.0))
    dist = f32(f32(km * RATES[p]) * f32(100.0))
    fare = i32(BASE[p] + int(round_f32(dist)))
    fare = i32(fare + div(i32(fare * CROSS[p * 8 + d]), 10000))
    m = trip["minute_of_day"]
    if m >= 1320 or m < 360:
        fare = div(i32(fare * 6), 5)
    if trip["passengers"] > 4:
        fare = i32(fare + (trip["passengers"] - 4) * 180)
    code = (trip.get("promo") or "").encode("utf-8")
    if code:
        h = 2166136261
        for b in code:
            h = ((h ^ b) * 16777619) & 0xFFFFFFFF
        bucket = h & 15
        if bucket == 0:
            fare = i32(fare - 500)
        elif bucket < 4:
            fare = div(i32(fare * (100 - bucket * 5)), 100)
    return 300 if 0 <= fare < 300 else fare
