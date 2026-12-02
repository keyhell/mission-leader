"""Generate the animated mission-leader diagram as one self-contained SVG.

Usage: python3 assets/make-diagram.py assets/modes.svg
Edit the layout, routes, or labels here and rerun; do not edit the SVG by hand.
"""
import math
import sys

W, H = 940, 780
NH = 46          # node height
STEP = 62        # vertical distance between node centres
SPEED = 150      # token speed, px per second
DWELL = 0.7      # seconds the token rests on a node
END_DWELL = 1.6  # rest at the last node before restarting

COLORS = {
    "leader": ("#1d4ed8", "#1e3a8a", "#ffffff", 1.5, None),
    "leaderdoer": ("#16a34a", "#1d4ed8", "#ffffff", 4, None),
    "doer": ("#16a34a", "#14532d", "#ffffff", 1.5, None),
    "reviewer": ("#f59e0b", "#b45309", "#111111", 1.5, None),
    "adversary": ("#991b1b", "#450a0a", "#ffffff", 1.5, None),
    "person": ("#7c3aed", "#4c1d95", "#ffffff", 1.5, None),
    "infra": ("#1f2937", "#9ca3af", "#ffffff", 2, None),
    "optional": ("#f59e0b", "#6b7280", "#111111", 2, "5 4"),
    "optadv": ("#991b1b", "#6b7280", "#ffffff", 2, "5 4"),
}

nodes = {}   # id -> dict(x, y, w, cls, title, sub, pill)


def node(nid, x, y, w, cls, title, sub="", pill=False):
    nodes[nid] = dict(x=x, y=y, w=w, cls=cls, title=title, sub=sub, pill=pill)


# ---- layout -------------------------------------------------------------
# Mode 1: one row, top left
P1Y = 20
m1y = P1Y + 78
node("P1", 95, m1y, 120, "person", "Person", "task", pill=True)
node("L1", 235, m1y, 120, "leaderdoer", "Leader", "does the work")
node("R1", 375, m1y, 120, "infra", "Result", pill=True)

# Mode 2: below mode 1, left column
P2Y = 150
x2, ys = 205, P2Y + 75
for i, (nid, cls, t, s, pill) in enumerate([
    ("P2", "person", "Person", "task + start questions", True),
    ("L2", "leader", "Leader", "reads lessons, decides, staffs", False),
    ("D2", "doer", "Doer", "leader or stronger model", False),
    ("V2", "reviewer", "Reviewer", "fresh context", False),
    ("R2", "infra", "Report page", "+ lesson line", True),
    ("S2", "person", "Person sign-off", "if the result drives a decision", True),
]):
    node(nid, x2, ys + i * STEP, 210, cls, t, s, pill)
node("O2", 382, nodes["V2"]["y"], 116, "optional", "Reviewer", "other model family")

# Mode 3: right column
P3Y = 20
x3, ys3 = 692, P3Y + 75
for i, (nid, cls, t, s, pill) in enumerate([
    ("P3", "person", "Person", "task + start questions", True),
    ("L3", "leader", "Leader", "reads lessons, routes, applies rules", False),
    ("PL", "doer", "Planner", "subtasks ranked by impact", False),
    ("VP", "reviewer", "Reviewer", "plan", False),
    ("EX", "doer", "Executors", "one per subtask", False),
    ("VE", "reviewer", "Reviewers", "every step", False),
    ("LOG", "infra", "Log", "results, verdicts, dependencies", False),
    ("W", "doer", "Writer", "final report", False),
    ("VF", "reviewer", "Reviewers + adversary", "final report", False),
    ("R3", "infra", "Report page", "+ lesson line", True),
    ("S3", "person", "Person sign-off", "if the result drives a decision", True),
]):
    node(nid, x3, ys3 + i * STEP, 210, cls, t, s, pill)
node("A3", 865, nodes["VE"]["y"], 106, "optadv", "Adversary", "key steps")

panels = [
    (20, P1Y, 430, 122, "Mode 1 · Answer directly"),
    (20, P2Y, 430, 440, "Mode 2 · Work and review"),
    (470, P3Y, 450, 740, "Mode 3 · Mission loop"),
]

# straight edges: (from, to, dashed)
straight = [("P1", "L1", False), ("L1", "R1", False)]
for seq, dashed_last in ((["P2", "L2", "D2", "V2", "R2", "S2"], True),
                         (["P3", "L3", "PL", "VP", "EX", "VE", "LOG", "W", "VF", "R3", "S3"], True)):
    for a, b in zip(seq, seq[1:]):
        straight.append((a, b, dashed_last and b.startswith("S")))
