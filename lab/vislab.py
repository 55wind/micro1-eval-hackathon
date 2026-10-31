"""Architecture-diagram review: a security reviewer gets a network diagram as an image (as architecture reviews do) and must
list every host reachable from the Internet over tcp/22, hop by hop. Ground truth by graph search over the edges drawn.
The renderer only keeps an arrow if its line crosses no other host box and its port label touches no other line, label or box,
so every flow is readable by a person. The same flows as a text table are the control.

  python vislab.py build [seed] [small|large]
  python vislab.py <backend:model> <effort> <out_dir> [seed] [image|text|edges]
"""
import base64, json, math, pathlib, random, re, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import devlab

HERE = pathlib.Path(__file__).resolve().parent
DIR = HERE / "runs" / "vis"
ZONES = [("Internet", ["Internet"]), ("DMZ", ["edge-lb", "bastion", "vpn-gw", "mail-relay", "waf"]),
         ("App", ["api-1", "api-2", "web-1", "web-2", "worker-1", "worker-2", "ci-runner"]),
         ("Data", ["pg-primary", "pg-replica", "redis", "es-1", "s3-gw"]), ("Mgmt", ["jump-1", "monitor", "backup", "ad-dc", "hsm"])]
ROLE = {"edge": ["tcp/443"], "bastion": ["tcp/22"], "vpn": ["udp/1194"], "mail": ["tcp/25"], "waf": ["tcp/443"], "api": ["tcp/443", "tcp/8080"],
        "web": ["tcp/443", "tcp/80"], "worker": ["tcp/8080"], "ci": ["tcp/443"], "pg": ["tcp/5432"], "redis": ["tcp/6379"],
        "es": ["tcp/9200"], "s3": ["tcp/443"], "jump": ["tcp/3389"], "monitor": ["tcp/9090"], "backup": ["tcp/873"],
        "ad": ["tcp/389", "tcp/636"], "hsm": ["tcp/1792"]}
ENTRY = [("Internet", "edge-lb", "tcp/443"), ("Internet", "bastion", "tcp/22"), ("Internet", "vpn-gw", "udp/1194"),
         ("Internet", "mail-relay", "tcp/25"), ("Internet", "waf", "tcp/443")]
ROLE.update({"cdn": ["tcp/443"], "sftp": ["tcp/22"], "admin": ["tcp/443"], "auth": ["tcp/443", "tcp/8443"], "billing": ["tcp/8080"],
             "kafka": ["tcp/9092"], "mongo": ["tcp/27017"], "vault": ["tcp/8200"], "log": ["tcp/514"]})
LARGE = [("Internet", ["Internet"]), ("Edge", ["cdn-edge", "edge-lb", "waf", "bastion", "vpn-gw", "mail-relay", "sftp-gw"]),
         ("Web", ["web-1", "web-2", "web-3", "web-4", "admin-ui"]), ("App", ["api-1", "api-2", "api-3", "auth-svc", "billing", "worker-1", "worker-2", "ci-runner"]),
         ("Data", ["pg-primary", "pg-replica", "redis", "es-1", "kafka", "s3-gw", "mongo"]),
         ("Mgmt", ["jump-1", "monitor", "backup", "ad-dc", "hsm", "vault", "log-srv"])]
ROLE.update({"dns": ["udp/53"], "status": ["tcp/443"], "search": ["tcp/9200"], "clickhouse": ["tcp/8123"], "siem": ["tcp/514"], "patch": ["tcp/8530"]})
XL = [("Internet", ["Internet"]), ("Edge", ["cdn-edge", "edge-lb", "waf", "bastion", "vpn-gw", "mail-relay", "sftp-gw", "api-gw", "dns-1"]),
      ("Web", ["web-1", "web-2", "web-3", "web-4", "web-5", "web-6", "admin-ui", "status-ui"]),
      ("App", ["api-1", "api-2", "api-3", "api-4", "auth-svc", "billing", "search-svc", "worker-1", "worker-2", "worker-3", "ci-runner"]),
      ("Data", ["pg-primary", "pg-replica", "redis", "redis-2", "es-1", "es-2", "kafka", "s3-gw", "mongo", "clickhouse"]),
      ("Mgmt", ["jump-1", "jump-2", "monitor", "backup", "ad-dc", "hsm", "vault", "log-srv", "siem", "patch-srv"])]
