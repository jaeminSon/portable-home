"""The whole house in finite elements: every panel, tube, rod, pin, contact and ground screw, under storm, snow, a crowd and an earthquake.

It checks the hand formulas of stays_put.py from the other side: here nobody decides beforehand which way a load goes. Panels
stand apart from each other, as in the house. A tongue in its groove keeps two panels in one plane; but nothing keeps them from
sliding along each other unless a lock, a pin or a rail does. Contacts open, and rods do not push.

x across the house, y up, z along it, as in shape.py. python3 prove.py writes the results to docs/proof.md.
"""
from math import ceil, hypot, pi, sqrt

from .catalog import CATALOG
from .fem import Structure, section
from .kit import STRIP
from .stays_put import BOTH_SIDES, G, GLASS_FIBRE, HOLDING_DOWN, INSIDE_BROKEN, LOCK_KN, ON_DEAD, ON_LIVE, ON_WIND, SAFETY, SNUG, STEEL_TUBE, Strength, bolt_in_skins, gust_pressure

ACROSS = [0, 0.5, 1]                    # lines across a panel's width
QUARTERS = [0.25, 0.5, 0.25]            # the share of its width each of the three stands for
UP_A_WALL = [0, 0.1, 0.35, 0.65, 0.9, 1]        # and up a wall panel: close together at its ends, where the shear is
HARD, FIRM, SOFT = 2e5, 2e4, 4e3        # kN/m of a metre of joint: steel on steel; rivets or hard foam; soft foam
SLIP = 1.0                              # the same for two panels that slide along their tongue and groove: nothing, in fact
PIN = 5e3                               # kN/m of a 12 mm pin in a plate of 1.5 mm, with the play in its hole
LOOSE = 10.0                            # kN/m: so little that it carries nothing, but a plate that nothing presses does not float away
LEG = 2e3                               # kN/m of the folded plate over a rod, where its legs keep it upright
LOCK = 1500.0                           # kN/m of one cam lock in hard foam
OUT = 0.02                              # m: the rods stand this far outside the wall
SCREW_UP, GROUND = 3000.0, 1e6          # kN/m of a ground screw, up and down; and of the ground that holds it upright
OUTWARD = {"left": [-1.0, 0.0, 0.0], "right": [1.0, 0.0, 0.0], "near": [0.0, 0.0, -1.0], "far": [0.0, 0.0, 1.0]}
TUBES = {"ground screw": "Ground screws, bent", "base tube": "Base tubes", "middle beam": "Middle beam", "eaves rail": "Eaves rail", "tube under an end wall": "Tubes under the end walls",
         "edge channel": "Steel over the panels' edges", "wall angle": "Angles at the walls' heads and feet", "frame": "Glass-fibre frames round the openings"}


def lines(cuts):
    """Places in order, each once."""
    out = []
    for v in sorted(cuts):
        if not out or v - out[-1] > 0.004:
            out.append(v)
    return out


def filled(cuts, widest):
    """The same with more places between those that lie further apart than `widest`."""
    out = [cuts[0]]
    for i in range(1, len(cuts)):
        parts = ceil((cuts[i] - cuts[i - 1]) / widest - 1e-6)
        for j in range(parts):
            out.append(cuts[i - 1] + (cuts[i] - cuts[i - 1]) * (j + 1) / parts)
    return out


def nearest(places, value):
    return min(range(len(places)), key=lambda i: abs(places[i] - value))


def halves(places):
    """The length each place stands for: half the way to its neighbours."""
    last = len(places) - 1
    return [(places[min(i + 1, last)] - places[max(i - 1, 0)]) / 2 for i in range(last + 1)]


LOADS = ("storm", "storm, windows whole", "storm along the house", "snow", "snow on one side", "crowd", "earthquake across", "earthquake along")         # the names of House.cases()