links = [("V2", "O2"), ("VE", "A3")]               # dashed, no arrow
# loops on the left side: (from, to, bulge, label, label inside the loop)
loops = [("V2", "D2", 34, "redo", False), ("L2", "P2", 34, "escalate", False),
         ("VE", "EX", 34, "redo", True), ("LOG", "EX", 80, "reopen", False), ("L3", "P3", 34, "escalate", False)]

# token routes; "~" marks a move along the loop between the two nodes
routes = {
    "m1": ["P1", "L1", "R1"],
    "m2": ["P2", "L2", "D2", "V2", "~D2", "V2", "R2", "S2"],
    "m3": ["P3", "L3", "PL", "VP", "EX", "VE", "~EX", "VE", "LOG", "~EX", "VE", "LOG",
           "W", "VF", "R3", "S3"],
}
companions = {"V2": ["O2"], "VE": ["A3"]}   # side nodes that light up with a node


# ---- geometry helpers ----------------------------------------------------
def left(n, dy=0):
    return (nodes[n]["x"] - nodes[n]["w"] / 2, nodes[n]["y"] + dy)


def loop_curve(a, b, bulge):
    """Cubic Bezier from the left side of a to the left side of b."""
    p0, p3 = left(a, -6 if nodes[a]["y"] > nodes[b]["y"] else 6), left(b, 6 if nodes[a]["y"] > nodes[b]["y"] else -6)
    p1 = (p0[0] - bulge * 1.33, p0[1])
    p2 = (p3[0] - bulge * 1.33, p3[1])
    return p0, p1, p2, p3


def bez(p, t):
    p0, p1, p2, p3 = p
    u = 1 - t
    return tuple(u**3 * p0[i] + 3 * u * u * t * p1[i] + 3 * u * t * t * p2[i] + t**3 * p3[i] for i in range(2))


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


# ---- token timelines -------------------------------------------------------
def build_route(route):
    """Return (points [(t, x, y)], visits [(node, t_in, t_out)], total)."""
    pts, visits = [], []
    t = 0.0
    cur = route[0]
    c = (nodes[cur]["x"], nodes[cur]["y"])
    pts.append((t, *c))
    t += DWELL
    visits.append((cur, 0.0, t))
    pts.append((t, *c))
    for step in route[1:]:
        nxt = step.lstrip("~")
        if step.startswith("~"):
            loop = next(l for l in loops if l[0] == cur and l[1] == nxt)
            curve = loop_curve(cur, nxt, loop[2])
            path = [c, curve[0]] + [bez(curve, k / 16) for k in range(1, 17)] + [(nodes[nxt]["x"], nodes[nxt]["y"])]
        else:
            path = [c, (nodes[nxt]["x"], nodes[nxt]["y"])]
        for p, q in zip(path, path[1:]):
            t += math.dist(p, q) / SPEED
            pts.append((t, *q))
        c = path[-1]
        cur = nxt
        dwell = END_DWELL if step is route[-1] else DWELL
        visits.append((cur, t, t + dwell))
        t += dwell
        pts.append((t, *c))
    return pts, visits, t


def pct(t, total):
    return f"{100 * t / total:.3f}%"


