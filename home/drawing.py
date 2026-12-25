"""Pictures for the documents, as plain SVG: the kit taken apart, the bent houses of the finite elements, and line charts. prove.py writes them.

They are for people who read the repository without running anything. The page (view.py) draws the same house with its own scripts.
"""
from html import escape
from math import cos, hypot, radians, sin

from . import shape

INK, SOFT_INK, GRID, CARD, EDGE, CRITICAL = "#191919", "#5f5f5f", "#e7e7e7", "#ffffff", "#e7e7e7", "#dc3c3d"
RAMP = ["#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]      # one hue, light to dark, as on the page
FIRST, SECOND = "#257de0", "#c2500f"            # the two lines of a chart, as on the page


def rgb(colour):
    return [int(colour[i:i + 2], 16) for i in (1, 3, 5)]


def mixed(a, b, share):
    return "#" + "".join(f"{round(x + (y - x) * share):02x}" for x, y in zip(rgb(a), rgb(b)))


def ramp(share):
    if share > 1.005:
        return CRITICAL
    x = max(0.0, min(1.0, share)) * (len(RAMP) - 1)
    k = min(len(RAMP) - 2, int(x))
    return mixed(RAMP[k], RAMP[k + 1], x - k)


def text(x, y, words, size=20, weight=400, colour=INK, anchor="start"):
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" fill="{colour}" text-anchor="{anchor}">{escape(words)}</text>'


def sheet(w, h, title, inside):
    """The whole picture on its own white card, so that it can be read on a dark page too."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:g} {h:g}" role="img" font-family="system-ui, -apple-system, Segoe UI, Roboto, sans-serif"><title>{escape(title)}</title>\n'
            f'<rect x=".5" y=".5" width="{w - 1:g}" height="{h - 1:g}" rx="12" fill="{CARD}" stroke="{EDGE}"/>\n' + "\n".join(inside) + "\n</svg>\n")


class View:
    """Looks at the house from outside a corner and above, without perspective; what lies further away is painted first."""
    def __init__(self, scale, across, down, turn=-52.0, tilt=26.0):
        a, e = radians(turn), radians(tilt)
        self.scale, self.across, self.down = scale, across, down
        self.right = [cos(a), 0.0, -sin(a)]
        self.toward = [sin(a) * cos(e), sin(e), cos(a) * cos(e)]                        # from the house to the eye
        self.up = [-sin(a) * sin(e), cos(e), -cos(a) * sin(e)]
        self.faces = []

    def spot(self, p):
        return [self.across + self.scale * sum(a * b for a, b in zip(p, self.right)), self.down - self.scale * sum(a * b for a, b in zip(p, self.up))]

    def depth(self, p):
        return sum(a * b for a, b in zip(p, self.toward))

    def face(self, corners, colour, line="", layer=0, both=False, sun=True):
        """A flat face, if it looks at the eye. both: whichever way it looks. layer: a higher one is painted later, whatever the depth."""
        u, v = [[q[i] - corners[0][i] for i in range(3)] for q in (corners[1], corners[2])]
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        long = hypot(*n) or 1.0
        facing = self.depth(n) / long
        if facing <= 1e-6 and not both:
            return
        if sun:                                                                         # the light comes from above and from the left
            light = max(0.0, (0.30 * -n[0] + 0.85 * n[1] + 0.42 * n[2]) / long * (1 if facing > 0 else -1))
            colour = mixed(mixed(colour, "#1f2933", 0.34), colour, min(1.0, 0.25 + light))
        middle = [sum(q[i] for q in corners) / len(corners) for i in range(3)]
        points = " ".join(f"{x:.1f},{y:.1f}" for x, y in map(self.spot, corners))
        self.faces.append((layer, self.depth(middle), f'<polygon points="{points}" fill="{colour}"' + (f' stroke="{line}"' if line else "") + "/>"))

    def stick(self, a, b, colour, width, layer=0, nearer=0.0):
        (x, y), (p, q) = self.spot(a), self.spot(b)
        self.faces.append((layer, (self.depth(a) + self.depth(b)) / 2 + nearer, f'<path d="M{x:.1f} {y:.1f}L{p:.1f} {q:.1f}" stroke="{colour}" stroke-width="{width:g}"/>'))

    def painted(self, line="#ffffff", width=0.6):
        return [f'<g stroke="{line}" stroke-width="{width:g}" stroke-linejoin="round" stroke-linecap="round" fill="none">', *[f[2] for f in sorted(self.faces, key=lambda f: f[:2])], "</g>"]


# ---- the kit, taken apart

LIFTS = {1: 0.0, 2: 0.0, 3: 0.75, 4: 1.75, 5: 3.05, 6: 4.15}            # m that the parts of each step of building are lifted
HIDDEN = ("Steel angle", "Steel edge", "Service hatch", "Ridge stud", "Skirting with sockets", "Floor boards", "Fan", "Smoke alarm", "Fire extinguisher", "Power cable", "Water pipe", "Drain", "Air conditioner", "Plate between end wall panels", "Plate over a rod")


def apart(kit, design, world, facts):
    """The kit in layers, from its ground screws to its roof. facts: [title, line under it] for the layers from the top down, and two words for the head."""
    w, h = 1200, 1040
    view = View(74, 48, 731)
    colour = lambda look: shape.colour(look, design)
    for p in shape.parts(design, world):
        if p["view"] or p["only"] == "coast" or p["name"] in HIDDEN or p["stage"] == 0:
            continue
        stage = 4 if p["stage"] == 8 else p["stage"]
        if p["name"] == "Upright rod":                          # drawn from the base to the lifted roof: that is what they do
            for x, z, low, high, r in p["pieces"]:
                near = view.depth([x, 0, z]) > view.depth([kit.W / 2, 0, kit.L / 2])
                view.stick([x, low, z], [x, high + LIFTS[6], z], "#3b444e" if near else "#a9b0b7", 2.2 if near else 1.4, layer=60 if near else 5)
            continue
        for piece in p["pieces"]:
            for at in p["at"]:
                lifted = [at[0], at[1] + LIFTS[stage], at[2]]
                for face in shape.faces(piece, lifted):
                    view.face(face, colour(p["look"]), layer=stage * 10 + (1 if p["stage"] == 8 else 0) if p["stage"] != 8 else 40)
    out = [text(40, 58, facts["title"], 34, 700), text(40, 92, facts["about"], 21, 400, SOFT_INK), *view.painted("#8b939c", 0.7)]
    for y, (title, about) in zip((268, 392, 516, 700, 806, 912), facts["layers"]):
        out += [text(792, y, title, 24, 650), *[text(792, y + 28 + 26 * i, line, 20, 400, SOFT_INK) for i, line in enumerate(about.split("\n"))]]
    out.append('<path d="M774 894v70" stroke="#3b444e" stroke-width="2.2"/>')            # the last one is about the rods
    return sheet(w, h, facts["title"] + ". " + "; ".join(f"{title}: {about}" for title, about in facts["layers"]).replace("\n", " "), out)


# ---- the bent houses

def bent(kit, shots):
    """The solved houses side by side, each place in the colour of its share of strength. shots: [{title, about, bent, times, wind}]."""
    each, h = 396, 446
    w, out = each * len(shots) + 12, []
    for n, shot in enumerate(shots):
        left = 6 + each * n
        view, W, L = View(34.5, left + 22, 278), kit.W, kit.L
        for name, corners, normal, half, skin, core in shot["bent"]["panels"]:
            middle = [sum(q[i] for q in corners) / 4 for i in range(3)]
            if name in ("Floor panel", "Roof panel"):
                out_there = [0, 1, 0]                           # the floor's upper side shows through the windows
            elif abs(normal[0]) > 0.5:
                out_there = [1 if middle[0] > W / 2 else -1, 0, 0]
            else:
                out_there = [0, 0, 1 if middle[2] > L / 2 else -1]
            if view.depth(out_there) <= 0:
                continue
            way = 1 if sum(a * b for a, b in zip(normal, out_there)) > 0 else -1
            view.face([[q[i] + way * half * normal[i] for i in range(3)] for q in corners], ramp(max(skin, core)), both=True, sun=False)
        for name, a, b, half, share in shot["bent"]["sticks"]:
            near = view.depth([(a[i] + b[i]) / 2 for i in range(3)]) - view.depth([W / 2, (a[1] + b[1]) / 2, L / 2])
            if name in ("Upright rods", "Base tubes", "Tubes under the end walls") and near > 0 or name == "Ground screws, bent" and a[1] > -0.4:
                view.stick(a, b, ramp(share), max(1.6, 2 * half * view.scale), nearer=3.0 if name != "Ground screws, bent" else -3.0)
        out += [*view.painted("#ffffff", 0.35), text(left + 22, 42, shot["title"], 19, 650), text(left + 22, 66, shot["about"], 15, 400, SOFT_INK)]
        if shot["wind"]:                                        # it blows across the house, along x
            tip, tail, a, b = [view.spot([x, 0.1, z]) for x, z in ((-1.3, 2.6), (-3.9, 2.6), (-1.95, 2.3), (-1.95, 2.9))]
            path = lambda *spots: "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in spots)
            out += [f'<path d="{path(tail, tip)}{path(a, tip, b)}" fill="none" stroke="{SOFT_INK}" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>', text(tail[0] + 8, tail[1] + 14, "wind", 15, 400, SOFT_INK)]
    x, y, long = 28, h - 46, 300
    out.append(text(x, y - 10, "Share of its strength that each place uses, load and safety factors included", 15, 400, SOFT_INK))
    for i in range(60):
        out.append(f'<rect x="{x + long * i / 60:.1f}" y="{y}" width="{long / 60 + 0.6:.1f}" height="12" fill="{ramp((i + 0.5) / 60)}"/>')
    out += [text(x, y + 30, "0", 14, 400, SOFT_INK), text(x + long, y + 30, "1", 14, 400, SOFT_INK, "middle"), f'<rect x="{x + long + 14}" y="{y}" width="30" height="12" rx="2" fill="{CRITICAL}"/>',
            text(x + long + 52, y + 11, "more than 1: too much", 14, 400, SOFT_INK)]
    return sheet(w, h, "The house of finite elements under " + ", ".join(shot["title"].lower() for shot in shots), out)


# ---- line charts

def nice(most):
    """A round step for four to six grid lines up to `most`."""
    for step in (0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50):
        if most / step <= 6:
            return step
    return most / 5


def lines(title, about, chart, named=(), low=0.0, tall=360):
    """chart: {x, y, lines: [{name, points: [[x, y, name]]}]} as in answers.py. named: the points that get their name written beside them, [line, point, words, side]."""
    w, h, left, right, top, bottom = 760, tall, 74, 726, 112, tall - 62
    xs, ys = [p[0] for l in chart["lines"] for p in l["points"]], [p[1] for l in chart["lines"] for p in l["points"]]
    most_x, step_x, step_y = max(xs), nice(max(xs)), nice(max(ys) - low)
    most_y = low + step_y * -(-(max(ys) - low) // step_y)
    X, Y = lambda v: left + (right - left) * v / most_x, lambda v: bottom - (bottom - top) * (v - low) / (most_y - low)
    out = [text(24, 38, title, 19, 650), text(24, 62, about, 15, 400, SOFT_INK)]
    for i in range(round((most_y - low) / step_y) + 1):
        v = low + step_y * i
        out += [f'<path d="M{left} {Y(v):.1f}H{right}" stroke="{GRID}"/>', text(left - 10, Y(v) + 5, f"{v:g}", 14, 400, SOFT_INK, "end")]
    for i in range(int(most_x / step_x + 1e-9) + 1):
        out.append(text(X(step_x * i), bottom + 22, f"{step_x * i:g}", 14, 400, SOFT_INK, "middle"))
    out += [text(right, bottom + 44, chart["x"], 14, 400, SOFT_INK, "end"), text(24, top - 14, chart["y"], 14, 400, SOFT_INK)]
    for line, colour in zip(chart["lines"], (FIRST, SECOND)):
        out.append(f'<path d="M{"L".join(f"{X(p[0]):.1f} {Y(p[1]):.1f}" for p in line["points"])}" fill="none" stroke="{colour}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>')
        if len(line["points"]) < 40 and len(chart["lines"]) == 1:
            out += [f'<circle cx="{X(p[0]):.1f}" cy="{Y(p[1]):.1f}" r="4" fill="{colour}" stroke="{CARD}" stroke-width="2"/>' for p in line["points"]]
    for n, i, words, (dx, dy, anchor) in named:
        p = chart["lines"][n]["points"][i]
        out.append(text(X(p[0]) + dx, Y(p[1]) + dy, words, 15, 600 if len(chart["lines"]) > 1 else 400, INK, anchor).replace("<text ", f'<text paint-order="stroke" stroke="{CARD}" stroke-width="6" stroke-linejoin="round" '))
    return sheet(w, h, title + ". " + about, out)