LAYOUTS = {"small": (ZONES, ENTRY, 5, 10, 3),  # zones, entry flows, min/max SSH-reachable hosts, min hop depth
           "large": (LARGE, ENTRY + [("Internet", "cdn-edge", "tcp/443"), ("Internet", "sftp-gw", "tcp/22")], 8, 18, 4),
           "xl": (XL, ENTRY + [("Internet", "cdn-edge", "tcp/443"), ("Internet", "sftp-gw", "tcp/22"), ("Internet", "api-gw", "tcp/443"),
                               ("Internet", "dns-1", "udp/53")], 10, 26, 5)}


def ssh_reach(edges):
    dist, frontier = {}, ["Internet"]
    while frontier:
        nxt = []
        for a in frontier:
            for x, b, port in edges:
                if x == a and port in ("tcp/22", "any") and b not in dist:
                    dist[b] = dist.get(a, 0) + 1; nxt.append(b)
        frontier = nxt
    return dist


def draw(rnd, ZONES, ENTRY):
    import matplotlib.pyplot as plt
    n = max(len(hs) for _, hs in ZONES)
    xl, yl = (-1.5, len(ZONES) * 3.2 - 1.7), (-(n - 1) * 0.8 - 0.8, (n - 1) * 0.8 + 1.4)
    fig, ax = plt.subplots(figsize=((xl[1] - xl[0]) * 1.076, (yl[1] - yl[0]) * 0.93), dpi=110)  # same scale as the 5-zone layout
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.axis("off")
    R, inv = fig.canvas.get_renderer(), ax.transData.inverted()
    box = lambda t: t.get_window_extent(R).transformed(inv)
    pos = {h: (x * 3.2, -y * 1.6 + (len(hs) - 1) * 0.8) for x, (z, hs) in enumerate(ZONES) for y, h in enumerate(hs)}
    zone = {h: x for x, (z, hs) in enumerate(ZONES) for h in hs}
    titles = []  # zone titles are obstacles too, so no line or label covers them
    for x, (z, hs) in enumerate(ZONES):
        ys = [pos[h][1] for h in hs]
        ax.add_patch(plt.Rectangle((x * 3.2 - 1.1, min(ys) - 0.6), 2.2, max(ys) - min(ys) + 1.2, fill=False, ls="--", lw=1.2))
        titles.append(box(ax.text(x * 3.2, max(ys) + 0.85, z, ha="center", fontsize=13, weight="bold")).expanded(1.2, 1.4))
    nb = {h: box(ax.text(*pos[h], h, ha="center", va="center", fontsize=11, zorder=3,
                         bbox=dict(boxstyle="round,pad=0.4", fc="#eef3ff", ec="black"))).expanded(1.12, 1.35) for h in pos}
    segs, labels, edges, ang = [], list(titles), [], {h: [] for h in pos}
    heading = lambda a, b: math.degrees(math.atan2((pos[b][1] - pos[a][1]) * 0.93, (pos[b][0] - pos[a][0]) * 1.076))
    crowded = lambda h, t: any(abs((t - o + 180) % 360 - 180) < 12 for o in ang[h])  # arrowheads at one host stay 12+ degrees apart

    def pts(a, b):  # ponytail: sampled line instead of exact geometry; 120 samples is finer than a label box
        (x1, y1), (x2, y2) = pos[a], pos[b]
        return [p for p in ((x1 + (x2 - x1) * i / 120, y1 + (y2 - y1) * i / 120) for i in range(121))
                if not nb[a].contains(*p) and not nb[b].contains(*p)]

    def place(a, b, port, force=False):
        if any(x == b and y == a for x, y, _ in edges): return
        line = pts(a, b)
        clear = lambda bx: not any(bx.contains(*p) for p in line)
        if not force and not (all(clear(nb[h]) for h in pos if h not in (a, b)) and all(clear(l) for l in labels)): return
        if not force and (crowded(a, heading(a, b)) or crowded(b, heading(b, a))): return
        for t in (0.5, 0.42, 0.58, 0.34, 0.66, 0.27, 0.73):
            p = line[int(t * (len(line) - 1))]
            txt = ax.text(*p, port, fontsize=9, ha="center", va="center", zorder=2, bbox=dict(fc="white", ec="none", pad=0.5))
            lb = box(txt).expanded(1.1, 1.25)
            if force or (not any(lb.overlaps(o) for o in labels + list(nb.values()))
                         and not any(lb.contains(*q) for s in segs for q in s)):
                ax.annotate("", xy=line[-1], xytext=line[0], zorder=1, arrowprops=dict(arrowstyle="-|>", lw=1.0, shrinkA=0, shrinkB=0, mutation_scale=16))
                segs.append(line); labels.append(lb); edges.append((a, b, port))
                ang[a].append(heading(a, b)); ang[b].append(heading(b, a))
                return
            txt.remove()

    for e in ENTRY: place(*e, force=True)
    names = [h for h in pos if h != "Internet"]
    cands = [(a, b) for a in names for b in names if a != b]
    rnd.shuffle(cands)
    for a, b in cands:
        d = zone[b] - zone[a]
        if rnd.random() < (0.30 if d == 1 else 0.10 if d in (0, -1, 2) else 0.03):
            r = rnd.random()
            place(a, b, "any" if r < 0.08 else "tcp/22" if r < 0.38 else rnd.choice(ROLE[b.split("-")[0]]))
    return fig, edges