css_anims = []
token_svg = []
highlights = {}   # node -> list of (anim name)
for key, route in routes.items():
    pts, visits, total = build_route(route)
    # token movement + fade
    frames = []
    for t, x, y in pts:
        frames.append(f"{pct(t, total)}{{transform:translate({x:.1f}px,{y:.1f}px)}}")
    css_anims.append(f"@keyframes mv-{key}{{{''.join(frames)}}}")
    r = 0.12   # fade time
    kf = ["0%{opacity:0}"]
    for n, a, b in visits:
        if a > 0:
            kf.append(f"{pct(max(a - r, 0), total)}{{opacity:1}}")
        kf.append(f"{pct(min(a + r, b), total)}{{opacity:0}}")
        if b < total - 0.01:
            kf.append(f"{pct(max(b - r, a + r), total)}{{opacity:0}}")
            kf.append(f"{pct(b, total)}{{opacity:1}}")
    kf.append("100%{opacity:0}")
    css_anims.append(f"@keyframes fd-{key}{{{''.join(kf)}}}")
    css_anims.append(f".tk-{key}{{animation:mv-{key} {total:.2f}s linear infinite}}")
    css_anims.append(f".tk-{key} circle{{animation:fd-{key} {total:.2f}s linear infinite}}")
    token_svg.append(f'<g class="tk tk-{key}"><circle r="15" class="halo"/><circle r="7" class="dot"/></g>')
    # node highlights: one keyframe set per node per route
    per_node = {}
    for n, a, b in visits:
        for m in [n] + companions.get(n, []):
            per_node.setdefault(m, []).append((a, b))
    for n, wins in per_node.items():
        e = 0.12
        kf = ["0%{opacity:0}"]
        for a, b in wins:
            kf.append(f"{pct(max(a - e, 0.001), total)}{{opacity:0}}")
            kf.append(f"{pct(a + 0.02, total)}{{opacity:1}}")
            kf.append(f"{pct(b, total)}{{opacity:1}}")
            kf.append(f"{pct(min(b + e, total - 0.001), total)}{{opacity:0}}")
        kf.append("100%{opacity:0}")
        name = f"hl-{key}-{n}"
        css_anims.append(f"@keyframes {name}{{{''.join(kf)}}}")
        css_anims.append(f".{name}{{animation:{name} {total:.2f}s linear infinite}}")
        highlights[n] = name

# ---- SVG -------------------------------------------------------------------
out = []
out.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
           'role="img" aria-labelledby="ttl dsc" font-family="-apple-system,BlinkMacSystemFont,\'Segoe UI\',Helvetica,Arial,sans-serif">')
out.append('<title id="ttl">mission-leader: three modes</title>')
out.append('<desc id="dsc">Mode 1: the leader does the work itself. Mode 2: a doer does the work and an '
           'independent reviewer checks it, sending it back for a redo when needed. Mode 3: a planner, executors, '
           'reviewers and a writer run the mission; results go to a shared log, and wrong earlier results are reopened. '
           'An animated dot follows one run through each mode.</desc>')
style = """
:root{--bg:#ffffff;--panel:#f6f8fa;--border:#d0d7de;--text:#1f2328;--muted:#57606a;--edge:#6e7781;--tok:#ec4899}
@media (prefers-color-scheme:dark){:root{--bg:#0d1117;--panel:#161b22;--border:#30363d;--text:#e6edf3;--muted:#8b949e;--edge:#8b949e;--tok:#f472b6}}
.bg{fill:var(--bg)}
.panel{fill:var(--panel);stroke:var(--border);stroke-width:1}
.ptitle{fill:var(--text);font-size:14px;font-weight:600}
.edge{stroke:var(--edge);stroke-width:1.6;fill:none}
.dash{stroke-dasharray:5 4}
.ants{stroke-dasharray:5 4;animation:ants 1.2s linear infinite}
@keyframes ants{to{stroke-dashoffset:-18}}
.lbl{fill:var(--muted);font-size:11px;font-style:italic}
.ah{fill:var(--edge)}
.nt{font-size:13px;font-weight:600}
.ns{font-size:10.5px}
.hl{fill:none;stroke:var(--tok);stroke-width:3;opacity:0}
.halo{fill:var(--tok);opacity:.25}
.dot{fill:var(--tok);stroke:var(--bg);stroke-width:2}
.leg{fill:var(--text);font-size:11.5px}
.legh{fill:var(--text);font-size:12px;font-weight:600}
@media (prefers-reduced-motion:reduce){.tk{display:none}.ants,.hl{animation:none!important}}
"""
out.append("<style>" + style + "\n" + "\n".join(css_anims) + "</style>")
out.append('<defs><marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
           'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" class="ah"/></marker></defs>')
out.append(f'<rect class="bg" width="{W}" height="{H}" rx="10"/>')
for x, y, w, h, t in panels:
    out.append(f'<rect class="panel" x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/>')
    out.append(f'<text class="ptitle" x="{x + 16}" y="{y + 26}">{esc(t)}</text>')

# edges
for a, b, dashed in straight:
    na, nb = nodes[a], nodes[b]
    if abs(na["y"] - nb["y"]) < 1:   # horizontal
        x1, x2 = na["x"] + na["w"] / 2, nb["x"] - nb["w"] / 2 - 2
        out.append(f'<path class="edge{" dash" if dashed else ""}" d="M{x1},{na["y"]} H{x2}" marker-end="url(#arr)"/>')
    else:
        y1, y2 = na["y"] + NH / 2, nb["y"] - NH / 2 - 2
        out.append(f'<path class="edge{" ants" if dashed else ""}" d="M{na["x"]},{y1} V{y2}" marker-end="url(#arr)"/>')
