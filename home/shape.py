"""The house as solids: which part stands where, when it goes up, and which checks are about it.

Metres: x across the house, y up from the ground, z along the house. A part is one thing that is repeated: `pieces` are its
solids, `at` the places where it stands. A solid is a list of numbers:

    6   a box: x0 y0 z0 x1 y1 z1
    7   the same, with its x1 end higher by the last number: a roof panel, a diagonal rod
    8   a box with a slanted top: higher by the last two numbers at x0 and at x1
    5   an upright cylinder: x z, y0 y1, radius

A kit is drawn from its numbers, at the same heights as in whole.py. A recorded design brings its own [drawing]. No score
depends on this. home/glb.py writes the same solids for other programs; the page runs a translation of this file.
"""
from math import cos, floor, pi, sin, sqrt

from .catalog import CATALOG
from .kit import BOARDS, STRIP, Kit
from .moves import hours, minutes_up

SNOW, PERSON = 300, 75          # kg/m3 of old, settled snow; kg
SITES = ("inland", "coast")
WALLS = ["Wall panel", "Wall panel at a corner", "End wall panel", "End wall panel at a corner", "Window panel", "Door panel", "Corner post"]
SCREWS = ["Corner screw", "Edge screw", "Middle screw"]
# Lines of Kit.parts() and the parts drawn for them. Whoever gives the kit a new part draws it, or says here that it is not drawn.
DRAWN = {"Panels": ["Floor panel", "Roof panel", *WALLS[:6]], "Steel tubes: base lines and middle beam": ["Base tube", "Middle base tube"], "Posts": ["Middle post", "Middle beam"], "Ties across the eaves": ["Tie across"],
         "Tubes under the end walls": ["Tube under an end wall"], "Channels along the outer sides of the end floor and roof panels": ["Steel edge"], "Corner covers": ["Corner cover"], "Eaves rail": ["Eaves rail"],
         "Plates with pins over the rods, and pins on the base": ["Plate over a rod"], "Plates between the end walls' panels": ["Plate between end wall panels"], "Ridge studs with their plates": ["Ridge stud"],
         "Upright rods": ["Upright rod"], "Bolts through floor and roof panels": [], "Diagonal rods in the end walls": ["Diagonal rod"], "Roof cover with battens": ["Roof cover"], "Ridge cap and edge trims": ["Ridge cap"],
         "Foam board under the roof cover": ["Foam board"], "Skirt and wedges": ["Skirt"], "Loose floor boards": ["Floor boards"], "Windows, carried apart": ["Window"], "Door": ["Door"],
         "Service hatch in one floor panel": ["Service hatch"], "Valve that empties the water pipe": ["Water pipe"], "Outside blinds": ["Outside blind"], "Smoke alarms and extinguishers": ["Smoke alarm", "Fire extinguisher"],
         "Triangles over the end walls": ["Triangle over an end wall"], "less the openings in door and window panels": [], "Second skins and frames round the openings": [], "Ridge hinge": [],
         "Glass-fibre strips at foot, head and corners": [], "The end walls' panels follow the roof's slope": [], "The end walls' angles are taller": [], "Corner plates in the panels": []}


# The colour of each look. A design's own [look] table goes first: roof, wall, door, frame.
LOOKS = {"panel": "#f1ece1", "roof": "#f6f7f7", "wall": "#eceae4", "door": "#2f5d62", "frame": "#ffffff", "steel": "#66717d", "rod": "#2f3740", "screw": "#7a828b", "glass": "#7fb6dc", "blind": "#a7977b", "foam": "#f3c08f",
         "wood": "#c99b63", "skirt": "#8d949a", "pipe": "#a9744a", "drain": "#7b6f63", "white": "#fbfbf9", "red": "#c8452f", "snow": "#ffffff", "person": "#8d8579"}


def colour(look, design):
    own = design.get("look", {})
    return own[look] if look in own else LOOKS[look] if look in LOOKS else LOOKS["panel"]


# ---- solids

def part(name, stage, look, pieces, at=None, about="", outline=None, only="", view=""):
    """stage: when it goes up; 0: it is not a part of the house. look: the page gives each look its colour. outline: boxes whose edges are drawn instead of the pieces' own.
    only: "inland" or "coast", for what belongs to one set of anchors. view: shown in this view only."""
    return {"name": name, "stage": stage, "look": look, "pieces": pieces, "at": at or [[0, 0, 0]], "about": about, "outline": outline or [], "only": only, "view": view}


FACES = [[0, 4, 6, 2], [1, 3, 7, 5], [0, 1, 5, 4], [2, 6, 7, 3], [0, 2, 3, 1], [4, 5, 7, 6]]      # of a box, by its corners; seen from outside they turn left
EDGES = [[0, 1], [2, 3], [4, 5], [6, 7], [0, 2], [1, 3], [4, 6], [5, 7], [0, 4], [1, 5], [2, 6], [3, 7]]


def corners(s, at):
    """The eight corners of a solid at a place: x changes fastest, then y, then z. A cylinder gives the box round it."""
    if len(s) == 5:
        s = [s[0] - s[4], s[2], s[1] - s[4], s[0] + s[4], s[3], s[1] + s[4]]
    lean, tops, out = s[6] if len(s) == 7 else 0.0, [s[6], s[7]] if len(s) == 8 else [0.0, 0.0], []
    for z in (s[2], s[5]):
        for top in (0, 1):
            for end in (0, 1):
                out.append([(s[3] if end else s[0]) + at[0], (s[4] + tops[end] if top else s[1]) + (lean if end else 0.0) + at[1], z + at[2]])
    return out