class House:
    def __init__(self, kit, world, site="inland", change=None):
        """change: a function that may alter the finished model before it is solved, such as without() below."""
        k = kit
        self.k, self.world, self.site, self.f = kit, world, site, Structure()
        self.strength = Strength(kit, world)
        self.foam = self.strength.foam
        self.steep = sqrt(1 + k.fall ** 2)
        base, tube = k.design["house"]["clearance"], k.beam_wide
        self.y_tube, self.y_floor = base + tube / 2, base + tube + k.floor_T / 2
        self.y_foot = base + tube + k.floor_T + STRIP
        self.y_head = self.y_foot + k.H
        self.y_eaves = self.y_head + STRIP                              # the roof's underside at the long walls
        self.rows = lines([*k.seams, *[(k.seams[i] + k.seams[i + 1]) / 2 for i in range(k.rows)]])          # the edges and the middle of every floor and roof panel
        self.seams = k.seams
        self.wall_joints = {}
        for wall in OUTWARD:
            parts = [p for p in k.layout() if p["wall"] == wall]
            self.wall_joints[wall] = lines([*[p["start"] for p in parts], parts[-1]["start"] + parts[-1]["width"]])
        met = [u for v in self.wall_joints["near"] for u in (v, k.W - v) if 0.15 * k.B < u < 0.85 * k.B] if k.straight else []        # an odd width does not divide both halves alike
        self.net = filled(lines([0, 0.1 * k.B, 0.9 * k.B, k.B, *met]), 0.3 * k.B)       # lines along a floor or roof panel, from its outer end
        self.panels, self.watched, self.pins = [], [], []               # watched: joints and what they may carry
        self.base_tubes()
        self.floor()
        self.walls()
        self.roof()
        self.ridge()
        self.rods = []
        if k.pinned:
            self.plates_and_rods()
        else:
            self.rails_and_rods()
        self.diagonal_rods()
        if change:
            change(self)
        self.f.factor()

    def without(self, springs):
        """Takes joints out of the model, by the numbers of their springs. A trace stays, so that what they held does not float away."""
        for n in springs:
            s = self.f.springs[n]
            s["k"], s["only"], s["tight"] = 1e-3, "", 0.0

    # ---- pieces
    def plate(self, role, name, corner, u, v, us, vs, hole=None):
        """A panel's net: from `corner` along u and v, at the places us and vs. hole: from, to, bottom, top of an opening in it."""
        f, k = self.f, self.k
        core, shear = {"wall": k.T, "roof": k.roof_T, "floor": k.floor_T}[role] - 2 * k.skin, self.foam[role]["shear"] * 1e3
        s = section(self.strength.steel + (0.001 if hole else 0), core, shear)                          # beside an opening on second skins
        normal = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]]
        solid = [[not (hole and hole[0] < (us[i] + us[i + 1]) / 2 < hole[1] and hole[2] < (vs[j] + vs[j + 1]) / 2 < hole[3]) for j in range(len(vs) - 1)] for i in range(len(us) - 1)]
        used = lambda i, j: any(solid[a][b] for a in (i - 1, i) for b in (j - 1, j) if 0 <= a < len(us) - 1 and 0 <= b < len(vs) - 1)
        at = [[f.node(*[corner[n] + u[n] * us[i] + v[n] * vs[j] for n in range(3)]) if used(i, j) else -1 for j in range(len(vs))] for i in range(len(us))]
        cells = []
        for i in range(len(us) - 1):
            for j in range(len(vs) - 1):
                corners, a, b = [at[i][j], at[i + 1][j], at[i + 1][j + 1], at[i][j + 1]], us[i + 1] - us[i], vs[j + 1] - vs[j]
                if solid[i][j]:
                    f.panel(corners, [u, v, normal], a, b, s, role)
                middle = [corner[n] + u[n] * (us[i] + a / 2) + v[n] * (vs[j] + b / 2) for n in range(3)]
                cells.append({"corners": [n for n in corners if n >= 0], "area": a * b, "middle": middle, "element": len(f.elements) - 1 if solid[i][j] else -1})
        out = {"role": role, "name": name, "at": at, "us": us, "vs": vs, "cells": cells, "normal": normal, "u": u, "hole": hole}
        self.panels.append(out)
        return out

    def line(self, places, point, s, about):
        """A tube through all these places."""
        nodes = [self.f.node(*point(v)) for v in places]
        for i in range(len(nodes) - 1):
            self.f.beam(nodes[i], nodes[i + 1], s, about)
        return {"at": places, "nodes": nodes}

    def on(self, tube, value):
        """The node of a tube at a place along it."""
        return tube["nodes"][nearest(tube["at"], value)]

    def join(self, i, j, point, stiff, about, up=1, only=""):
        """Joins nodes i and j (-1: the ground) at a point, with springs in x, y, z; stiffness 0 leaves one out.
        up: 1 if j lies above i, -1 if below: then the y spring's pull is positive when the two part. only: for the y spring."""
        f, out = self.f, [-1, -1, -1]
        p = f.nodes[i]
        q = f.nodes[j] if j >= 0 else point
        for n in range(3):
            if stiff[n]:
                way = [0.0, 0.0, 0.0]
                way[n] = up if n == 1 else 1.0
                out[n] = f.spring(i, [point[m] - p[m] for m in range(3)], j, [point[m] - q[m] for m in range(3)], way, stiff[n], about, only if n == 1 else "")
        return out

    def channel(self, nodes, thick):
        """The folded steel over a floor or roof panel's edge: it is a beam as deep as the panel."""
        t, lip = CATALOG["finish"]["channel_steel"], 0.04
        inertia = t * thick ** 3 / 12 + 2 * lip * t * (thick / 2) ** 2
        s = {"young": 205e6, "area": (thick + 2 * lip) * t, "inertia": inertia, "twist": 1e-9, "modulus": inertia / (thick / 2) * 1e6}
        for i in range(len(nodes) - 1):
            self.f.beam(nodes[i], nodes[i + 1], s, "edge channel")

    def channels(self, g, i, thick):
        """Steel over the outer end of floor or roof panel number i of a row, and over the outer sides of the first and the last."""
        if not self.k.pressed:
            self.channel(g["at"][0], thick)
            if i == 0:
                self.channel([row[0] for row in g["at"]], thick)
            if i == self.k.rows - 1:
                self.channel([row[2] for row in g["at"]], thick)

    def seam(self, one, other, normal, across, metres):
        """Two panels edge to edge, node by node. across: from one to the other."""
        k, f, zero = self.k, self.f, [0.0, 0.0, 0.0]
        along = [normal[1] * across[2] - normal[2] * across[1], normal[2] * across[0] - normal[0] * across[2], normal[0] * across[1] - normal[1] * across[0]]
        for i, j, long in zip(one, other, metres):
            if i < 0 or j < 0:
                continue
            f.spring(i, zero, j, zero, normal, SOFT * long, "seam")
            f.spring(i, zero, j, zero, across, FIRM * long, "seam", "press")
            if k.pressed:                                               # a third of each panel's cam locks is in each of its long edges
                locks = k.panel["locks"] / 3 * long / sum(metres)
                pulls = [f.spring(i, zero, j, zero, across, LOCK * locks, "seam", "pull"), f.spring(i, zero, j, zero, along, LOCK * locks, "seam")]
                self.watch("Cam locks between the panels", f"{one[0]} {other[0]}", pulls, LOCK_KN * locks)
            else:
                f.spring(i, zero, j, zero, along, SLIP * long, "seam")

    def watch(self, name, row, springs, holds):
        """What a joint may carry sideways. Thin steel gives before it tears, so the fasteners of one row share what the row has to hold."""
        self.watched.append({"name": name, "row": row, "springs": springs, "holds": holds})

    def rivets(self, name, row, slide, share):
        own = CATALOG["finish"]
        if not self.k.pressed:
            self.watch(name, row, [slide[0], slide[2]], own["rivets"] * own["rivet_kn"] * share)

    # ---- base and floor
    def base_tubes(self):
        k = self.k
        hollow = lambda t: {"young": 205e6, "area": t["area"] * 1e-4, "inertia": t["inertia"] * 1e-8, "twist": 1.6 * t["inertia"] * 1e-8, "modulus": t["modulus"]}
        self.tube, self.under = hollow(k.beam), hollow(k.end_rail)
        self.thin = {"young": 205e6, "area": 5.1e-4, "inertia": 30e-8, "twist": 1e-8, "modulus": 7.5}   # the eaves rail: 4 kg/m of folded steel
        feet = lambda wall: [p["start"] + s * p["width"] for p in k.layout() if p["wall"] == wall for s in ACROSS]
        self.stands = lines([k.T + 0.05, *[i * k.S for i in range(1, k.stands - 1)], k.L - k.T - 0.05])
        more = range(1, k.design["anchors"][self.site]["at_corners"])
        corners = [*[self.stands[0] + 0.45 * i for i in more], *[self.stands[-1] - 0.45 * i for i in more]]
        outer = [*self.stands, *corners]
        self.base, self.anchors = {}, []
        for side, x, anchors in (("left", 0.05, outer), ("middle", k.B, self.stands), ("right", k.W - 0.05, outer)):
            cuts = [*self.rows, *anchors, *(feet(side) if side != "middle" else [])]
            line = self.line(lines(cuts), lambda z: [x, self.y_tube, z], self.tube, "base tube")
            self.base[side] = line
            a = k.anchor(self.site, "middle" if side == "middle" else "edge")
            inner = a["shaft"] - 2 * a["wall"]
            bends, area = pi / 64 * (a["shaft"] ** 4 - inner ** 4), pi / 4 * (a["shaft"] ** 2 - inner ** 2)
            shaft = {"young": 205e6, "area": area, "inertia": bends, "twist": 2 * bends, "modulus": bends / (a["shaft"] / 2) * 1e6}
            for z in anchors:                                           # bolted to the tube, and held upright by the ground a little below its surface
                i = self.on(line, z)
                foot = self.f.node(x, -1.5 * a["shaft"] - 0.25, z)
                self.f.beam(foot, i, shaft, "ground screw")
                got = self.join(foot, -1, self.f.nodes[foot], [GROUND, SCREW_UP, GROUND], "ground screw", -1)
                for arm, way in (([0.0, -1.0, 0.0], [1.0, 0.0, 0.0]), ([0.0, -1.0, 0.0], [0.0, 0.0, 1.0]), ([1.0, 0.0, 0.0], [0.0, 0.0, 1.0])):
                    got.append(self.f.spring(foot, arm, -1, arm, way, GROUND, "ground screw"))
                self.anchors.append({"side": side, "z": z, "a": a, "springs": got})
        self.end_rail = {}
        both = [*self.net, *[k.W - v for v in self.net]]
        for end, z in (("near", 0.03), ("far", k.L - 0.03)):
            if k.railed:
                rail = self.line(lines([*feet(end), *both]), lambda x: [x, self.y_tube, z], self.under, "tube under an end wall")
                self.end_rail[end] = rail
                for side in self.base:
                    j = self.base[side]["nodes"][0 if end == "near" else -1]
                    for y in (-0.04, 0.04):                             # bolted at two heights, so it cannot roll
                        x, _, there = self.f.nodes[j]
                        self.join(self.on(rail, x), j, [x, self.y_tube + y, there], [HARD, HARD, HARD], "tube under an end wall")

    def floor(self):
        k = self.k
        for side, edge, way in (("left", 0.0, 1.0), ("right", k.W, -1.0)):
            before = None
            for i in range(k.rows):
                z, wide = k.seams[i], k.seams[i + 1] - k.seams[i]
                g = self.plate("floor", side, [edge, self.y_floor, z], [way, 0.0, 0.0], [0.0, 0.0, 1.0], self.net, [s * wide for s in ACROSS])
                for j in range(3):                                      # its steel edge on the outer tube, its hard-foam block on half of the middle one
                    share, there = wide * QUARTERS[j], z + g["vs"][j]
                    for node, line, x, stiff in ((g["at"][0][j], self.base[side], edge + way * 0.05, HARD), (g["at"][-1][j], self.base["middle"], k.B - way * 0.03, FIRM)):
                        self.join(node, self.on(line, there), [x, self.y_tube + k.beam_wide / 2, there], [FIRM * share, stiff * share, FIRM * share], "floor on its tubes", -1)
                if before:
                    self.seam([row[2] for row in before["at"]], [row[0] for row in g["at"]], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0], halves(g["us"]))
                self.channels(g, i, k.floor_T)
                before = g

    def around(self, role, point):
        """The nodes of the floor or the roof by their distance from a point, seen from above: [distance, node]."""
        out = []
        for g in self.panels:
            if g["role"] == role:
                for row in g["at"]:
                    for i in row:
                        p = self.f.nodes[i]
                        out.append([hypot(p[0] - point[0], p[2] - point[2]), i])
        return out

    def closest(self, role, point):
        best = [1e9, -1]
        for pair in self.around(role, point):
            if pair[0] < best[0] - 1e-9:
                best = pair
        return best[1]

    # ---- walls
    def spot(self, wall, along, y, off=0.0):
        """A point of a wall, `off` outward from its middle."""
        k, half = self.k, self.k.T / 2
        return {"left": [half - off, y, along], "right": [k.W - half + off, y, along], "near": [along, y, half - off], "far": [along, y, k.L - half + off]}[wall]

    def walls(self):
        k, cut = self.k, self.k.design
        for wall in OUTWARD:
            before, long_wall = None, wall in ("left", "right")
            u = [0.0, 0.0, 1.0] if long_wall else [1.0, 0.0, 0.0]
            for p in [p for p in k.layout() if p["wall"] == wall]:
                wide, us, vs, hole = p["width"], [s * p["width"] for s in ACROSS], [s * k.H for s in UP_A_WALL], None
                if p["opening"]:
                    o = cut["windows"] if p["opening"] == "window" else cut["door"]
                    low = o["sill"] - STRIP if p["opening"] == "window" else 0.0
                    high = low + o["height"]
                    hole = [(wide - o["width"]) / 2, (wide + o["width"]) / 2, low, high]
                    own = [0.0, low, high, k.H]                         # and between these the lines of the panels beside it, so that the joints link places at the same height
                    us, vs = lines([0, hole[0], wide / 2, hole[1], wide]), lines([*own, *[v for v in vs if min(abs(v - o) for o in own) > 0.15]])
                elif not long_wall and not k.tied:                      # lines under the end of the middle beam
                    us = lines([*us, *[x - p["start"] for x in (k.B - 0.15, k.B + 0.15) if 0.05 < x - p["start"] < wide - 0.05]])
                g = self.plate("wall", wall, self.spot(wall, p["start"], self.y_foot), u, [0.0, 1.0, 0.0], us, vs, hole)
                g["start"] = p["start"]
                if hole:
                    self.frame(g)
                if not k.pressed:
                    self.angles(g, 0.06 if long_wall or not k.railed else 0.12)
                self.stand(g, wall)
                if before:
                    self.wall_seam(before, g)
                    if not long_wall and k.design["end_walls"]["plates_" + self.site]:
                        self.link(before, g)
                before = g
        # the corners: the edge of one wall beside a panel of the next. wall, its first edge or its last, the same for the other
        for one, first, other, there in ((("near", True, "left", True), ("near", False, "right", True), ("far", True, "left", False), ("far", False, "right", False)) if k.straight else
                                         (("right", True, "near", False), ("near", True, "left", True), ("left", False, "far", True), ("far", False, "right", False))):
            a, b = self.edge(one, first), self.edge(other, there)
            heights = [self.f.nodes[j][1] for j in b]
            for i in a:
                self.join(i, b[nearest(heights, self.f.nodes[i][1])], self.f.nodes[i], [SOFT / 2, 0, SOFT / 2], "corner")

    def link(self, a, b):
        """A plate with two pins across the joint of two end wall panels, at chest height: the panels tip together instead of one by one."""
        high = self.y_foot + 0.65 * self.k.H
        i, j = [min([n for n in edge if n >= 0], key=lambda n: abs(self.f.nodes[n][1] - high)) for edge in (a["at"][-1], b["at"][0])]
        got = self.join(i, j, self.f.nodes[i], [PIN, PIN, 0], "plate between end wall panels")
        self.pins.append({"name": "Pins between the end walls' panels", "springs": [got[0], got[1]], "holds": CATALOG["finish"]["link_kn"]})

    def angles(self, g, tall):
        """The steel angles on the outer skin along a wall panel's foot and head; their upright leg spreads what comes in at a corner."""
        t, out = 0.0015, OUTWARD[g["name"]]
        s = {"young": 205e6, "area": (tall + 0.06) * t, "inertia": t * tall ** 3 / 12, "twist": 1e-10, "modulus": t * tall ** 2 / 6 * 1e6}
        for row, up in ((0, tall / 2), (len(g["vs"]) - 1, -tall / 2)):
            for i in range(len(g["us"]) - 1):
                a, b = g["at"][i][row], g["at"][i + 1][row]
                if a >= 0 and b >= 0:
                    self.f.beam(a, b, s, "wall angle", [out[0] * self.k.T / 2, up, out[2] * self.k.T / 2])

    def frame(self, g):
        """The glass-fibre frame round an opening, as deep as the panel: a channel that carries the shear beside the glass."""
        t, lip, deep = GLASS_FIBRE["thick"], GLASS_FIBRE["lip"], self.k.T
        inertia = t * deep ** 3 / 12 + 2 * lip * t * (deep / 2) ** 2
        s = {"young": GLASS_FIBRE["young"], "area": (deep + 2 * lip) * t, "inertia": inertia, "twist": 1e-9, "modulus": inertia / (deep / 2) * 1e6}
        left, right, low, high = g["hole"]
        for i in range(len(g["us"])):
            for j in range(len(g["vs"])):
                x, y = g["us"][i], g["vs"][j]
                if j + 1 < len(g["vs"]) and (abs(x - left) < 1e-6 or abs(x - right) < 1e-6) and low - 1e-6 <= y < high - 1e-6:
                    self.f.beam(g["at"][i][j], g["at"][i][j + 1], s, "frame")
                if i + 1 < len(g["us"]) and (abs(y - high) < 1e-6 or (low > 0 and abs(y - low) < 1e-6)) and left - 1e-6 <= x < right - 1e-6:
                    self.f.beam(g["at"][i][j], g["at"][i + 1][j], s, "frame")

    def edge(self, wall, first):
        there = [g for g in self.panels if g["name"] == wall and g["role"] == "wall"]
        return there[0]["at"][0] if first else there[-1]["at"][-1]

    def wall_seam(self, a, b):
        """An opening gives a panel other lines than its neighbour: each node of the one with fewer looks for the nearest."""
        one, other, across = a["at"][-1], b["at"][0], a["u"]
        if len(one) > len(other):
            one, other, across = other, one, [-v for v in across]
        heights, own = [self.f.nodes[j][1] for j in other], [self.f.nodes[i][1] for i in one]
        self.seam(one, [other[nearest(heights, y)] for y in own], a["normal"], across, halves(own))

    def stand(self, g, wall):
        """A wall panel on the floor's edge. Between its outer skin and the tube is steel (or hard foam), under its inner skin foam; pins and the rods keep it from sliding."""
        k = self.k
        below = self.base[wall] if wall in self.base else self.end_rail.get(wall)
        outer, inner = (2 * FIRM, FIRM) if k.pressed else (HARD, SOFT * k.T / 2 / k.floor_T)
        for i, share in zip(range(len(g["us"])), halves(g["us"])):
            node, along = g["at"][i][0], g["start"] + g["us"][i]
            if node < 0:
                continue
            under = self.closest("floor", self.spot(wall, along, self.y_foot))
            mate = self.on(below, along) if below else under
            self.join(node, mate, self.spot(wall, along, self.y_foot, k.T / 2), [0, (outer if below else FIRM) * share, 0], "wall foot, outer skin", -1, "press")
            self.join(node, under, self.spot(wall, along, self.y_foot, 0.01 - k.T / 2), [0, inner * share, 0], "wall foot, inner skin", -1, "press")
            slide = self.join(node, under, self.spot(wall, along, self.y_foot), [FIRM * share, 0, FIRM * share], "wall foot, sideways")
            self.rivets("Wall panels' feet, riveted", f"{wall} {g['start']:.2f}", slide, share)

    # ---- roof
    def roof(self):
        k = self.k
        for side, edge, way in (("left", 0.0, 1.0), ("right", k.W, -1.0)):
            before = None
            for i in range(k.rows):
                z, wide = k.seams[i], k.seams[i + 1] - k.seams[i]
                g = self.plate("roof", side, [edge, self.y_eaves + k.roof_T / 2 * self.steep, z], [way / self.steep, k.fall / self.steep, 0.0], [0.0, 0.0, 1.0],
                               [s * self.steep for s in self.net], [s * wide for s in ACROSS])
                if before:
                    self.seam([row[2] for row in before["at"]], [row[0] for row in g["at"]], g["normal"], [0.0, 0.0, 1.0], halves(g["us"]))
                self.channels(g, i, k.roof_T)
                before = g
        outer, inner = (2 * FIRM, FIRM) if k.pressed else (HARD, SOFT * k.T / 2 / k.roof_T)
        for g in [g for g in self.panels if g["role"] == "wall"]:       # its edges lie on the walls' heads
            wall = g["name"]
            for i, share in zip(range(len(g["us"])), halves(g["us"])):
                node, along = g["at"][i][-1], g["start"] + g["us"][i]
                over = self.y_eaves + (0 if wall in self.base else k.fall * min(along, k.W - along))    # an end wall reaches up to the slope
                above = self.closest("roof", self.spot(wall, along, over))
                self.join(node, above, self.spot(wall, along, over, k.T / 2), [0, outer * share, 0], "wall head, outer skin", 1, "press")
                self.join(node, above, self.spot(wall, along, over, 0.01 - k.T / 2), [0, inner * share, 0], "wall head, inner skin", 1, "press")
                slide = self.join(node, above, self.spot(wall, along, self.y_head), [FIRM * share, 0, FIRM * share], "wall head, sideways")
                self.rivets("Wall panels' heads, riveted", f"{wall} {g['start']:.2f}", slide, share)

    def ridge(self):
        """The slopes' upper ends: against each other, or on the middle beam, bolted to it or under the plates of the ridge studs."""
        k, f = self.k, self.f
        self.beam, self.posts, self.studs = None, [], []
        slopes = {side: [g for g in self.panels if g["role"] == "roof" and g["name"] == side] for side in ("left", "right")}
        if k.tied:
            for a, b in zip(slopes["left"], slopes["right"]):
                for i, j, part in zip(a["at"][-1], b["at"][-1], QUARTERS):
                    self.join(i, j, f.nodes[i], [FIRM * part, FIRM * part, FIRM * part], "ridge hinge")
            return
        top = self.y_eaves + k.rise
        self.beam = self.line(lines([*self.rows, *self.stands]), lambda z: [k.B, top - k.beam_wide / 2, z], self.tube, "middle beam")
        for side, way in (("left", -1), ("right", 1)):
            for g in slopes[side]:
                for j in range(3):
                    node, share = g["at"][-1][j], g["vs"][-1] * QUARTERS[j]
                    t = self.on(self.beam, f.nodes[node][2])
                    if k.pinned:
                        self.join(node, t, [k.B + way * 0.03, top, f.nodes[t][2]], [SLIP, FIRM * share, SLIP], "roof on the middle beam", -1, "press")
                        continue
                    under = self.join(node, t, [k.B + way * 0.03, top, f.nodes[t][2]], [FIRM / 2 * share, FIRM * share, FIRM / 2 * share], "roof on the middle beam", -1)
                    over = self.join(node, t, [k.B + way * 0.03, top + k.roof_T, f.nodes[t][2]], [FIRM / 2 * share, 0, FIRM / 2 * share], "roof on the middle beam")
                    both = 2 * bolt_in_skins(self.strength.steel * 1e3) * QUARTERS[j]                   # two bolts at each end of a panel
                    self.watch("Roof bolts M10, sideways", f"{side} {g['at'][0][0]}", [under[0], under[2], over[0], over[2]], both)
        for g in [g for g in self.panels if g["role"] == "wall" and g["name"] in ("near", "far")]:      # its ends lie on the end walls
            for i in range(len(g["us"])):
                x = g["start"] + g["us"][i]
                if (0.02 if k.straight else 0.146) < abs(x - k.B) < 0.154 or abs(x - k.B) < 0.004 and k.straight:
                    end = self.beam["nodes"][0 if g["name"] == "near" else -1]
                    self.join(g["at"][i][-1], end, self.spot(g["name"], x, self.y_head), [FIRM / 2, HARD / 8, FIRM / 2], "end of the middle beam", 1, "press")
        for z in self.stands if k.design["frame"]["end_posts"] else self.stands[1:-1]:
            i, j = self.on(self.base["middle"], z), self.on(self.beam, z)
            self.posts.append(self.join(i, j, f.nodes[j], [0, 205e6 * k.post["area"] * 1e-4 / k.post_long, 0], "post")[1])
        if k.pinned:
            for z in [self.seams[i] for i in k.stud_joints(self.site)]:          # one plate on four corners, pulled down by its stud
                there = min(max(z, 0.06), k.L - 0.06)
                p, t = f.node(k.B, top + k.roof_T, there), self.on(self.beam, there)
                for far, q in self.around("roof", [k.B, 0.0, z]):
                    if far < 0.02:
                        got = self.join(p, q, [k.B, f.nodes[q][1], there], [PIN, 1e4, PIN], "ridge plate", -1, "press")
                        self.pins.append({"name": "Pins at the roof panels' corners", "springs": [got[0], got[2]], "holds": CATALOG["finish"]["corner_kn"]})
                bend = 12 * 193e6 * pi / 64 * 0.0103 ** 4 / k.roof_T ** 3                                # the stud itself, sideways
                self.join(p, t, f.nodes[t], [bend, LOOSE, bend], "ridge stud")
                over = [0.0, 0.0, there - f.nodes[t][2]]
                self.studs.append(f.spring(p, [0.0, 0.0, 0.0], t, over, [0.0, -1.0, 0.0], 193e6 * 84.3e-6 / (k.roof_T + 0.1), "ridge stud", "pull", SNUG))

    # ---- what holds the roof down and the walls square
    def rod_places(self, wall):
        """An upright rod at every joint of an end wall; along a long one at its ends and at every joint, or every second one."""
        k, joints = self.k, self.wall_joints[wall]
        return lines([*[joints[i] for i in k.rod_joints(self.site)[1:-1]], 0.06, k.L - 0.06]) if wall in self.base else joints[1:-1]

    def rod_top(self, wall, v):
        k = self.k
        high = self.y_eaves + k.roof_T * self.steep + (0 if wall in self.base else k.fall * min(v, k.W - v))
        return self.spot(wall, v, high, k.T / 2 + OUT)

    def rod(self, wall, v, i):
        """From node i at the eaves down to the base."""
        f, k = self.f, self.k
        below = self.base[wall] if wall in self.base else self.end_rail.get(wall)
        j = self.on(below, v) if below else self.closest("floor", self.rod_top(wall, v))
        p, q = f.nodes[i], f.nodes[j]
        stiff = 205e6 * k.rod["area"] * 1e-6 / (self.y_eaves + k.roof_T - self.y_tube)
        self.rods.append({"spring": f.spring(i, [0.0, 0.0, 0.0], j, [p[0] - q[0], 0.0, p[2] - q[2]], [0.0, -1.0, 0.0], stiff, "rod", "pull", SNUG), "wall": wall, "at": v})

    def tie(self, i, j):
        """A tube across the house at the eaves, between the tops of two rods."""
        arm = [0.0, self.y_eaves - self.f.nodes[i][1], 0.0]
        self.ties.append(self.f.spring(i, arm, j, arm, [1.0, 0.0, 0.0], 205e6 * self.k.tie["area"] * 1e-4 / self.k.W, "tie across"))

    def plates_and_rods(self):
        """Over every rod a folded plate: two pins into the steel edges of the panels beside it, its legs over the edge."""
        k, f = self.k, self.f
        self.ties, tops = [], {}
        for wall in OUTWARD:
            normal = 0 if wall in self.base else 2
            tops[wall] = []
            for v in self.rod_places(wall):
                top = self.rod_top(wall, v)
                p = f.node(*top)
                tops[wall].append(p)
                beside = sorted([pair for pair in self.around("roof", top) if pair[0] < 0.2])
                for far, q in beside:
                    if far < beside[0][0] + 0.02:                       # the corners of the panels that meet here
                        got = self.join(p, q, [top[0], f.nodes[q][1], top[2]], [PIN, 0, PIN], "plate over a rod")
                        self.pins.append({"name": "Pins at the roof panels' corners", "springs": [got[0], got[2]], "holds": CATALOG["finish"]["lip_backed_kn" if k.tied and normal == 0 else "lip_kn"]})
                        self.join(p, q, self.spot(wall, v, top[1], k.T / 2 - 0.01), [0, 1e4, 0], "plate over a rod", -1, "press")
                        for y in (0.0, -0.1):
                            self.join(p, q, self.spot(wall, v, top[1] + y, k.T / 2), [LEG if normal == 0 else 0, 0, LEG if normal == 2 else 0], "plate over a rod")
                self.join(p, self.closest("roof", top), top, [0, LOOSE, 0], "plate over a rod")
                self.rod(wall, v, p)
        if k.tied:
            for i, j in zip(tops["left"], tops["right"]):
                self.tie(i, j)

    def rails_and_rods(self):
        """A steel rail on the roof's edge all round, with a rod at every wall joint."""
        k, f = self.k, self.f
        rails, self.ties = {}, []
        for wall in OUTWARD:
            axis, rods = 2 if wall in self.base else 0, self.rod_places(wall)
            net = self.rows if wall in self.base else [*self.net, *[k.W - v for v in self.net]]
            rail = self.line(lines([*rods, *net]), lambda v: self.rod_top(wall, v), self.thin, "eaves rail")
            rails[wall] = rail
            for i, share in zip(range(len(rail["at"])), halves(rail["at"])):                            # the rail presses on the roof's edge and is bolted to it
                there = rail["at"][i]
                top = self.rod_top(wall, there)
                node = self.closest("roof", top)
                if abs(f.nodes[node][axis] - there) < 0.03:
                    got = self.join(rail["nodes"][i], node, self.spot(wall, there, top[1], k.T / 2 - 0.01), [FIRM * share, HARD * share, FIRM * share], "eaves rail", -1, "press")
                    lip = self.join(rail["nodes"][i], node, self.spot(wall, there, top[1] - 0.1, k.T / 2), [0 if axis == 0 else FIRM * share, 0, 0 if axis == 2 else FIRM * share], "eaves rail")    # its lower lip
                    if wall in self.base:
                        part = sum(1 for seam in k.seams if seam < there - 0.01)        # the number of its panel
                        self.watch("Roof bolts M10, sideways", f"{wall} eaves {part}", [got[0], got[2], lip[0], -1], 2 * bolt_in_skins(self.strength.steel * 1e3) * share / k.A)
            for v in rods:
                self.rod(wall, v, self.on(rail, v))
        for one, other, far in (("left", "near", False), ("right", "near", False), ("left", "far", True), ("right", "far", True)):      # the rails are joined at the corners
            i, j = rails[one]["nodes"][-1 if far else 0], rails[other]["nodes"][0 if one == "left" else -1]
            self.join(i, j, f.nodes[i], [HARD, HARD, HARD], "corner of the eaves rail")
        if k.tied:
            for z in self.seams[1:-1]:
                self.tie(self.on(rails["left"], z), self.on(rails["right"], z))

    def diagonal_rods(self):
        """Two rods across three panels of each end wall, if the design has them at this site."""
        k, f = self.k, self.f
        if k.design["end_walls"]["rods_" + self.site]:
            long = hypot(3 * k.A, k.H)
            for wall, start in (("near", 0.0), ("far", k.W - 3 * k.A)):
                edge = lambda x, top: min([[abs(f.nodes[i][0] - x), i] for g in self.panels if g["name"] == wall and g["role"] == "wall" for row in g["at"] for i in [row[-1] if top else row[0]] if i >= 0], key=lambda pair: pair[0])[1]
                for low, high in ((start, start + 3 * k.A), (start + 3 * k.A, start)):
                    n = f.spring(edge(low, False), [0.0, 0.0, 0.0], edge(high, True), [0.0, 0.0, 0.0], [(high - low) / long, k.H / long, 0.0], 205e6 * 58e-6 / long, "diagonal rod", "pull")
                    self.rods.append({"spring": n, "wall": "diagonal", "at": low})

    # ---- loads: {node name: [node, six forces]}
    def push(self, loads, node, x, y, z):
        name = f"n{node}"
        if name not in loads:
            loads[name] = [node, [0.0, 0.0, 0.0, 0.0, 0.0, 0.0]]
        forces = loads[name][1]
        forces[0] += x
        forces[1] += y
        forces[2] += z

    def spread(self, loads, g, way, amount):
        """A load on a panel, kPa along `way`; amount(place) for a cell. What falls on an opening goes to the edges beside it."""
        beside = [n for i in range(len(g["us"])) for j in range(len(g["vs"])) for n in [g["at"][i][j]]
                  if n >= 0 and g["hole"] and (abs(g["us"][i] - g["hole"][0]) < 1e-6 or abs(g["us"][i] - g["hole"][1]) < 1e-6) and g["hole"][2] - 1e-6 <= g["vs"][j] <= g["hole"][3] + 1e-6]
        for c in g["cells"]:
            total, nodes = amount(c["middle"]) * c["area"], c["corners"] if c["element"] >= 0 else beside
            for n in nodes:
                self.push(loads, n, way[0] * total / len(nodes), way[1] * total / len(nodes), way[2] * total / len(nodes))

    def weight(self, loads, factor, way=(0.0, -1.0, 0.0), fittings=0.0):
        """The house's own weight, times a factor, along `way`; downward by itself, sideways in an earthquake."""
        s, down = self.strength, [v * factor for v in way]
        own = {"wall": s.panel_load, "roof": s.roof_load, "floor": s.floor_load + fittings}
        for g in self.panels:
            self.spread(loads, g, down, lambda at: own[g["role"]])
        for e in self.f.elements:
            if e["kind"] == "beam" and e["about"] in ("base tube", "middle beam", "eaves rail", "tube under an end wall"):              # the others are in the panels' weight, or in the ground
                half = e["s"]["area"] * 7850 * G / 1e3 * e["a"] / 2
                for n in e["at"]:
                    self.push(loads, n, down[0] * half, down[1] * half, down[2] * half)

    def on_roof(self, loads, left, right):
        """Snow, kPa on the ground plan."""
        for g in self.panels:
            if g["role"] == "roof":
                self.spread(loads, g, [0.0, -1 / self.steep, 0.0], lambda at: left if g["name"] == "left" else right)

    def wind(self, loads, Q, inside, along=False):
        """A gust's pressure Q (kPa, with its load factor) on every face, blowing from x = 0, or `along` the house from z = 0. inside: pressure within, as a share of Q."""
        k = self.k
        deep = 0.6                                              # m: the strip behind the windward edge where the roof is sucked hardest
        first, last = ("near", "far") if along else ("left", "right")
        for g in self.panels:
            if g["role"] == "floor":
                self.spread(loads, g, [0.0, -1.0, 0.0], lambda at: Q * (inside - 0.3))
            elif g["role"] == "wall":
                front = lambda at: at[2] if along else at[0]
                share = 0.8 if g["name"] == first else -0.5 if g["name"] == last else None
                self.spread(loads, g, OUTWARD[g["name"]], lambda at: Q * (inside - (share if share is not None else -1.2 if front(at) < 1.2 else -0.8)))
            else:
                up = [(-1 if g["name"] == "left" else 1) * k.fall / self.steep, 1 / self.steep, 0.0]

                def lift(at):
                    front, aside = (at[2], min(at[0], k.W - at[0])) if along else (at[0], min(at[2], k.L - at[2]))
                    outside = (1.8 if aside < 1.5 else 1.2) if front < deep else 0.7 if front < 3.0 else 0.2
                    return Q * (inside + outside)
                self.spread(loads, g, up, lift)
        # the floor's and the roof's edges, which the panels' middles leave out
        edge = Q * BOTH_SIDES * (k.W if along else k.L)
        for role, high in (("floor", k.floor_T + k.beam_wide), ("roof", k.roof_T + (k.rise / 2 if not along else 0))):
            nodes = [i for g in self.panels if g["role"] == role for row in g["at"] for i in row]
            for i in nodes:
                self.push(loads, i, 0.0 if along else edge * high / len(nodes), 0.0, edge * high / len(nodes) if along else 0.0)

    def cases(self):
        """Every load case: name, loads, and whether it lies for weeks."""
        goal, out = self.world["goal"], []
        gust, fittings, people = goal["gust_" + self.site], self.world["loads"]["fittings"], goal["floor_load"]
        Q = gust_pressure(gust) * ON_WIND
        for name, inside, along in (("storm", INSIDE_BROKEN, False), ("storm, windows whole", -0.3, False), ("storm along the house", INSIDE_BROKEN, True)):
            loads = {}
            self.weight(loads, HOLDING_DOWN)
            self.wind(loads, Q, inside, along)
            out.append({"name": name, "loads": loads, "weeks": False})
        for name, right in (("snow", 1.0), ("snow on one side", 0.5)):
            loads = {}
            self.weight(loads, ON_DEAD, fittings=fittings)
            self.on_roof(loads, ON_LIVE * goal["snow"], ON_LIVE * goal["snow"] * right)
            out.append({"name": name, "loads": loads, "weeks": True})
        loads = {}
        self.weight(loads, ON_DEAD, fittings=fittings + ON_LIVE / ON_DEAD * people)
        out.append({"name": "crowd", "loads": loads, "weeks": False})
        for name, way in (("earthquake across", [1.0, 0.0, 0.0]), ("earthquake along", [0.0, 0.0, 1.0])):
            loads = {}
            self.weight(loads, 1.0, fittings=fittings)
            self.weight(loads, self.world["loads"]["quake"], way, fittings)
            out.append({"name": name, "loads": loads, "weeks": False})
        return out

    # ---- answers
    def solve(self, case):
        got = self.f.solve(list(case["loads"].values()))
        return {**got, "name": case["name"], "shares": self.shares(got, case["weeks"]), "elements": self.used(got, case["weeks"]), **self.moved(got)}

    def used(self, got, weeks):
        """For every panel element the share of strength used: [skins, core]. 0 for tubes. What these linear elements cannot see is added: slopes that press on each other bulge."""
        out = []
        load = ON_DEAD * self.strength.roof_load + ON_LIVE * self.world["goal"]["snow"]
        more = self.strength.bulge(load * self.k.B ** 2 / 2 / self.k.rise) if self.k.tied and weeks else 1
        for e in self.f.elements:
            if e["kind"] == "beam":
                out.append([0.0, 0.0])
                continue
            foam = self.foam[e["about"]]
            skins, core = self.f.skin_stress(e, got["shifts"])
            hold, times = foam["core"] * (foam["weeks"] if weeks and e["about"] == "roof" else 1), more if e["about"] == "roof" else 1
            out.append([times * max(max(pressed / foam["skin"], mises / (250 / 1.1)) for pressed, mises in skins), times * core / hold])
        for g in self.panels:                                           # foam is tested, and tears, across a whole panel: the mean over its width counts, except beside an opening
            bands = {}
            for c in g["cells"]:
                if not g["hole"]:
                    bands.setdefault(f"{c['middle'][1 if g['role'] == 'wall' else 0]:.3f}", []).append(c)
            for cells in bands.values():
                mean = sum(out[c["element"]][1] * c["area"] for c in cells) / sum(c["area"] for c in cells)
                for c in cells:
                    out[c["element"]][1] = mean
        return out

    def shares(self, got, weeks):
        """The share of strength each kind of part uses, at its worst place."""
        k, pulls, out = self.k, got["pulls"], {}

        def note(name, share):
            out[name] = max(out.get(name, 0.0), share)
        used = self.used(got, weeks)
        for g in self.panels:
            who = {"floor": "Floor panels", "roof": "Roof panels", "wall": "Panels round the openings" if g["hole"] else "Wall panels"}[g["role"]]
            for c in g["cells"]:
                if c["element"] >= 0:
                    note(who + ": skin", used[c["element"]][0])
                    note(who + ": foam", used[c["element"]][1])
        for e in self.f.elements:
            if e["kind"] == "beam":
                note(TUBES[e["about"]], self.tube_share(e, got["shifts"]))
        for name, springs in self.straight_parts():
            for spring in springs:
                note(name, self.pull_share(name, pulls[spring]))
        for spring in self.studs:
            note("Ridge studs", pulls[spring] / CATALOG["finish"]["stud_kn"])
        for pin in self.pins:
            note(pin["name"], hypot(*[pulls[n] for n in pin["springs"]]) / pin["holds"])
        rows = {}
        for w in self.watched:
            row = rows.setdefault(f"{w['name']}: {w['row']}", [w["name"], 0.0, 0.0, 0.0, 0.0])
            x, y = [sum(pulls[n] for n in w["springs"][part::2] if n >= 0) for part in (0, 1)]
            row[1] += hypot(x, y)
            row[2] += w["holds"]
            row[3] += x
            row[4] += y
        for name, carried, holds, x, y in rows.values():                # a panel's end that turns as it bends slides a little under its bolts; only what is left over in one direction has to be held
            note(name, (hypot(x, y) if name.startswith("Roof bolts") else carried) / holds)
        for a in self.anchors:
            note("Ground screws, pulled", max(0.0, pulls[a["springs"][1]]) / (a["a"]["pull_test"] / SAFETY))
        return out

    def tube_share(self, e, shifts):
        """The share of strength a tube, a folded edge or a frame uses."""
        forces, s, about = self.f.beam_forces(e, shifts), e["s"], e["about"]
        pull, bend = abs(forces["pull"]) / s["area"] / 1e3, max(forces["moments"]) / s["modulus"] * 1e3                      # MPa
        if about == "frame":
            return max((pull + bend) / GLASS_FIBRE["bends"], hypot(*forces["shears"]) / (GLASS_FIBRE["thick"] * self.k.T * GLASS_FIBRE["shears"] * 1e3))
        if about == "wall angle":                                       # it bends only because the roof beside it does: at a tenth of its stiffness nothing else in the house changes, so only its pull counts
            return pull / (250 / 1.1)
        return (pull + bend) / (250 / 1.1 if about == "edge channel" else STEEL_TUBE)

    def straight_parts(self):
        """Parts that only pull or push along themselves, by name, as the numbers of their springs."""
        return [["Upright rods", [rod["spring"] for rod in self.rods if rod["wall"] != "diagonal"]], ["Diagonal rods", [rod["spring"] for rod in self.rods if rod["wall"] == "diagonal"]],
                ["Ties across the eaves", self.ties], ["Posts", self.posts]]

    def pull_share(self, name, n):
        """The share of strength that a force along such a part uses, kN; a push is negative."""
        k = self.k
        if name == "Posts":
            return max(0.0, -n) / self.strength.post_holds()
        if name == "Ties across the eaves":
            return n / (k.tie["area"] * 1e-4 * STEEL_TUBE * 1e3) if n > 0 else -n / self.strength.tie_buckles()
        return n / (CATALOG["rod"]["M10 strong"]["strength"] if name == "Diagonal rods" else k.rod["strength"])

    def bent(self, got, times):
        """The house as it bends, drawn `times` larger: {panels: [name, four corners, normal, half its thickness, share of the skins, share of the core], sticks: [name, from, to, half its width, share]}."""
        k, shifts, panels, sticks = self.k, got["shifts"], [], []
        half = {"wall": k.T / 2, "roof": k.roof_T / 2, "floor": k.floor_T / 2}
        wide = {"ground screw": k.anchor(self.site, "edge")["shaft"] / 2, "eaves rail": 0.015, "tube under an end wall": int(k.design["frame"]["end_rail"].split("x")[0]) / 2000}
        place = lambda i, arm: [p + a + times * s for p, a, s in zip(self.f.nodes[i], arm, shifts[i])]
        still = [0.0, 0.0, 0.0]
        for e, share in zip(self.f.elements, got["elements"]):
            if e["kind"] == "panel":
                panels.append([{"wall": "Wall panel", "roof": "Roof panel", "floor": "Floor panel"}[e["about"]], [place(i, still) for i in e["at"]], e["axes"][2], half[e["about"]], *share])
            elif e["about"] not in ("frame", "wall angle", "edge channel"):
                sticks.append([TUBES[e["about"]], place(e["at"][0], still), place(e["at"][1], still), wide.get(e["about"], k.beam_wide / 2), self.tube_share(e, shifts)])
        for name, springs in self.straight_parts():
            for n in springs:
                i, j = self.f.springs[n]["nodes"]
                p, q = self.f.nodes[i], self.f.nodes[j]
                arm = [p[0] - q[0], 0.0, p[2] - q[2]] if name == "Upright rods" else still
                sticks.append([name, place(i, still), place(j, arm), 0.008 if name.endswith("rods") else (k.post_wide if name == "Posts" else k.tie_wide) / 2, max(0.0, self.pull_share(name, got["pulls"][n]))])
        return {"panels": panels, "sticks": sticks}

    def pushed(self, got, a):
        """kN sideways on a ground screw."""
        p = [got["pulls"][n] for n in a["springs"]]
        return hypot(p[0] + p[3], p[2] + p[4] + p[5])

    def moved(self, got):
        """How far things move, mm: the walls' heads sideways against their feet, the roof and the floor down; and the pushes and pulls on the ground screws, kN."""
        shift, sideways, down = got["shifts"], 0.0, {"roof": 0.0, "floor": 0.0}
        for g in self.panels:
            if g["role"] == "wall":
                for row in g["at"]:
                    if row[0] >= 0:
                        sideways = max(sideways, hypot(shift[row[-1]][0] - shift[row[0]][0], shift[row[-1]][2] - shift[row[0]][2]))
            else:
                ends = [min(shift[i][1] for i in g["at"][0]), min(shift[i][1] for i in g["at"][-1])]
                down[g["role"]] = max(down[g["role"]], (ends[0] + ends[1]) / 2 - min(shift[i][1] for row in g["at"] for i in row))
        ups = [got["pulls"][a["springs"][1]] for a in self.anchors]
        aside = [self.pushed(got, a) for a in self.anchors]
        return {"sideways": sideways * 1e3, "roof": down["roof"] * 1e3, "floor": down["floor"] * 1e3, "pulled": max(0.0, max(ups)), "pressed": max(0.0, -min(ups)), "aside": max(aside)}
