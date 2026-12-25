"""A house of insulated panels: from its design file to counts, sizes, parts and weights.

Panels stand side by side as walls and lie two abreast as floor and roof. Three lines of steel tube on ground anchors carry
the floor. The roof rests on the long walls and, down the middle, either on a beam on posts or on itself: two slopes that lean
on each other, with a tube across at the eaves that keeps them from sliding apart. Rods from the eaves to the base hold
everything down. Weights, hours and prices are for the inland set of anchors and rods.
Metres, kilograms, kN and kPa unless a name says otherwise.
"""
from math import ceil, floor, pi, sqrt

from .catalog import CATALOG

STEEL, FOAM_BOARD = 7850, 40        # kg/m3
PAINT = 0.04                        # kg/m2 on a skin
STRIP = 0.008                       # joint strip under and over the walls
BOARDS = 0.014                      # loose floor boards: 12 mm plywood with 2 mm vinyl
DRY = 0.07                          # a roof of ribbed panels keeps rain out by itself from this fall on; a flatter one needs a cover
NARROW = 0.30                       # m: a panel can be cut down to this, not further
FRAME_KG, SECOND_SKIN = 1.85, 0.001 # glass-fibre frame round an opening, kg/m; extra steel skin beside it, m
GLAZING_KG = 40 / (0.85 * 1.25)     # triple glazing with its sash, kg/m2
DOOR_KG = 42                        # with its frame
COVER_KG = 1.1                      # of the roof cover's sheet, kg/m2

# Square steel tubes, KS D 3568: kg/m, moment of inertia cm4, section modulus cm3, area cm2
TUBES = {"50x50x2.3": [3.34, 15.9, 6.34, 4.252], "75x75x3.2": [7.01, 75.5, 20.1, 8.927], "100x100x3.2": [9.52, 187, 37.5, 12.13],
         "100x100x4.5": [13.1, 249, 49.9, 16.67], "125x125x3.2": [12.0, 376, 60.1, 15.33], "125x125x4.5": [16.6, 506, 80.9, 21.17]}
# What can be bought, as far as this project knows. Outside it a design fails to load: name the product here and widen the range.
ON_SALE = {"panel": {"width": [0.6, 1.2], "wall": [0.05, 0.3], "roof": [0.05, 0.3], "floor": [0.05, 0.3], "skin": [0.0004, 0.001]},         # first: a slip in a wall's thickness widens the house too
           "house": {"length": [3.0, 14.0], "width": [3.0, 5.9], "wall": [2.0, 3.0], "clearance": [0.15, 1.0]},
           "windows": {"u": [0.7, 3.0], "sun": [0.25, 0.7], "opens": [0, 1], "shade": [0, 0.9]}, "door": {"u": [0.7, 3.0]}, "services": {"heat_recovery": [0, 0.9]},
           "roof": {"extra_board": [0, 0.2], "fall": [0.02, 0.6]}, "frame": {"spacing": [0.9, 3.5]}}
FOAM_ON_SALE = {"core_conductivity": [0.018, 0.045], "rail_conductivity": [0.03, 0.2], "rail_density": [100, 700]}
WAYS = ("power", "water", "sewage", "cooling", "air", "wiring")          # settings of [services] that name a way to connect
ANCHORS = {"shaft": [0.06, 0.14], "wall": [0.003, 0.008], "helix": [0.1, 0.4], "length": [1.0, 3.5]}      # ground screws a small machine can drive


def named(table, name, what):
    """A product by its name."""
    if name not in table:
        raise ValueError(f"no {what} is called {name}; there are {', '.join(table)}")
    return table[name]


def tube(size):
    kg, inertia, modulus, area = named(TUBES, size, "steel tube (home/kit.py)")
    return {"kg": kg, "inertia": inertia, "modulus": modulus, "area": area}