def faces(s, at):
    """The flat faces of a solid: each a list of corners that turn left when seen from outside."""
    if len(s) > 5:
        p = corners(s, at)
        return [[p[i] for i in face] for face in FACES]
    x, z, low, high, r = s[0] + at[0], s[1] + at[2], s[2] + at[1], s[3] + at[1], s[4]
    sides = 16 if r > 0.09 else 8
    ring = [[x + r * sin(2 * pi * i / sides), z + r * cos(2 * pi * i / sides)] for i in range(sides + 1)]
    out = [[[ring[i][0], high, ring[i][1]] for i in range(sides)], [[ring[sides - i][0], low, ring[sides - i][1]] for i in range(sides)]]
    for i in range(sides):
        a, b = ring[i], ring[i + 1]
        out.append([[a[0], low, a[1]], [b[0], low, b[1]], [b[0], high, b[1]], [a[0], high, a[1]]])
    return out


def belongs(inland, coast, i):
    """Which set the part at joint i belongs to: "" both, "inland" or "coast" only that one, "nowhere" none. inland, coast: the joints that have one."""
    here, there = i in inland, i in coast
    return "" if here and there else "inland" if here else "coast" if there else "nowhere"


def pierced(box, along, opening):
    """A panel with a hole in it: the four pieces round the hole. `along`: the axis the panel runs along, 0 (x) or 2 (z). `opening`: from, to, bottom, top."""
    a0, a1, y0, y1 = opening
    out = []
    for lo, hi, bottom, top in ((box[along], a0, box[1], box[4]), (a1, box[along + 3], box[1], box[4]), (a0, a1, box[1], y0), (a0, a1, y1, box[4])):
        if hi - lo > 1e-6 and top - bottom > 1e-6:
            piece = [*box]
            piece[along], piece[along + 3], piece[1], piece[4] = lo, hi, bottom, top
            out.append(piece)
    return out


def filling(box, along, opening, depth):
    """Something that sits in the hole: a pane or a door leaf, `depth` thick."""
    across, out = 2 - along, [*box]
    centre = (box[across] + box[across + 3]) / 2
    out[along], out[along + 3], out[1], out[4] = opening
    out[across], out[across + 3] = centre - depth / 2, centre + depth / 2
    return out


def framed(box, along, opening, wide=0.05, proud=0.012):
    """The frame round a hole, a little proud of both faces."""
    a0, a1, y0, y1 = opening
    outer, across = [*box], 2 - along
    outer[along], outer[along + 3], outer[1], outer[4] = a0, a1, y0, y1
    outer[across], outer[across + 3] = box[across] - proud, box[across + 3] + proud
    return pierced(outer, along, [a0 + wide, a1 - wide, y0 + wide, y1 - wide])


def person(arms=True):
    """1.72 m tall, for scale. In a crowd there is no room for the arms."""
    body = [[-0.16, 0, -0.07, -0.02, 0.82, 0.07], [0.02, 0, -0.07, 0.16, 0.82, 0.07], [-0.2, 0.82, -0.1, 0.2, 1.42, 0.1], [0, 0, 1.47, 1.72, 0.1]]
    return [*body, [-0.29, 0.76, -0.06, -0.21, 1.4, 0.06], [0.21, 0.76, -0.06, 0.29, 1.4, 0.06]] if arms else body


# ---- the kit