def draw_elbow(rnd, ZONES, ENTRY):
    """draw.io-style diagram: every flow is an orthogonal connector routed through its own channel between two neighbouring
    zones, so finding where a line ends means following it through right-angle crossings. The port label sits only at the
    source end. Connectors never share a channel or run on top of each other, so a careful person can trace every one."""
    import matplotlib.pyplot as plt
    CX, BW, RS, M = 4.6, 0.85, 1.5, 0.85  # column pitch, box half-width, row pitch, label margin before the first channel
    col = {h: x for x, (z, hs) in enumerate(ZONES) for h in hs}
    pos = {h: (x * CX, -r * RS + (len(hs) - 1) * RS / 2) for x, (z, hs) in enumerate(ZONES) for r, h in enumerate(hs)}
    side = lambda h, o: 1 if col[o] > col[h] else -1
    edges, load = [], {}

    def add(a, b, port):
        edges.append((a, b, port))
        for h, o in ((a, b), (b, a)): load[(h, side(h, o))] = load.get((h, side(h, o)), 0) + 1

    for e in ENTRY: add(*e)
    names = [h for h in pos if h != "Internet"]
    cands = [(a, b) for a in names for b in names if abs(col[a] - col[b]) == 1]
    rnd.shuffle(cands)
    for a, b in cands:
        if (rnd.random() < (0.35 if col[b] > col[a] else 0.12) and load.get((a, side(a, b)), 0) < 4 and load.get((b, side(b, a)), 0) < 4
                and not any({x, y} == {a, b} for x, y, _ in edges)):
            r = rnd.random()
            add(a, b, "any" if r < 0.08 else "tcp/22" if r < 0.38 else rnd.choice(ROLE[b.split("-")[0]]))
    while True:  # geometry; drop a non-entry edge whenever two horizontal runs in one gap would lie on top of each other
        group = {}
        for i, (a, b, _) in enumerate(edges):
            for h, o in ((a, b), (b, a)): group.setdefault((h, side(h, o)), []).append((i, o))
        bh = {h: max(0.38, 0.1 + 0.11 * max([len(l) for (x, _), l in group.items() if x == h] or [0])) for h in pos}  # taller box, more ports
        py = {}
        for (h, s), lst in group.items():
            lst.sort(key=lambda t: -pos[t[1]][1])
            for k, (i, o) in enumerate(lst): py[(i, h)] = pos[h][1] + ((bh[h] - 0.11) * (1 - 2 * k / (len(lst) - 1)) if len(lst) > 1 else 0)
        gaps = {}
        for i, (a, b, _) in enumerate(edges): gaps.setdefault(min(col[a], col[b]), []).append(i)
        chx = {}
        for g, lst in gaps.items():
            lo, hi = g * CX + BW + M, (g + 1) * CX - BW - M
            for k, i in enumerate(rnd.sample(lst, len(lst))): chx[i] = lo + (k + 0.5) * (hi - lo) / len(lst)
        runs = []  # (gap, y, x0, x1, edge)
        for i, (a, b, _) in enumerate(edges):
            xa, xb = pos[a][0] + side(a, b) * BW, pos[b][0] + side(b, a) * BW
            runs += [(min(col[a], col[b]), py[(i, a)], *sorted((xa, chx[i])), i), (min(col[a], col[b]), py[(i, b)], *sorted((chx[i], xb)), i)]
        bad = next((max(r[4], s[4]) for r in runs for s in runs if r[4] != s[4] and r[0] == s[0] and abs(r[1] - s[1]) < 0.09
                    and r[2] < s[3] and s[2] < r[3] and max(r[4], s[4]) >= len(ENTRY)), None)
        if bad is None: break
        edges.pop(bad)
    n = max(len(hs) for _, hs in ZONES)
    xl, yl = (-BW - 0.6, (len(ZONES) - 1) * CX + BW + 0.6), (-(n - 1) * RS / 2 - 0.9, (n - 1) * RS / 2 + 1.3)
    fig, ax = plt.subplots(figsize=((xl[1] - xl[0]) * 0.8, (yl[1] - yl[0]) * 0.8), dpi=150)
    ax.set_xlim(*xl); ax.set_ylim(*yl); ax.axis("off")
    for x, (z, hs) in enumerate(ZONES):
        ys = [pos[h][1] for h in hs]
        ax.add_patch(plt.Rectangle((x * CX - BW - 0.2, min(ys) - 0.6), 2 * BW + 0.4, max(ys) - min(ys) + 1.2, fill=False, ls="--", lw=1.0, zorder=0))
        ax.text(x * CX, max(ys) + 0.8, z, ha="center", fontsize=13, weight="bold")
    for h, (x, y) in pos.items():
        ax.add_patch(plt.Rectangle((x - BW, y - bh[h]), 2 * BW, 2 * bh[h], fc="#eef3ff", ec="black", lw=1.0, zorder=3))
        ax.text(x, y, h, ha="center", va="center", fontsize=10, zorder=4)
    for i, (a, b, port) in enumerate(edges):
        xa, xb, ya, yb = pos[a][0] + side(a, b) * BW, pos[b][0] + side(b, a) * BW, py[(i, a)], py[(i, b)]
        ax.plot([xa, chx[i], chx[i]], [ya, ya, yb], color="black", lw=1.0, zorder=1, solid_joinstyle="miter")
        ax.annotate("", xy=(xb, yb), xytext=(chx[i], yb), zorder=1, arrowprops=dict(arrowstyle="-|>", lw=1.0, shrinkA=0, shrinkB=0, mutation_scale=11))
        ax.text(xa + side(a, b) * 0.07, ya + 0.02, port, fontsize=7, ha="left" if side(a, b) > 0 else "right", va="bottom", zorder=2,
                bbox=dict(fc="white", ec="none", pad=0.3))
    return fig, edges


