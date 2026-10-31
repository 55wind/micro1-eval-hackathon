"""Task definitions. `python tasks.py` (re)builds tasks/<id>/diagram.png and tasks/<id>/task.json deterministically.

Every task gives the model one network diagram (PNG) and one security-review question with a single defensible answer,
computed from the flows that were drawn. Tasks with a set answer also carry a text control: the same flows as a table,
which separates "cannot read the diagram" from "cannot reason about the graph".
"""
import json, pathlib, random, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import diagrams

HERE = pathlib.Path(__file__).resolve().parent
RULES = ("Each arrow is a firewall-permitted flow from the host at its tail (source) to the host at its arrowhead (destination), "
         "labelled with the protocol/port it allows ('any' allows all ports).")
SSH = ("An attacker on the Internet can move host to host only along arrows, in the arrow's direction, and only over tcp/22 "
       "(an arrow labelled tcp/22 or any). List every host the attacker can reach over SSH, directly or through other hosts. "
       "Reply with ONLY a JSON object: {\"hosts\": [host names]}")
TASKS = [  # id, title, layout, seed, kind
    ("T01", "Small DMZ diagram: SSH exposure from the Internet", "small", 11, "ssh"),
    ("T02", "55-flow diagram: SSH exposure from the Internet", "large", 115, "ssh"),
    ("T03", "78-flow enterprise diagram: SSH exposure from the Internet", "xl", 213, "ssh"),
    ("T04", "78-flow enterprise diagram: convert to a firewall rule table", "xl", 211, "rules"),
    ("T05", "draw.io-style diagram: SSH exposure from the Internet", "elbow-small", 302, "ssh"),
    ("T06", "draw.io-style diagram: convert to a firewall rule table", "elbow-small", 303, "rules"),
    ("T07", "draw.io-style diagram: blast radius of a compromised host", "elbow-small", 304, "blast"),
    ("T08", "78-flow enterprise diagram: who can reach the HSM over SSH", "xl", 214, "reverse"),
]


def question(kind, edges):
    """Prompt text (without the diagram) and the answer for one task."""
    if kind == "ssh":
        return f"{RULES} {SSH}", sorted(diagrams.ssh_reach(edges))
    if kind == "rules":
        return (f"{RULES} We are replacing the diagram with a firewall rule table. Convert it: one rule per arrow, as "
                "[source, destination, label], with host names and labels exactly as written in the diagram. Reply with ONLY a JSON "
                "object: {\"rules\": [[source, destination, label], ...]}"), sorted(map(list, edges))
    if kind == "blast":  # the app-tier host whose compromise reaches the most hosts over any allowed flow
        app = [a for a, b, _ in edges if a.split("-")[0] in ("api", "web", "worker", "ci")]
        host = max(sorted(set(app)), key=lambda h: len(diagrams.ssh_reach(edges, h, None)))
        return (f"{RULES} The host {host} has been compromised. The attacker can use any allowed flow, whatever its port, and "
                f"can keep moving from every host they reach. List every host the attacker can reach from {host}, directly or "
                "through other hosts. Reply with ONLY a JSON object: {\"hosts\": [host names]}"), sorted(diagrams.ssh_reach(edges, host, None))
    if kind == "reverse":
        hosts = sorted({h for e in edges for h in e[:2]} - {"Internet", "hsm"})
        return (f"{RULES} Our HSM (host hsm) must only be reachable over SSH from a small set of hosts. Moving only along arrows, "
                "in their direction, and only over tcp/22 (an arrow labelled tcp/22 or any), from which hosts can someone reach hsm, "
                "directly or through other hosts? Leave out the Internet node. Reply with ONLY a JSON object: {\"hosts\": [host names]}"), \
            [h for h in hosts if "hsm" in diagrams.ssh_reach(edges, h)]
    raise ValueError(kind)


def table(edges, seed):
    rows = sorted(edges, key=lambda e: random.Random(f"{seed}{e}").random())
    return "\n".join(f"{a} -> {b} : {p}" for a, b, p in rows)


def build():
    for tid, title, layout, seed, kind in TASKS:
        d = HERE / "tasks" / tid
        d.mkdir(parents=True, exist_ok=True)
        edges = diagrams.render(layout, seed, d / "diagram.png")
        prompt, answer = question(kind, edges)
        t = {"id": tid, "title": title, "layout": layout, "seed": seed, "kind": kind, "image": "diagram.png",
             "prompt": "This is our production network architecture diagram. " + prompt, "answer": answer, "flows": [list(e) for e in edges]}
        if kind != "rules":  # the control: same flows, no picture
            t["control_prompt"] = ("This is our production network's firewall flow table; each row is source -> destination : label. "
                                   + prompt.replace("Each arrow is", "Each row is").replace("at its tail (source)", "on the left (source)")
                                   .replace("at its arrowhead (destination)", "on the right (destination)").replace("labelled with", "with")
                                   + "\n\n" + table(edges, seed))
        (d / "task.json").write_text(json.dumps(t, indent=1), encoding="utf-8")
        print(tid, layout, seed, kind, f"{len(edges)} flows, answer size {len(answer)}")


if __name__ == "__main__":
    build()