for a, b in links:
    na, nb = nodes[a], nodes[b]
    out.append(f'<path class="edge dash" d="M{na["x"] + na["w"] / 2},{na["y"]} H{nb["x"] - nb["w"] / 2}"/>')
for a, b, bulge, label, inside in loops:
    p0, p1, p2, p3 = loop_curve(a, b, bulge)
    end = (p3[0] - 2, p3[1])
    out.append(f'<path class="edge ants" d="M{p0[0]},{p0[1]} C{p1[0]},{p1[1]} {p2[0]},{p2[1]} {end[0]},{end[1]}" marker-end="url(#arr)"/>')
    mid = bez((p0, p1, p2, p3), 0.5)
    ly = mid[1] + 4
    lx_ = mid[0] + 4 if inside else mid[0] - 4
    out.append(f'<text class="lbl" x="{lx_:.1f}" y="{ly:.1f}" text-anchor="{"start" if inside else "end"}">{label}</text>')

# nodes
for nid, n in nodes.items():
    fill, stroke, txt, sw, da = COLORS[n["cls"]]
    x0, y0 = n["x"] - n["w"] / 2, n["y"] - NH / 2
    rx = NH / 2 if n["pill"] else 8
    dash = f' stroke-dasharray="{da}"' if da else ""
    out.append(f'<rect x="{x0}" y="{y0}" width="{n["w"]}" height="{NH}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{dash}/>')
    if nid in highlights:
        out.append(f'<rect class="hl {highlights[nid]}" x="{x0 - 4}" y="{y0 - 4}" width="{n["w"] + 8}" height="{NH + 8}" rx="{rx + 4}"/>')
    if n["sub"]:
        out.append(f'<text x="{n["x"]}" y="{n["y"] - 3}" text-anchor="middle" fill="{txt}" class="nt">{esc(n["title"])}</text>')
        out.append(f'<text x="{n["x"]}" y="{n["y"] + 13}" text-anchor="middle" fill="{txt}" class="ns">{esc(n["sub"])}</text>')
    else:
        out.append(f'<text x="{n["x"]}" y="{n["y"] + 5}" text-anchor="middle" fill="{txt}" class="nt">{esc(n["title"])}</text>')

# legend, bottom left
lx, ly = 20, 608
out.append(f'<rect class="panel" x="{lx}" y="{ly}" width="430" height="152" rx="10"/>')
out.append(f'<text class="legh" x="{lx + 16}" y="{ly + 24}">Legend</text>')
items = [("leader", "Leader: decides and routes"), ("doer", "Doer"),
         ("reviewer", "Reviewer"), ("adversary", "Adversary"),
         ("person", "Person"), ("infra", "Result, report, shared log"),
         ("optional", "Dashed box: optional")]
for i, (cls, label) in enumerate(items):
    fill, stroke, _, sw, da = COLORS[cls]
    cx = lx + 16 + (i % 2) * 205
    cy = ly + 40 + (i // 2) * 22
    dash = f' stroke-dasharray="3 2"' if da else ""
    out.append(f'<rect x="{cx}" y="{cy}" width="22" height="14" rx="3" fill="{fill}" stroke="{stroke}" stroke-width="1.5"{dash}/>')
    out.append(f'<text class="leg" x="{cx + 30}" y="{cy + 11}">{esc(label)}</text>')
cx, cy = lx + 16 + 205, ly + 40 + 3 * 22
out.append(f'<path class="edge ants" d="M{cx},{cy + 7} H{cx + 22}"/>')
out.append(f'<text class="leg" x="{cx + 30}" y="{cy + 11}">Sent back, or only if needed</text>')
cy += 22
out.append(f'<circle cx="{lx + 27}" cy="{cy + 7}" r="6" class="dot"/>')
out.append(f'<text class="leg" x="{lx + 46}" y="{cy + 11}">One run through each mode, with a redo and a reopened result</text>')

out.extend(token_svg)
out.append("</svg>")
open(sys.argv[1], "w").write("\n".join(out) + "\n")
print("routes (s):", {k: round(build_route(r)[2], 1) for k, r in routes.items()})