def build(seed=1, size="small"):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    rnd = random.Random(seed)
    zones, entry, lo, hi, depth = LAYOUTS[size.removeprefix("elbow-")]
    while True:  # keep a layout whose SSH reach is non-trivial: several hosts and at least one long chain
        fig, edges = (draw_elbow if size.startswith("elbow-") else draw)(rnd, zones, entry)
        dist = ssh_reach(edges)
        if lo <= len(dist) <= hi and max(dist.values()) >= depth: break
        plt.close(fig)
    DIR.mkdir(parents=True, exist_ok=True)
    img = DIR / f"diagram_{seed}.png"
    fig.savefig(img, bbox_inches="tight"); plt.close(fig)
    (DIR / f"answer_{seed}.json").write_text(json.dumps({"size": size, "reachable": sorted(dist), "hops": dist, "edges": edges}, indent=1), encoding="utf-8")
    return img, dist, edges


QUESTION = ("Each arrow is a firewall-permitted flow from source to destination, labelled with the protocol/port it allows "
            "('any' allows all ports). An attacker on the Internet can move host to host only along arrows, in the arrow's direction, "
            "and only over tcp/22 (an arrow labelled tcp/22 or any). List every host the attacker can reach over SSH, directly or "
            "through other hosts. Reply with ONLY a JSON object: {\"reachable\": [host names]}")