def within(where, values, limits, about):
    for name, (low, high) in limits.items():
        if name in values and not low <= values[name] <= high:
            raise ValueError(f"{where}.{name} = {values[name]:g}: {about} run from {low:g} to {high:g} (home/kit.py)")


class Part:
    """fitted: done in the factory, so nobody handles it at a move."""
    def __init__(self, name, count, materials, fitted=False):
        self.name = name
        self.count = count
        self.fitted = fitted
        self.materials = materials                              # kg by material
        self.kg = sum(materials.values())


class Kit:
    def __init__(self, design):
        self.design = design
        for table, limits in ON_SALE.items():
            within(table, design[table], limits, "known products")
        for site in ("inland", "coast"):
            for line in ("edge", "middle"):
                kind = design["anchors"][site][line]
                within("anchors." + kind, design["anchors"][kind], ANCHORS, "ground screws")
        for way in WAYS:
            named(CATALOG["connect"], design["services"][way], "way to connect in catalog.toml")
        named({"posts": 1, "ties": 1}, design["roof"]["held_by"], "way to hold the roof")
        house = design["house"]
        self.panel = design["panel"]
        self.cores = {role: {**named(CATALOG["core"], self.panel[role + "_core"], "panel core in catalog.toml"), **self.panel} for role in ("wall", "roof", "floor")}       # the design's own values win
        for role, core in self.cores.items():
            within("panel." + role + "_core", core, FOAM_ON_SALE, "known products")
        self.pressed = self.cores["wall"]["made"] == "press"
        if any((core["made"] == "press") != self.pressed for core in self.cores.values()):
            raise ValueError("pressed panels and panels from the line do not fit each other")
        self.A, self.skin = self.panel["width"], self.panel["skin"]
        self.W, self.L, self.H = house["width"], house["length"], house["wall"]           # outside, across and along; the walls' height
        self.B = self.W / 2                                     # floor and roof panels reach from a long wall to the middle
        self.T, self.roof_T, self.floor_T = self.panel["wall"], self.panel["roof"], self.panel["floor"]
        self.perimeter = 2 * (self.W + self.L)
        frame, roof = design["frame"], design["roof"]
        self.fall = roof["fall"]
        self.rise = self.fall * self.B
        self.slope = self.B * sqrt(1 + self.fall ** 2) if self.fall > 0.05 else self.B    # length of a roof panel
        self.tied = roof["held_by"] == "ties"
        if self.tied and self.fall < 0.15:
            raise ValueError("a roof held by ties needs a fall of 0.15 or more: flatter, the ties pull too hard")
        self.pinned = roof["fixing"] == "pins"                  # pins at every corner and one stud at each seam of the ridge; else bolts through the panels
        self.straight = house["corners"] == "straight"          # the long walls run the whole length and the end walls stand between them; else like a pinwheel
        self.wall_rows = [self.L, self.W - 2 * self.panel["wall"]] if self.straight else [self.L - self.panel["wall"], self.W - self.panel["wall"]]      # m of panels in a long wall and in an end wall
        self.covered = self.fall < DRY or self.pressed
        self.S = frame["spacing"]                               # between posts, and between anchors along a line
        self.beam, self.post, self.tie, self.rod = tube(frame["beam"]), tube(frame["post"]), tube(frame["tie"]), named(CATALOG["rod"], frame["rod"], "rod in catalog.toml")
        self.beam_wide, self.post_wide, self.tie_wide = [int(frame[part].split("x")[0]) / 1000 for part in ("beam", "post", "tie")]

        self.seams = self.row(self.L)                           # where the floor's and the roof's panels meet, along the house
        self.kinds = self._kinds()
        self.floor_panels = sum(k["count"] for k in self.kinds if k["role"] == "floor")
        self.roof_panels = sum(k["count"] for k in self.kinds if k["role"] == "roof")
        self.wall_panels = sum(k["count"] for k in self.kinds if k["role"] == "wall")
        self.panels = self.floor_panels + self.roof_panels + self.wall_panels
        self.rows = self.roof_panels // 2
        self.side, self.end = [len(self.row(long)) - 1 for long in self.wall_rows]          # panels in a long wall and in an end wall
        self.stands = floor(self.L / self.S - 1e-6) + 2         # anchors in a line: one every S, and at the far end
        self.posts = 0 if self.tied else self.stands if frame["end_posts"] else self.stands - 2
        pieces = ceil(self.L / self.S - 1e-6)
        self.lines = 3 if self.tied else 4                      # three base lines, and the middle beam
        self.tubes = self.lines * pieces
        self.tube_metres = self.lines * self.L
        self.across = self.rows + (1 if roof["fixing"] == "pins" else -1) if self.tied else 0         # ties, one at every roof joint; with pins also one outside each end wall, between the corner rods
        if roof["rod_every_inland"] not in (1, 2) or roof["rod_every_coast"] not in (1, 2):
            raise ValueError("roof.rod_every_inland and rod_every_coast are 1, a rod at every joint of the long walls, or 2, at every second one")
        self.every = {site: 1 if self.tied or not self.pinned else roof["rod_every_" + site] for site in ("inland", "coast")}
        self.ties = 2 * len(self.rod_joints()) + 2 * (self.end - 1)        # rods from the eaves to the base
        self.bolts = 0 if self.pinned else 4 * self.roof_panels + 2 * self.floor_panels
        self.studs = len(self.stud_joints()) if self.pinned and not self.tied else 0        # on the middle beam, at the ridge
        walls = design["end_walls"]
        self.links = 2 * (self.end - 1) if walls["plates_inland"] else 0                    # pinned plates between the end walls' panels
        self.corner_plates = 2 * (self.roof_panels + self.floor_panels) if self.pinned else 0       # at the inner ends; the steel edge does it at the outer ones
        if self.pinned and self.tied:
            self.corner_plates += 2 * self.roof_panels          # behind the steel edge at the eaves, where the ties pull
        self.link_corners = 4 * self.end if walls["plates_inland"] or walls["plates_coast"] else 0
        self.locks = self.panels * self.panel["locks"] if self.pressed else 0
        self.diagonals = 4 if design["end_walls"]["rods_inland"] else 0
        self.railed = design["end_walls"]["squared_by"] == "rods"
        self.end_rail = tube(frame["end_rail"])                 # under each end wall, if its rods need one

        w = design["windows"]
        self.windows = max(2, self.side - 1) if w["count"] == "auto" else w["count"]
        if w["width"] > self.A - 0.05 or w["sill"] + w["height"] > self.H - 0.1:
            raise ValueError(f"a window of {w['width']:g} x {w['height']:g} m does not fit in a panel of {self.A:g} x {self.H:g} m")
        most = 2 * len(self.wide(self.row(self.wall_rows[0]), w["width"]))
        if self.windows > most:
            raise ValueError(f"{self.windows:.0f} windows do not fit: none may stand in a corner panel, which leaves {most}")
        if not self.wide(self.row(self.wall_rows[1]), design["door"]["width"]):
            raise ValueError(f"a door {design['door']['width']:g} m wide does not fit between the corner panels of an end wall")
        self.window_area, self.door_area = w["width"] * w["height"], design["door"]["width"] * design["door"]["height"]
        self.openings = self.windows + 1
        self.opening_area = self.windows * self.window_area + self.door_area

        T, W, L = self.T, self.W, self.L
        self.inside = (W - 2 * T) * (L - 2 * T)
        self.area_law = (W - T) * (L - T)                       # between the middles of the walls
        self.height_side = self.H + 2 * STRIP - BOARDS
        self.height_middle = self.height_side + self.rise
        self.post_long = self.height_middle - 0.11              # under the beam and its seat
        self.headroom = self.height_side if self.tied else self.height_middle - 0.1     # under the middle beam; the ties lie at the eaves
        self.volume = self.inside * (self.height_side + self.height_middle) / 2
        self.gables = W * self.rise                             # m2 of the triangles over both end walls
        self.wall_area = 2 * (W + L - 4 * T) * (self.H + 0.03) - self.opening_area + (self.gables if self.rise > 0.1 else 0)
        self.joints = {                                         # metres
            "wall": 2 * (self.side - 1 + self.end - 1) * self.H, "roof": L + (self.rows - 1) * W, "floor": L + (self.rows - 1) * W,
            "foot": self.perimeter - design["door"]["width"], "head or corner": self.perimeter + 4 * self.H}

    def row(self, long):
        """Where the panels of a row this long begin and end. A narrower one fills the rest; if nobody can cut one so narrow, the last two share it."""
        full = floor(long / self.A + 1e-6)
        rest = long - full * self.A
        out = [i * self.A for i in range(full + 1)]
        if rest > 0.005:
            if rest < NARROW:
                out[-1] -= (self.A - rest) / 2
            out.append(long)
        return out

    def rod_joints(self, site="inland"):
        """The joints of a long wall, counted from its first corner, where an upright rod stands: its two ends, and every one between them or every second."""
        return [i for i in range(self.side + 1) if i in (0, self.side) or i % self.every[site] == 0]

    def stud_joints(self, site="inland"):
        """The seams of the roof with a ridge stud: all; or, beside its two ends, those without a rod at the eaves. Every roof panel is then pinned at two opposite corners."""
        return [i for i in range(self.rows + 1) if i in (0, self.rows) or self.every[site] == 1 or i % 2 == 1]

    def wide(self, places, opening):
        """The panels of a row that can take an opening this wide: none in a corner."""
        return [i for i in range(1, len(places) - 2) if places[i + 1] - places[i] > opening + 0.04]

    def _kinds(self):
        """Every kind of panel: its role, how many, width, length, thickness."""
        out = []
        for role, count, row, long, thick in (("floor", 2, self.L, self.B, self.floor_T), ("roof", 2, self.L, self.slope, self.roof_T),
                                              ("wall", 2, self.wall_rows[0], self.H, self.T), ("wall", 2, self.wall_rows[1], self.H, self.T)):
            places = self.row(row)
            widths = [places[i + 1] - places[i] for i in range(len(places) - 1)]
            cut = [w for w in widths if w < self.A - 1e-6]
            out.append({"role": role, "count": count * (len(widths) - len(cut)), "width": self.A, "long": long, "thick": thick, "cut": False})
            if cut:
                out.append({"role": role, "count": count * len(cut), "width": cut[-1], "long": long, "thick": thick, "cut": True})
        return out

    def layout(self):
        """Every wall panel: which wall, where it begins along that wall, its width, and what is cut into it. "right" and "left" are the long walls
        (x = width and x = 0), "near" and "far" the end walls (z = 0 and z = length)."""
        out, more = [], (self.windows + 1) // 2
        side, end = self.wall_rows
        late, early = (0.0, self.T) if self.straight else (self.T, 0.0)                     # in a pinwheel each wall starts behind the one before it
        for wall, start, long, windows in (("right", 0.0, side, more), ("left", late, side, self.windows - more), ("near", early, end, 0), ("far", self.T, end, 0)):
            joints, own = self.row(long), self.design["windows"]["width"]
            count, free = len(joints) - 1, self.wide(joints, own)
            glazed = [free[floor((i + 0.5) * len(free) / windows)] for i in range(windows)]
            door = self.wide(joints, self.design["door"]["width"])[0] if wall == "far" else -1
            for i in range(count):
                out.append({"wall": wall, "start": start + joints[i], "width": joints[i + 1] - joints[i], "corner": i in (0, count - 1),
                            "opening": "window" if i in glazed else "door" if i == door else ""})
        return out

    # ---- weights
    def panel_materials(self, role, long, thick, wide):
        """One plain panel, kg by material."""
        p, a, b = self.cores[role], wide, long
        core = thick - 2 * self.skin
        skin = self.skin * STEEL + PAINT
        if not self.pressed:
            f = CATALOG["finish"]
            out = {"line_panel": a * b * (2 * skin + core * p["core_density"]), "gaskets": 2 * (a + b) * 0.06}
            if role == "wall":
                return {**out, "caps": 2 * a * f["cap_kg"], "angles": 2 * a * f["angle_kg"]}
            return {**out, "angles": a * f["channel_kg"], "rails": a * f["block"] * core * (f["block_density"] - p["core_density"])}
        rail, stop = p["rail_width"], p["skin_stop"]
        skins = (a * b + (a - 2 * stop) * (b - 2 * stop)) * skin                            # the inside one stops short of the edges
        inner = (a - 2 * rail) * (b - 2 * rail)
        return {"skins": skins, "foam": inner * core * p["core_density"],
                "rails": (a * b - inner) * core * p["rail_density"] + 2 * (a + b) * stop * 1.3,         # with a plastic face where the skin stops
                "locks": p["locks"] * 0.15, "gaskets": 2 * (a + b) * 2 * 0.06}

    def panel_kg(self, role="wall"):
        """A full panel of the floor, the walls or the roof."""
        long, thick = {"wall": [self.H, self.T], "roof": [self.slope, self.roof_T], "floor": [self.B, self.floor_T]}[role]
        return sum(self.panel_materials(role, long, thick, self.A).values())

    def panel_load(self, role="wall"):
        """Its own weight, kg/m2."""
        return self.panel_kg(role) / (self.A * {"wall": self.H, "roof": self.slope, "floor": self.B}[role])

    def window_panel_kg(self):
        """A panel with a window's opening, frame and second skins; its glass is carried apart."""
        w = self.design["windows"]
        cut = self.window_area * (2 * (self.skin * STEEL + PAINT) + (self.T - 2 * self.skin) * self.cores["wall"]["core_density"])
        return self.panel_kg("wall") - cut + 0.75 * 2 * SECOND_SKIN * STEEL * 1.013 + 2 * (w["width"] + w["height"]) * FRAME_KG

    def cover_kg(self):
        return (self.W + 0.5) * (self.L + 0.5) * COVER_KG

    def pieces_kg(self):
        """What two people carry at a time, kg: a panel of each kind, and everything else that comes in heavy pieces."""
        out = {"wall panel": self.panel_kg("wall"), "floor panel": self.panel_kg("floor"), "roof panel": self.panel_kg("roof"), "window panel, glass apart": self.window_panel_kg(),
               "window": self.window_area * GLAZING_KG, "door": DOOR_KG, "steel tube": self.S * self.beam["kg"]}
        if self.railed:
            out["tube under an end wall"] = self.W * self.end_rail["kg"] + 3
        if self.covered:
            out["roof cover, without its battens"] = self.cover_kg()
        return out

    def panel_total(self):
        """kg of all plain panels by material. A pressed corner panel counts as a whole one; panels from the line by their real size."""
        out = {}
        for k in self.kinds:
            for material, kg in self.panel_materials(k["role"], k["long"], k["thick"], self.A if self.pressed else k["width"]).items():
                out[material] = out.get(material, 0) + kg * k["count"]
        return out

    def parts(self):
        """Everything that is carried, anchors apart."""
        d, out = self.design, []
        w, p, skin, frame = d["windows"], self.cores["wall"], self.skin * STEEL + PAINT, d["frame"]
        hole = self.opening_area * 2 * skin
        core = self.opening_area * (self.T - 2 * self.skin) * p["core_density"]
        out.append(Part("Panels", self.panels, self.panel_total()))
        out.append(Part("less the openings in door and window panels", self.openings, {"skins": -hole, "foam": -core} if self.pressed else {"line_panel": -hole - core}, True))
        out.append(Part("Second skins and frames round the openings", self.openings, {"second_skins": self.openings * 0.75 * 2 * SECOND_SKIN * STEEL * 1.013,
                                                                                    "glass_fibre": self.openings * 2 * (w["width"] + w["height"]) * FRAME_KG}, True))
        if self.rise > 0.1 and self.pinned:                     # cut in the factory: no part of its own
            out.append(Part("The end walls' panels follow the roof's slope", 0, {"line_panel": self.gables * (2 * skin + self.T * p["core_density"])}))
        elif self.rise > 0.1:
            out.append(Part("Triangles over the end walls", 4, {"line_panel": self.gables * (2 * skin + self.T * p["core_density"]), "angles": 2 * self.W * 1.4}))
        out.append(Part("Steel tubes: base lines and middle beam", self.tubes, {"steel": self.tube_metres * self.beam["kg"] + (self.tubes - self.lines) * 2.5}))
        if self.posts:
            out.append(Part("Posts", self.posts, {"steel": self.posts * (self.post_long * self.post["kg"] + 4)}))
        if self.across:
            out.append(Part("Ties across the eaves", self.across, {"steel": self.across * (self.W * self.tie["kg"] + 2 * 1.2)}))
            out.append(Part("Ridge hinge", ceil(self.L / self.A - 1e-6), {"steel": self.L * 3.2}))
        if self.railed:
            out.append(Part("Tubes under the end walls", 2, {"steel": 2 * (self.W * self.end_rail["kg"] + 3)}))
        if not self.pressed:
            out.append(Part("Channels along the outer sides of the end floor and roof panels", 8, {"steel": 2 * (self.W + 2 * self.slope) * CATALOG["finish"]["channel_kg"]}, True))
        own = CATALOG["finish"]
        metres = 2 * self.perimeter + 4 * self.H
        if self.pressed:
            out.append(Part("Glass-fibre strips at foot, head and corners", round(metres / self.B), {"glass_fibre": metres * 1.5}))
        else:
            out.append(Part("Corner covers", 4, {"steel": 4 * self.H * 1.2}))
            if self.railed:
                out.append(Part("The end walls' angles are taller", 0, {"steel": 4 * self.wall_rows[1] * (own["end_angle_kg"] - own["angle_kg"])}))
        if self.pinned:
            out.append(Part("Plates with pins over the rods, and pins on the base", self.ties, {"steel": self.ties * own["plate_kg"] + 3 * (self.rows + 1) * own["pin_kg"]}))
            out.append(Part("Corner plates in the panels", self.corner_plates + self.link_corners, {"steel": self.corner_plates * own["corner_kg"] + self.link_corners * own["link_corner_kg"]}, True))
        else:
            out.append(Part("Eaves rail", round(self.perimeter / self.B), {"steel": self.perimeter * 4.0}))
        out.append(Part("Upright rods", self.ties, {"steel": self.ties * self.rod_kg()}))
        if self.bolts:
            out.append(Part("Bolts through floor and roof panels", self.bolts, {"stainless": self.bolts * 0.16}))
        if self.links:
            out.append(Part("Plates between the end walls' panels", self.links, {"steel": self.links * own["link_kg"]}))
        if self.studs:
            out.append(Part("Ridge studs with their plates", self.studs, {"steel": self.studs * own["stud_plate_kg"], "stainless": self.studs * own["stud_kg"]}))
        if d["end_walls"]["rods_inland"]:
            out.append(Part("Diagonal rods in the end walls", 4, {"steel": 4 * 3.5}))
        if self.covered:
            out.append(Part("Roof cover with battens", 1, {"cover": self.cover_kg(), "steel": self.perimeter * 0.5}))
        else:
            out.append(Part("Ridge cap and edge trims", ceil(self.L / 2.4 - 1e-6), {"steel": self.L * (2.6 if self.pinned else 4.7) + self.perimeter * 1.2}))
        if d["roof"]["extra_board"]:
            out.append(Part("Foam board under the roof cover", ceil(self.W * self.L / 2.88), {"board": self.W * self.L * d["roof"]["extra_board"] * FOAM_BOARD}))
        if self.pressed:                                        # the channels of the other panels end in a drip edge and need no skirt
            out.append(Part("Skirt and wedges", round(self.perimeter / self.B), {"skins": self.perimeter * 0.25 * 5.6, "foam": 7}))
        out.append(Part("Loose floor boards", self.floor_panels, {"plywood": self.inside * 7.8, "vinyl": self.inside * 2.6}))
        out.append(Part("Windows, carried apart", self.windows, {"glazing": self.windows * self.window_area * GLAZING_KG}))
        out.append(Part("Door", 1, {"glazing": DOOR_KG}))
        out.append(Part("Service hatch in one floor panel", 1, {"glass_fibre": 2.6, "foam": 0.8, "skins": 1.6}, True))
        if d["services"]["riser_drains_itself"]:
            out.append(Part("Valve that empties the water pipe", 1, {"steel": 3}))
        if w["shade"] > 0:
            out.append(Part("Outside blinds", self.windows, {"blinds": self.windows * 4.0 * self.blind()}))
        if d["fire"]["alarms"] or d["fire"]["extinguishers"]:
            out.append(Part("Smoke alarms and extinguishers", d["fire"]["alarms"] + d["fire"]["extinguishers"],
                            {"fire": d["fire"]["alarms"] * 0.2 + d["fire"]["extinguishers"] * 5.5}))
        return out

    def rod_kg(self):
        """An upright rod with its nut and seats."""
        return 2.4 if self.design["frame"]["rod"] == "M10" else (self.H + 0.5) * self.rod["kg"] + 0.7

    def blind(self):
        """How much blind each window has: 1 covers the whole glass, and then keeps 65 % of the sun out."""
        return self.design["windows"]["shade"] / 0.65

    def kg(self):
        return sum(p.kg for p in self.parts())

    def pieces(self):
        """How many things people handle at a move, inland: every loose part and every ground screw."""
        return sum(p.count for p in self.parts() if not p.fitted) + self.anchor_count()

    # ---- anchors
    def anchor(self, site, line):
        """The kind of anchor under a line of the house: site 'inland' or 'coast', line 'edge' or 'middle'."""
        return self.design["anchors"][self.design["anchors"][site][line]]

    def anchor_count(self, site="inland"):
        return 3 * self.stands + 4 * (self.design["anchors"][site]["at_corners"] - 1)

    def anchor_kg(self, site="inland"):
        middle = self.stands
        return middle * screw_kg(self.anchor(site, "middle")) + (self.anchor_count(site) - middle) * screw_kg(self.anchor(site, "edge"))

    def volume_packed(self):
        """m3 of load, without the anchors."""
        panels = sum(k["count"] * (self.A if self.pressed else k["width"]) * k["long"] * (k["thick"] + 0.005) for k in self.kinds)
        gables = self.gables * self.T * 1.1 if self.rise > 0.1 else 0
        return (panels + gables + self.tubes * self.S * 0.0105 + self.posts * 2.3 * 0.008 + self.across * self.W * 0.003 + self.inside * 0.016
                + self.windows * self.window_area * 0.11 + self.door_area * 0.08 + self.perimeter * 3 * 0.13 * 0.02 + 0.4
                + self.W * self.L * self.design["roof"]["extra_board"])


def screw_kg(a):
    """A ground screw with its head."""
    shaft = pi * (a["shaft"] - a["wall"]) * a["wall"] * a["length"] * STEEL
    helix = pi / 4 * (a["helix"] ** 2 - a["shaft"] ** 2) * max(0.006, a["helix"] / 50) * STEEL
    return shaft + helix * a.get("helices", 1) + 3.4
