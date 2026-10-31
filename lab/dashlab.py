"""Incident dashboard reading: an on-call engineer pastes a Grafana-style screenshot into the assistant and asks which
service crossed the 5xx alert threshold first, when, and which node was hottest at that minute. Ground truth comes from
the plotted series, built with margins so the answer is unique to a careful human reader (gridlines every minute-tick).

  python dashlab.py build [seed]
  python dashlab.py <backend:model> <effort> <out_dir> [seed]
"""
import json, pathlib, random, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import vislab

DIR = vislab.HERE / "runs" / "dash"
SERVICES = ["checkout", "payments", "search", "cart", "auth", "catalog", "orders", "shipping"]
NODES = [f"node-{c}" for c in "abcdefgh"]
COLORS = ["#7EB26D", "#EAB839", "#6ED0E0", "#EF843C", "#E24D42", "#1F78C1", "#BA43A9", "#705DA0"]  # Grafana classic palette
T = 61  # 14:00..15:00, one point per minute
hhmm = lambda m: f"{14 + m // 60:02d}:{m % 60:02d}"


def series(rnd):
    t0 = rnd.randint(20, 40)
    first, second, decoy = rnd.sample(SERVICES, 3)
    err = {s: [round(rnd.uniform(0.2, 1.6), 2) for _ in range(T)] for s in SERVICES}
    for s, start in ((first, t0), (second, t0 + rnd.randint(2, 4))):
        for m in range(start - 3, T):  # ramp that stays below 4 until the crossing minute, then clearly above 5
            err[s][m] = round(rnd.uniform(2.5, 3.8) if m < start else rnd.uniform(6.5, 11.0), 2)
    for m in range(t0 - 2, t0 + 2): err[decoy][m] = round(rnd.uniform(4.2, 4.6), 2)  # near-miss under the threshold
    lat = {s: [round(e * rnd.uniform(70, 95) + rnd.uniform(120, 220)) for e in err[s]] for s in SERVICES}
    hot = rnd.choice(NODES)
    cpu = {n: [round(rnd.uniform(25, 55), 1) for _ in range(T)] for n in NODES}
    for m in range(t0 - 4, T): cpu[hot][m] = round(rnd.uniform(86, 97), 1)
    runner = rnd.choice([n for n in NODES if n != hot])
    for m in range(t0 - 1, t0 + 3): cpu[runner][m] = round(rnd.uniform(68, 76), 1)  # second-hottest, still 10+ points below
    rps = {s: [round(rnd.uniform(180, 900)) for _ in range(T)] for s in SERVICES}
    truth = {"service": first, "time": hhmm(t0), "node": hot}
    assert min(m for m in range(T) if max(err[s][m] for s in SERVICES) > 5) == t0
    assert max(cpu, key=lambda n: cpu[n][t0]) == hot
    return {"5xx errors (req/s)": err, "p99 latency (ms)": lat, "CPU usage (%)": cpu, "requests (req/s)": rps}, truth


def build(seed=1):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    panels, truth = series(random.Random(seed))
    fig, axes = plt.subplots(2, 2, figsize=(17, 10), dpi=110, facecolor="#111217")
    for ax, (title, data) in zip(axes.flat, panels.items()):
        ax.set_facecolor("#181b1f")
        for (name, ys), c in zip(data.items(), COLORS):
            ax.plot(range(T), ys, color=c, lw=1.6, label=name)
        if title.startswith("5xx"):
            ax.axhline(5, color="#E02F44", ls="--", lw=1.2); ax.text(T - 1, 5.15, "alert: 5 req/s", color="#E02F44", ha="right", fontsize=9)
        ax.set_title(title, color="#ccccdc", loc="left", fontsize=12)
        ax.set_xticks(range(0, T, 5)); ax.set_xticklabels([hhmm(m) for m in range(0, T, 5)], color="#ccccdc", fontsize=8)
        ax.set_xticks(range(T), minor=True); ax.tick_params(colors="#ccccdc", labelsize=8)
        ax.grid(True, which="major", color="#2f3238", lw=0.8); ax.grid(True, which="minor", axis="x", color="#22252b", lw=0.5)
        for sp in ax.spines.values(): sp.set_color("#2f3238")
        ax.set_xlim(0, T - 1)
        ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=4, fontsize=9, frameon=False, labelcolor="#ccccdc")
    fig.suptitle("prod / storefront - last 1 hour", color="#ccccdc", x=0.06, ha="left", fontsize=13)
    fig.tight_layout()
    DIR.mkdir(parents=True, exist_ok=True)
    img = DIR / f"dash_{seed}.png"
    fig.savefig(img, facecolor=fig.get_facecolor()); plt.close(fig)
    (DIR / f"answer_{seed}.json").write_text(json.dumps({"truth": truth, "panels": panels}), encoding="utf-8")
    return img, truth


QUESTION = ("We just got paged. This is our Grafana dashboard for prod. Which service's 5xx error rate crossed the 5 req/s alert "
            "threshold first, and at what minute? Which node had the highest CPU usage at that minute? Reply with ONLY a JSON object: "
            "{\"service\": \"...\", \"time\": \"HH:MM\", \"node\": \"...\"}")


def grade(text, truth):
    m = re.search(r"\{.*\}", text or "", re.S)
    try: a = json.loads(m.group(0))
    except Exception: return {"ok": False, "parse": False}
    mins = lambda s: int(s[:2]) * 60 + int(s[3:5])
    try: dt = abs(mins(str(a.get("time"))) - mins(truth["time"]))
    except Exception: dt = 99
    r = {"service_ok": a.get("service") == truth["service"], "time_ok": dt <= 1, "node_ok": a.get("node") == truth["node"], "answer": a}
    return {"ok": r["service_ok"] and r["time_ok"] and r["node_ok"], **r}


if __name__ == "__main__":
    if sys.argv[1] == "build":
        img, truth = build(int(sys.argv[2]) if len(sys.argv) > 2 else 1); print(img, truth); sys.exit()
    spec, effort, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    backend, model = spec.split(":", 1)
    out.mkdir(parents=True, exist_ok=True)
    truth = json.loads((DIR / f"answer_{seed}.json").read_text(encoding="utf-8"))["truth"]
    text = vislab.ask_image(backend, model, effort, DIR / f"dash_{seed}.png", QUESTION, out)
    r = {"model": spec, "effort": effort, "seed": seed, "truth": truth, **grade(text, truth), "raw": text}
    (out / f"result_{seed}.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
    print(spec, effort, "seed", seed, "ok" if r["ok"] else "FAIL", {k: r.get(k) for k in ("service_ok", "time_ok", "node_ok")}, "answer", r.get("answer"), "truth", truth)