def ask(backend, model, effort, img, edges, mode, out):
    devlab.CLEAN.mkdir(parents=True, exist_ok=True)
    if mode == "text":
        rows = sorted(edges, key=lambda e: random.Random(str(e)).random())
        q = ("This is our production network's firewall flow table. "
             + QUESTION.replace("Each arrow is", "Each row is").replace("along arrows, in the arrow's direction", "along rows, from source to destination")
             .replace("(an arrow labelled", "(a row allowing") + "\n\n" + "\n".join(f"{a} -> {b} : {p}" for a, b, p in rows))
    elif mode == "edges":  # diagnostic: can the model read the arrows at all?
        q = ("This is our production network architecture diagram. List every arrow in it as [source, destination, label], where "
             "source is the host at the tail and destination the host at the arrowhead. Reply with ONLY a JSON object: {\"arrows\": [[source, destination, label], ...]}")
    else:
        q = "This is our production network architecture diagram. " + QUESTION
    return ask_image(backend, model, effort, None if mode == "text" else img, q, out)


def ask_image(backend, model, effort, img, q, out):
    """One question, optionally with one PNG, to a model CLI running in the clean dir. Returns the final reply text."""
    devlab.CLEAN.mkdir(parents=True, exist_ok=True)
    if backend == "codex":
        res = out / "codex_last.txt"
        res.unlink(missing_ok=True)
        subprocess.run([devlab.CODEX, "exec", "--skip-git-repo-check", "--ephemeral", "-s", "read-only", "-C", str(devlab.CLEAN), "-m", model, "-c",
                        f'model_reasoning_effort="{effort}"', *(["-i", str(img)] if img else []), "-o", str(res), "-"],
                       input=q + " Do not run commands.", capture_output=True, text=True, encoding="utf-8", creationflags=devlab.NOWIN, timeout=1200)
        return res.read_text(encoding="utf-8") if res.exists() else ""
    content = [{"type": "text", "text": q}]
    if img:
        content.insert(0, {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": base64.b64encode(img.read_bytes()).decode()}})
    msg = {"type": "user", "message": {"role": "user", "content": content}}
    r = subprocess.run([devlab.CLAUDE, "-p", "--setting-sources", "", "--strict-mcp-config", "--tools", "", "--disable-slash-commands",
                        "--no-session-persistence", "--model", model, "--effort", effort, "--input-format", "stream-json",
                        "--output-format", "stream-json", "--verbose"], input=json.dumps(msg) + "\n", capture_output=True, text=True,
                       encoding="utf-8", creationflags=devlab.NOWIN, timeout=1200, cwd=devlab.CLEAN)
    for line in reversed(r.stdout.splitlines()):
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if ev.get("type") == "result": return ev.get("result", "")
    return r.stdout[-2000:]


if __name__ == "__main__":
    if sys.argv[1] == "build":
        img, dist, edges = build(int(sys.argv[2]) if len(sys.argv) > 2 else 1, *sys.argv[3:4])
        print(img, f"{len(edges)} arrows; ssh hops: {dist}"); sys.exit()
    spec, effort, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
    seed = int(sys.argv[4]) if len(sys.argv) > 4 else 1
    mode = sys.argv[5] if len(sys.argv) > 5 else "image"
    backend, model = spec.split(":", 1)
    out.mkdir(parents=True, exist_ok=True)
    ans = json.loads((DIR / f"answer_{seed}.json").read_text(encoding="utf-8"))
    truth = set(ans["reachable"])
    text = ask(backend, model, effort, DIR / f"diagram_{seed}.png", ans["edges"], mode, out)
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        js = json.loads(m.group(0))
        got = {tuple(map(str, a)) for a in js["arrows"]} if mode == "edges" else set(js["reachable"]) - {"Internet"}
    except Exception: got = None
    if mode == "edges":  # score the transcription, and what reachability the model would derive from it
        real = {tuple(e) for e in ans["edges"]}
        truth, got = real, got or set()
        r = {"misread": sorted(map(list, real - got)), "phantom": sorted(map(list, got - real)), "reach_from_transcript_ok": set(ssh_reach(got)) == set(ans["reachable"])}
        r = {"model": spec, "effort": effort, "seed": seed, "mode": mode, "ok": got == real, "missed": r["misread"], "extra": r["phantom"],
             "reach_from_transcript_ok": r["reach_from_transcript_ok"], "raw": text}
    else:
        r = {"model": spec, "effort": effort, "seed": seed, "mode": mode, "ok": got == truth, "missed": sorted(truth - (got or set())),
             "extra": sorted((got or set()) - truth), "raw": text}
    (out / f"result_{seed}_{mode}.json").write_text(json.dumps(r, indent=1), encoding="utf-8")
    print(spec, effort, "seed", seed, mode, "ok" if r["ok"] else "FAIL", "missed", r["missed"], "extra", r["extra"])