class Drawing:
    def __init__(self, kit, world):
        k, d = kit, kit.design
        self.k, self.world, self.parts = kit, world, []
        self.base = d["house"]["clearance"]
        self.under = self.base + k.beam_wide                        # the floor panels' underside
        self.floor = self.under + k.floor_T
        self.foot = self.floor + STRIP
        self.head = self.foot + k.H
        self.eaves = self.head + STRIP                              # the roof's underside at the long walls
        self.thick = k.roof_T * sqrt(1 + k.fall ** 2)               # of the roof, measured upright
        self.ridge = self.eaves + k.rise
        self.slanted = k.pinned and k.rise > 0.01                   # end wall panels cut to the roof's slope
        self.stands = [k.T + 0.05, *[i * k.S for i in range(1, k.stands - 1)], k.L - k.T - 0.05]
        self.seams = k.seams
        self.slopes = [[0.0, self.eaves, k.rise], [k.B, self.ridge, -k.rise]]       # where each begins: x, its underside, how much it rises
        self.holes, self.free = [], []                              # openings; plain panels of the long walls, for what hangs on a wall
        self.ground()
        self.bottom()
        self.walls()
        self.middle()
        self.roof()
        self.holding()
        self.closing()
        self.services()
        self.guests()

    def add(self, name, stage, look, pieces, at=None, about="", outline=None, only="", view=""):
        if pieces and (at is None or at):
            self.parts.append(part(name, stage, look, pieces, at, about, outline, only, view))

    # 1 to 3: screws, tubes, floor
    def ground(self):
        k, base, stands = self.k, self.base, self.stands
        edges = (0.05, k.W - 0.05)
        for site in SITES:
            ends = [[x, 0, z] for x in edges for z in (stands[0], stands[-1])]
            for extra in range(1, k.design["anchors"][site]["at_corners"]):
                ends.extend([[x, 0, z] for x in edges for z in (stands[0] + 0.45 * extra, stands[-1] - 0.45 * extra)])
            for name, line, at in (("Corner screw", "edge", ends), ("Edge screw", "edge", [[x, 0, z] for x in edges for z in stands[1:-1]]), ("Middle screw", "middle", [[k.B, 0, z] for z in stands])):
                a = k.anchor(site, line)
                self.add(name, 1, "screw", [[0, 0, -a["length"], base - 0.012, a["shaft"] / 2], [0, 0, 0.12 - a["length"], 0.135 - a["length"], a["helix"] / 2], [-0.08, base - 0.012, -0.08, 0.08, base, 0.08]], at,
                         f"{a['shaft'] * 1e3:.0f} mm tube, {a['length']:g} m long. Pulled with {a['pull_test']} kN as a test before anything stands on it; it comes out again.", only=site)

    def bottom(self):
        k, base, tube = self.k, self.base, self.k.beam_wide
        for i in range(k.tubes // k.lines):
            start, end = i * k.S, min(k.L, (i + 1) * k.S)
            for name, xs in (("Base tube", (0.05, k.W - 0.05)), ("Middle base tube", (k.B,))):
                self.add(name, 2, "steel", [[-tube / 2, base, start + 0.004, tube / 2, base + tube, end - 0.004]], [[x, 0, 0] for x in xs], f"Steel tube {k.design['frame']['beam']}, {(end - start) * k.beam['kg']:.0f} kg.")
        if k.railed:
            wide = int(k.design["frame"]["end_rail"].split("x")[0]) / 2000
            self.add("Tube under an end wall", 2, "steel", [[0.1, base + tube - 2 * wide, z - wide, k.W - 0.1, base + tube, z + wide] for z in (wide, k.L - wide)],
                     about=f"Steel tube {k.design['frame']['end_rail']}. The end walls' rods hook on to it.")
        about = f"{k.panel_kg('floor'):.0f} kg, {k.floor_T * 1e3:.0f} mm of {k.panel['floor_core']}."
        for i in range(k.rows):
            self.add("Floor panel", 3, "panel", [[0, self.under, self.seams[i], k.B, self.floor, self.seams[i + 1]]], [[x, 0, 0] for x in (0, k.B)], about)
        if not k.pressed:
            self.edge(3, self.under, self.floor, [[0.0, 0.0, 0.0], [k.B, 0.0, 0.0]], "Folded steel over the floor panels' outer edges. It hands the walls' load past the foam, and the pins hook into it.")

    def edge(self, stage, low, high, slopes, about):
        """Folded steel over the outer edges of the floor or the roof. slopes: for each half where it begins (x), how much higher that is, and how much it rises to its other end."""
        k, t, lip = self.k, 0.004, 0.04
        out = [[-t, low - t, -t, 0, high + t, k.L + t], [k.W, low - t, -t, k.W + t, high + t, k.L + t]]
        lean = slopes[0][2] / k.B
        out.extend([[0, high, -t, lip, high + t, k.L + t, lip * lean], [k.W - lip, high + lip * lean, -t, k.W, high + t + lip * lean, k.L + t, -lip * lean]])
        for x, up, rise in slopes:
            out.extend([[x, low + up - t, z, x + k.B, high + up + t, z + t, rise] for z in (-t, k.L)])
        self.add("Steel edge", stage, "steel", out, about=about)

    # 4: the walls
    def under_roof(self, box):
        """A piece of an end wall that reaches its head follows the roof's slope."""
        k = self.k
        if not self.slanted or abs(box[4] - self.head) > 1e-6:
            return [box]
        up = lambda x: k.fall * min(x, k.W - x)
        cuts = [box[0], k.B, box[3]] if box[0] + 0.001 < k.B < box[3] - 0.001 else [box[0], box[3]]
        return [[cuts[i], box[1], box[2], cuts[i + 1], box[4], box[5], up(cuts[i]), up(cuts[i + 1])] for i in range(len(cuts) - 1)]

    def walls(self):
        k, T, w, door = self.k, self.k.T, self.k.design["windows"], self.k.design["door"]
        plain, glazed, angles = f"{k.panel_kg('wall'):.0f} kg, {T * 1e3:.0f} mm of {k.panel['wall_core']}.", f"{k.window_panel_kg():.0f} kg with its frame. The glass is carried apart.", []
        for p in k.layout():
            wall, a, b, long_wall, window = p["wall"], p["start"], p["start"] + p["width"], p["wall"] in ("left", "right"), p["opening"] == "window"
            near = {"left": 0.0, "right": k.W - T, "near": 0.0, "far": k.L - T}[wall]
            box = [near, self.foot, a, near + T, self.head, b] if long_wall else [a, self.foot, near, b, self.head, near + T]
            along, middle = 2 if long_wall else 0, (a + b) / 2
            if not k.pressed:                                       # a steel angle at the foot and at the head, on the outer face
                tall, out = 0.12 if not long_wall and k.railed else 0.06, near - 0.003 if near == 0 else near + T
                for low in (self.foot, self.head - tall):
                    angles.append([out, low, a + 0.01, out + 0.003, low + tall, b - 0.01] if long_wall else [a + 0.01, low, out, b - 0.01, low + tall, out + 0.003])
            if p["opening"]:
                o, low = w if window else door, self.floor + w["sill"] if window else self.foot
                hole = [middle - o["width"] / 2, middle + o["width"] / 2, low, (low if window else self.floor) + o["height"]]
                rim = [near, hole[2], hole[0], near + T, hole[3], hole[1]] if long_wall else [hole[0], hole[2], near, hole[1], hole[3], near + T]
                self.add("Window panel" if window else "Door panel", 4, "wall", pierced(box, along, hole) if long_wall else [q for piece in pierced(box, along, hole) for q in self.under_roof(piece)],
                         about=glazed if window else "The door is hung in it at the end.", outline=[box, rim] if long_wall else [*self.under_roof(box), rim])
                self.holes.append({"kind": p["opening"], "box": box, "along": along, "hole": hole, "wall": wall})
                continue
            narrow = "" if p["width"] > k.A - 0.001 else f" This one is cut to {p['width']:.2f} m, so that the wall ends at the corner."
            self.add(("Wall panel" if long_wall else "End wall panel") + (" at a corner" if p["corner"] else ""), 4, "wall", [box] if long_wall else self.under_roof(box), about=plain + narrow)
            if long_wall and not p["corner"]:
                self.free.append([near, a, b])
        self.add("Steel angle", 4, "steel", angles, about=f"{CATALOG['finish']['rivets']} rivets a metre on the panel's outer skin. Pins go through it into the floor's and the roof's steel edge.")
        if k.rise > 0.1 and not k.pinned:
            for near in (0.0, k.L - T):
                self.add("Triangle over an end wall", 4, "wall", [[0, self.head, near, k.B, self.head + 0.005, near + T, 0, k.rise], [k.B, self.head, near, k.W, self.head + 0.005, near + T, k.rise, 0]])

    # 5: what carries the roof in the middle
    def middle(self):
        k, ridge, tube, wide, tie = self.k, self.ridge, self.k.beam_wide, self.k.post_wide / 2, self.k.tie_wide
        if k.tied:
            pieces = [[-0.03, self.eaves - tie, z - tie / 2, k.W + 0.03, self.eaves, z + tie / 2] for z in self.seams[1:-1]]
            if k.pinned:
                pieces.extend([[-0.03, self.eaves - tie, z, k.W + 0.03, self.eaves, z + tie] for z in (-0.02 - tie, k.L + 0.02)])
            self.add("Tie across", 5, "steel", pieces, about=f"Steel tube {k.design['frame']['tie']}, {k.W * k.tie['kg']:.0f} kg. It keeps the two slopes from sliding apart.")
            return
        held = self.stands if k.design["frame"]["end_posts"] else self.stands[1:-1]
        self.add("Middle post", 5, "steel", [[-wide, self.floor, -wide, wide, ridge - tube, wide]], [[k.B, 0, z] for z in held], f"Steel tube {k.design['frame']['post']}, {k.post_long:.2f} m. It brings the roof's snow down to a screw.")
        ends = "" if k.design["frame"]["end_posts"] else " Its ends lie in pockets of the end walls."
        for i in range(k.tubes // k.lines):
            self.add("Middle beam", 5, "steel", [[k.B - tube / 2, ridge - tube, max(0.04, i * k.S), k.B + tube / 2, ridge, min(k.L - 0.04, (i + 1) * k.S)]], about=f"Steel tube {k.design['frame']['beam']}, the same as the base.{ends}")

    # 6: the roof
    def roof(self):
        k = self.k
        about = f"{k.panel_kg('roof'):.0f} kg, {k.roof_T * 1e3:.0f} mm of {k.panel['roof_core']}. It falls {k.rise * 100:.0f} cm from the middle to the wall."
        for x, y, up in self.slopes:
            for i in range(k.rows):
                self.add("Roof panel", 6, "roof", [[x, y, self.seams[i], x + k.B, y + self.thick, self.seams[i + 1], up]], about=about)
        if not k.pressed:
            self.edge(6, self.eaves, self.eaves + self.thick, [[0.0, 0.0, k.rise], [k.B, k.rise, -k.rise]], "Folded steel over the roof panels' outer edges. The plates over the rods hook into it.")
        top = self.ridge + self.thick
        if k.studs:
            inland, coast = k.stud_joints("inland"), k.stud_joints("coast")
            for i in range(len(self.seams)):
                where, z = belongs(inland, coast, i), min(max(self.seams[i], 0.06), k.L - 0.06)
                if where != "nowhere":
                    self.add("Ridge stud", 6, "steel", [[k.B - 0.08, top + 0.004, z - 0.08, k.B + 0.08, top + 0.01, z + 0.08]],
                             about="Stainless M12 on the middle beam. Its plate has a pin for each roof panel that meets there: they keep the roof one stiff plate.", only=where)
        if not k.covered:
            lean, wide = k.fall, 0.17
            self.add("Ridge cap", 6, "roof", [[k.B - wide, top - wide * lean + 0.03, -0.006, k.B, top - wide * lean + 0.034, k.L + 0.006, wide * lean], [k.B, top + 0.03, -0.006, k.B + wide, top + 0.034, k.L + 0.006, -wide * lean]],
                     about="Folded steel over the ridge, clicked on over the studs.")

    # 7: what holds the roof down and the walls square
    def holding(self):
        k, r = self.k, max(0.006, sqrt(self.k.rod["area"] / pi) / 1e3)
        low, name, layout = self.base + k.beam_wide / 2, k.design["frame"]["rod"], k.layout()
        inland, coast = k.rod_joints("inland"), k.rod_joints("coast")
        about = f"{name.split(' ')[0]} steel{', class 8.8' if name.endswith('strong') else ''}, from the eaves to the base. It holds the roof down in a storm" + (" and keeps the walls from tipping." if k.railed else ".")
        for wall in ("left", "right", "near", "far"):
            starts, long_wall = [p["start"] for p in layout if p["wall"] == wall], wall in ("left", "right")
            at = [0.06, *starts[1:], k.L - 0.06] if long_wall else starts[1:]
            for i in range(len(at)):
                v, where = at[i], belongs(inland, coast, i) if long_wall else ""
                if where == "nowhere":
                    continue
                out = -0.02 if wall in ("left", "near") else (k.W if long_wall else k.L) + 0.02
                top = self.eaves + self.thick + (k.fall * min(v, k.W - v) if not long_wall else 0)
                x, z, way = out if long_wall else v, v if long_wall else out, 1 if out < 0 else -1
                self.add("Upright rod", 7, "rod", [[x, z, low, top + 0.02, r]], about=about, only=where)
                if k.pinned:
                    a, b = min(-0.02 * way, 0.1 * way), max(-0.02 * way, 0.1 * way)
                    self.add("Plate over a rod", 7, "steel", [[x + a, top + 0.004, z - 0.05, x + b, top + 0.012, z + 0.05] if long_wall else [x - 0.05, top + 0.004, z + a, x + 0.05, top + 0.012, z + b]],
                             about="Folded steel, 5 mm. Two pins go into the steel edges of the two roof panels beside it, so they cannot slide along each other. One nut on disc springs keeps it tight.", only=where)
        walls, both = k.design["end_walls"], k.design["end_walls"]["plates_inland"] and k.design["end_walls"]["plates_coast"]
        crossing = [[x, y, z, x + 3 * k.A, y + 0.018, z + 0.018, up] for x, z in ((0.0, -0.05), (k.W - 3 * k.A, k.L + 0.032)) for y, up in ((self.foot, k.H), (self.head, -k.H))]
        for site in SITES:
            if walls["plates_" + site] and not (both and site == "coast"):
                high = self.foot + 0.65 * k.H
                self.add("Plate between end wall panels", 7, "steel", [[p["start"] - 0.09, high - 0.03, z, p["start"] + 0.09, high + 0.03, z + 0.006] for p in layout if p["wall"] == "near" and p["start"] > k.A for z in (-0.009, k.L + 0.003)],
                         about="Two pins across a joint of an end wall: its panels then tip together, not one by one.", only="" if both else site)
            if walls["rods_" + site]:
                self.add("Diagonal rod", 7, "rod", crossing, about="M10 steel rod across three panels of an end wall. At the door's end it crosses the door: not solved yet.", only=site)
        if not k.pinned:
            y, t = self.eaves - 0.07, self.thick
            self.add("Eaves rail", 7, "steel", [[-0.03, y, -0.03, 0, self.eaves + t, k.L + 0.03], [k.W, y, -0.03, k.W + 0.03, self.eaves + t, k.L + 0.03],
                                                *[[x, start - 0.07, z, x + k.B, start + t, z + 0.03, up] for z in (-0.03, k.L) for x, start, up in self.slopes]], about="Folded steel. The upright rods hang on it.")

    # 8: closing it
    def closing(self):
        k, d, own, over = self.k, self.k.design, self.k.design["windows"], 0.05
        board = d["roof"]["extra_board"]
        if board:
            self.add("Foam board", 8, "foam", [[x, y + self.thick, 0, x + k.B, y + self.thick + board, k.L, up] for x, y, up in self.slopes], about=f"{board * 1e3:.0f} mm of foam board under the roof cover.")
        if k.covered:
            low, lean = self.eaves + self.thick + board, k.rise / k.B
            self.add("Roof cover", 8, "roof", [[-over, low - over * lean, -over, k.B, low - over * lean + 0.012, k.L + over, k.rise + over * lean], [k.B, low + k.rise, -over, k.W + over, low + k.rise + 0.012, k.L + over, -k.rise - over * lean]],
                     about="One sheet over the whole roof, held by battens at the edges.")
        if k.pressed:
            low, high = self.base, self.base + 0.25
            self.add("Skirt", 8, "skirt", [[-0.012, low, -0.012, 0, high, k.L + 0.012], [k.W, low, -0.012, k.W + 0.012, high, k.L + 0.012], [0, low, -0.012, k.W, high, 0], [0, low, k.L, k.W, high, k.L + 0.012]],
                     about="Folded steel round the foot, against rain and wind under the wall.")
        else:
            pieces, t, wide = [], 0.006, 0.09
            for x, z in ((0.0, 0.0), (k.W, 0.0), (0.0, k.L), (k.W, k.L)):
                a, b = (x - t, x) if x == 0 else (x, x + t), (z - t, z) if z == 0 else (z, z + t)
                pieces.append([a[0], self.foot, z if z == 0 else z - wide, a[1], self.head, z + wide if z == 0 else z])
                pieces.append([x if x == 0 else x - wide, self.foot, b[0], x + wide if x == 0 else x, self.head, b[1]])
            self.add("Corner cover", 8, "wall", pieces, about="Folded steel over the corner's seam.")
        opens = "It swings open." if own["opens"] >= 1 else "The glass is fixed." if own["opens"] <= 0 else f"{own['opens']:.0%} of its width opens."
        for hole in self.holes:
            box, along, gap = hole["box"], hole["along"], hole["hole"]
            if hole["kind"] == "window":
                self.add("Window", 8, "glass", [filling(box, along, gap, 0.04)], about=f"{own['width']:g} × {own['height']:g} m, {own['u']:g} W/m²K. {opens}")
                self.add("Window", 8, "frame", framed(box, along, gap))
                if own["shade"] > 0:
                    x, hang = -0.07 if hole["wall"] == "left" else k.W + 0.05, min(1.0, k.blind())
                    self.add("Outside blind", 8, "blind", [[x, gap[3] + 0.06 - hang * (own["height"] + 0.1), gap[0] - 0.02, x + 0.02, gap[3] + 0.06, gap[1] + 0.02]], about=f"It keeps {own['shade']:.0%} of the sun out.")
            else:
                self.add("Door", 8, "door", [filling(box, along, gap, 0.05)], about=f"{d['door']['width']:g} × {d['door']['height']:g} m.")
                self.add("Door", 8, "frame", framed(box, along, gap))
        self.add("Floor boards", 8, "wood", [[k.T, self.floor, k.T, k.W - k.T, self.floor + BOARDS, k.L - k.T]], about="Loose plywood with vinyl on it.")
        under = self.eaves + k.rise / 2
        if d["fire"]["alarms"]:
            self.add("Smoke alarm", 8, "white", [[k.B / 2, k.L / 2, under - 0.04, under, 0.06]], about="One in every room.")
        if d["fire"]["extinguishers"]:
            self.add("Fire extinguisher", 8, "red", [[k.W - k.T - 0.3, k.L - k.T - 0.2, self.floor + BOARDS, self.floor + 0.5, 0.075]], about="Beside the door.")

    # what connects it: power, water, sewage, air
    def services(self):
        k, s, low = self.k, self.k.design["services"], self.floor + BOARDS
        x, z, bottom = k.T + 0.55, k.A * 1.5, self.under - 0.012            # the hatch, in the second floor panel of the left row
        self.add("Service hatch", 3, "white", [[x - 0.2, bottom, z - 0.17, x + 0.2, self.under, z + 0.17]], about="Glass fibre, set into one floor panel in the factory. Water, sewage and power come in here: no panel is cut on site.")
        self.add("Water pipe", 8, "pipe", [[x - 0.1, z, -0.6, bottom, s["riser_pipe"] / 2 + s["riser_insulation"]]],
                 about="One hose coupling. A valve empties the pipe by itself before it can freeze." if s["riser_drains_itself"] else "One hose coupling, foam round the pipe. Without power it freezes in a long winter night.")
        if s["sewage"] == "drain":
            self.add("Drain", 8, "drain", [[x + 0.1, z, -0.6, bottom, 0.05]], about="100 mm, joined with a rubber coupling. It falls 1 in 80 to the sewer by itself.")
        else:
            self.add("Drain", 8, "drain", [[x + 0.0, 0.0, z - 0.2, x + 0.4, 0.3, z + 0.2], [x + 0.1, z, 0.3, bottom, 0.05], [x + 0.36, z, -0.4, 0.05, 0.02]], about="A pump box under the floor and a thin hose: it needs no fall.")
        self.add("Power cable", 8, "red", [[x, z + 0.12, -0.05, bottom, 0.016]], about="One cable with a 32 A plug.")
        t, a, b = 0.022, k.T, k.L - k.T
        if s["wiring"] == "plug-in skirting":
            self.add("Skirting with sockets", 8, "white", [[k.T, low, a, k.T + t, low + 0.09, b], [k.W - k.T - t, low, a, k.W - k.T, low + 0.09, b], [k.T + t, low, a, k.W - k.T - t, low + 0.09, a + t]],
                     about="A skirting duct whose pieces plug into each other, with sockets in it. No wire runs in any panel.")
        else:
            self.add("Sockets", 8, "white", [[k.T, low + 0.3, v * k.L - 0.04, k.T + 0.012, low + 0.38, v * k.L + 0.04] for v in (0.2, 0.5, 0.8)], about="Wires run in tubes in the panels: an electrician pulls them on site.")
        if self.free:
            near, a, b = self.free[-1]
            v, inside, face = (a + b) / 2, near + k.T if near == 0 else near - 0.18, 0.0 if near == 0 else k.W
            if s["cooling"] == "one-piece cooler":
                self.add("Air conditioner", 8, "white", [[inside, low + 0.15, v - 0.48, inside + 0.18, low + 0.7, v + 0.48], *[[face - 0.01, low + 0.5, u - 0.08, face + 0.01, low + 0.66, u + 0.08] for u in (v - 0.3, v + 0.3)]],
                         about="One piece on the inside of the wall, with two sleeves of 150 mm through the panel. Nobody has to fill refrigerant.")
            else:
                away = -0.45 if near == 0 else k.W + 0.1
                self.add("Air conditioner", 8, "white", [[inside, self.head - 0.45, v - 0.4, inside + 0.18, self.head - 0.15, v + 0.4], [away, 0.05, v - 0.4, away + 0.35, 0.65, v + 0.4]],
                         about="Two units. A fitter makes up and fills the pipes between them at every move.")
            near, a, b = self.free[0]
            v = (a + b) / 2
            self.add("Fan", 8, "white", [[near - 0.03, self.head - 0.42, v - 0.11, near + k.T + 0.03, self.head - 0.2, v + 0.11]], about=f"{s['fan']:g} m³ of fresh air an hour. It gives back {s['heat_recovery']:.0%} of the heat.")

    # what is not the house
    def guests(self):
        k, goal = self.k, self.world["goal"]
        deep, people = goal["snow"] * 1e3 / 9.81 / SNOW, round(goal["floor_load"] * 1e3 / 9.81 / PERSON * k.A * k.B)
        lift = self.thick + k.design["roof"]["extra_board"] + 0.04
        self.add("Snow", 0, "snow", [[x, y + lift, 0, x + k.B, y + lift + deep, k.L, up] for x, y, up in self.slopes], view="snow", about=f"{deep:.1f} m of old, settled snow.")
        front = people // 2
        spots = [*[[k.B * (i + 0.5) / front, k.A * 0.27] for i in range(front)], *[[k.B * (i + 0.5) / (people - front), k.A * 0.73] for i in range(people - front)]]
        self.add("Person", 0, "person", person(False), [[x + a, self.floor, i * k.A + b] for x in (0, k.B) for i in range(floor(k.L / k.A + 1e-6)) for a, b in spots], view="floor_load",
                 about=f"That much is {people} people on every floor panel, {people * k.floor_panels} in all.")
        self.add("Person", 0, "person", person(), [[k.B + 0.5, 0, k.L + 1.6], [k.B + 1.4, 0, k.L + 1.9]], view="parts", about="1.72 m tall, for scale.")


# ---- a design whose strength was calculated elsewhere: its file says what it looks like

def recorded(drawing):
    out = []
    for p in drawing["part"]:
        at, about = p.get("at", [[0, 0, 0]]), p.get("about", "")
        if "opening" in p:
            box, along, hole, kind = p["box"], p["along"], p["opening"], p["fill"]
            out.append(part(p["name"], p["stage"], p["look"], pierced(box, along, hole), at, about, [box]))
            out.append(part(kind, p["stage"], "door" if kind == "Door" else "glass", [filling(box, along, hole, 0.04)], at))
            out.append(part(kind, p["stage"], "frame", framed(box, along, hole), at))
        else:
            out.append(part(p["name"], p["stage"], p["look"], p["pieces"], at, about))
    if "people" in drawing:
        out.append(part("Person", 0, "person", person(), drawing["people"], "1.72 m tall, for scale.", view="parts"))
    return out


def parts(design, world):
    """Every part of a design, or none if nobody has drawn it."""
    if design["kind"] == "kit":
        return Drawing(Kit(design), world).parts
    return recorded(design["drawing"]) if "drawing" in design else []


def stages(design, world):
    """[{name, about, hours}] for each step of building it; hours for two people, None if nobody has worked them out."""
    if design["kind"] != "kit":
        return [{"name": s["name"], "about": s["about"], "hours": None} for s in design["drawing"]["stage"]] if "drawing" in design else []
    k = Kit(design)
    took = {name: v / 60 for name, v in minutes_up(k, world).items()}
    took["anchors in"] = hours(k, world)["anchors in"]
    lines = [
        ["Ground screws", f"Three lines of screws, one every {k.S:.2f} m. Nothing is dug, nothing is poured.", ["unload and sort", "anchors in"]],
        ["Base tubes", "Three lines of steel tube on the screws, levelled" + (", and one tube under each end wall." if k.railed else "."), ["base tubes, levelled"]],
        ["Floor", "Floor panels across the tubes, two abreast." + (" Pins on the tubes put each one in its place." if k.pinned else ""), ["floor panels"]],
        ["Walls", "The wall panels stand on the floor's edge" + (". They come with their caps and steel angles." if k.pinned else ", on a strip. One narrower panel in each wall turns the corner."), ["strips at foot and head", "wall panels"]],
        ["Ties across the eaves" if k.tied else "Posts and beam", "A steel tube across the house at every joint. No post stands in the room." if k.tied else "Posts down the middle and a beam on them, of the same tube as the base.", ["posts and beam"]],
        ["Roof", f"Roof panels, wound up with a hand-cranked lift. They fall {k.rise * 100:.0f} cm from the middle to both sides." + (" Studs and a cap close the ridge." if k.studs else ""), ["roof panels", "ridge studs and cap"]],
        ["Rods" if k.pinned else "Bolts and rods", "Upright rods, one nut each. They hold the roof down and the walls square." + (" A windy site gets one at every joint." if k.ties < 2 * len(k.rod_joints("coast")) + 2 * (k.end - 1) else "") if k.pinned else "Bolts through roof and floor, an eaves rail, and a rod down to the base at every wall joint.",
         ["upright rods", "through-bolts", "eaves rail and tie rods"]],
        ["Windows, door, connections", ("One roof cover in one piece, the skirt, windows" if k.pressed else "Windows") + ", door and loose floor boards. Water, sewage and power come in through the hatch.",
         ["roof board", "roof cover", "skirt", "windows and door", "floor boards, last checks"]]]
    return [{"name": name, "about": about, "hours": sum(took.get(line, 0) for line in own)} for name, about, own in lines]


# ---- views: what the page can show on the house

ENDS = ["End wall panel", "End wall panel at a corner", "Door panel"]
CORNERS = ["Wall panel at a corner", "End wall panel at a corner"]
STORM = {"Wall panel at a corner: skin": CORNERS, "Wall panel at a corner: foam": CORNERS, "Panel strips beside a window: skin": ["Window panel"], "Panel strips beside the door: skin": ["Door panel"], "Cam locks along the roof's seams": ["Roof panel"],
         "Rivets at the walls' heads and feet": ["Steel angle"], "Pins at the roof panels' corners": ["Ridge stud", "Plate over a rod"], "Roof bolts M10, sideways": ["Roof panel"], "Roof panel in a storm: skin": ["Roof panel"],
         "Diagonal rods M10 in the end walls": ["Diagonal rod"], "Pins between the end walls' panels": ["Plate between end wall panels"], "End walls, held square by their rods": ["Upright rod"], "End walls, held square by their panels": ENDS,
         "Tubes under the end walls": ["Tube under an end wall"], "End wall panel's foot, pressed at a corner": ENDS, "Steel edge of the roof, between two rods": ["Steel edge"], "Steel edge of the roof, pulled by its pins": ["Steel edge"], "Rivets of the roof's steel edge": ["Steel edge"],
         "Ridge studs": ["Ridge stud"], "Ties across the eaves, pressed": ["Tie across"], "Corner anchors, pulled": ["Corner screw"], "Middle anchors, pulled": ["Middle screw"], "Anchors, pushed sideways": SCREWS, "Tie rod": ["Upright rod"]}
SNOWED = {"Roof panel: skin": ["Roof panel"], "Roof panel: foam, for weeks": ["Roof panel"], "Roof panel, against a tested one": ["Roof panel"], "Pins that hand the thrust to the ties": ["Plate over a rod"],
          "Ties across the eaves, pulled": ["Tie across"], "Rivets that hand the thrust to the ties": ["Steel edge"], "Wall panel, pressed by the roof": WALLS, "Long wall over the last ground screw": WALLS, "Steel edge of the floor, under a wall": ["Steel edge"],
          "Steel edge of the roof, on a wall": ["Steel edge"], "End wall under the middle beam's end": ENDS, "Strip beside the door, under the middle beam's end": ["Door panel"], "Middle beam": ["Middle beam"], "Middle post": ["Middle post"]}
CROWD = {"Floor panel: skin": ["Floor panel"], "Floor panel: foam": ["Floor panel"], "Middle base tube": ["Middle base tube"]}
HEAT = {"panels": [*WALLS, "Roof panel", "Floor panel"], "walls": WALLS, "roof": ["Roof panel"], "floor": ["Floor panel"], "windows and door": ["Window", "Door"], "sun through glass": ["Window"], "warmth through glass": ["Window"],
        "fresh air": ["Fan"], "fresh air and leaks": ["Fan"]}
WIRES = {"power": ["Power cable"], "water": ["Water pipe"], "sewage": ["Drain"], "cooling": ["Air conditioner"], "air": ["Fan"], "wiring": ["Skirting with sockets", "Sockets"]}


def drawn_for(links, label):
    """The parts that a line of a view's detail is about. The line about the tie rods also names their size."""
    return links.get("Tie rod" if label.startswith("Tie rod") else label, [])


def views(design, world):
    """Each view of the house.

    id      "parts", or the target whose detail it paints
    links   for each line of that detail, the parts it is about
    scale   "share" of a part's strength, the worst line counts; "kW" of heat or "hours" of work, the lines add up
    set     the anchors to draw
    bare    parts drawn as lines only, so that one can see past them
    case    the load case of whole.py that is the same thing in finite elements
    """
    goal, w, s, loads, ways = world["goal"], world["winter"], world["summer"], world["loads"], design["services"]
    roof = design.get("roof", {})
    denser = roof.get("fixing") == "pins" and roof.get("held_by") == "posts" and roof.get("rod_every_inland") == 2 and roof.get("rod_every_coast") == 1
    skin = ["Roof cover", "Foam board", "Skirt", "Ridge cap", "Corner cover"]
    shell = [*WALLS, *skin, "Window", "Door", "Eaves rail", "Outside blind", "Steel angle", "Fan", "Air conditioner", "Upright rod", "Triangle over an end wall", "Plate between end wall panels", "Skirting with sockets", "Floor boards"]
    storm = "with a window broken. The wind pushes on a long wall, sucks at the roof and presses from inside."
    return [
        {"id": "parts", "name": "Parts", "scale": "", "set": "inland", "links": {}, "bare": [], "about": ""},
        {"id": "gust_inland", "name": "Storm", "scale": "share", "set": "inland", "links": STORM, "bare": skin, "case": "storm", "about": f"A {goal['gust_inland']:g} m/s gust {storm}"},
        {"id": "gust_coast", "name": "Sea storm", "scale": "share", "set": "coast", "links": STORM, "bare": skin, "case": "storm",
         "about": f"A {goal['gust_coast']:g} m/s gust {storm} The coast set has longer screws, more of them at the corners{' and a rod at every joint' if denser else ''}."},
        {"id": "snow", "name": "Snow", "scale": "share", "set": "inland", "links": SNOWED, "bare": shell, "case": "snow", "about": f"{goal['snow']:g} kPa of snow: {goal['snow'] * 1e3 / 9.81 / SNOW:.1f} m of old, settled snow that lies for weeks."},
        {"id": "floor_load", "name": "Crowd", "scale": "share", "set": "inland", "links": CROWD, "bare": [*shell, "Roof panel", "Middle beam", "Middle post", "Tie across", "Ridge stud", "Plate over a rod"], "case": "crowd",
         "about": f"{goal['floor_load']:g} kPa of people, and {loads['fittings']:g} of kitchen, bathroom and furniture."},
        {"id": "quake", "name": "Earthquake", "scale": "share", "set": "inland", "links": STORM, "bare": skin, "case": "earthquake across", "about": f"{loads['quake']:.0%} of the house's weight pushes it sideways."},
        {"id": "cold_night", "name": "Cold night", "scale": "kW", "set": "inland", "links": HEAT, "bare": [*skin, "Eaves rail"], "about": f"{w['inside']} °C inside, −{-w['outside']} °C outside: where the heat goes."},
        {"id": "hot_day", "name": "Hot day", "scale": "kW", "set": "inland", "links": HEAT, "bare": [*skin, "Eaves rail"], "about": f"{s['hottest']} °C, a clear July sky, the house turned the worst way to the sun: where the heat comes from."},
        {"id": "hookup_hours", "name": "Connections", "scale": "hours", "set": "inland", "links": {CATALOG["connect"][ways[way]]["name"]: names for way, names in WIRES.items()},
         "bare": [*WALLS, *skin, "Roof panel", "Steel angle", "Steel edge", "Window", "Door", "Upright rod", "Plate over a rod", "Floor boards", "Outside blind", "Eaves rail"], "about": "Everything that has to be connected at a move, and the work it takes."}]
