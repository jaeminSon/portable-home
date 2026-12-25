"""Category 1, stays put: wind, snow, people, earthquake and soft ground, by hand formulas.

Each check is a share: the load on a part, with its load factors, over the part's design strength. 1.0 is the limit. The
readings turn the shares round: the strongest gust, the deepest snow and the softest clay at which no share passes 1.0.
Pressure coefficients follow EN 1991-1-4, load factors KDS 41 10 15. home/whole.py checks the same with finite elements
(python3 prove.py). An engineer has to repeat this with the full code.
"""
from math import hypot, pi, sqrt

from .catalog import CATALOG
from .kit import SECOND_SKIN, STRIP
from .reading import Reading

G = 9.81
ON_WIND, ON_DEAD, ON_LIVE, HOLDING_DOWN = 1.3, 1.2, 1.6, 0.9    # load factors
SAFETY = 1.25                   # divides the strength of skins, foam, bolts and pull tests
STEEL_TUBE = 325 / 1.1          # MPa, SPSR490
SCREW_TUBE = 235 / 1.1          # MPa
ZINC = 0.00004                  # m of a skin's thickness that carries nothing
BOTH_SIDES = 1.3                # wind pushing on one long wall and pulling on the other
INSIDE_SHUT, INSIDE_BROKEN = 0.2, 0.65      # pressure inside, as shares of the gust's
# Allowable loads from tests of cam-locked cold-room panels 108-127 mm thick with hard-foam rails (ICC-ES report ESR-3775)
TESTED_ROOF, TESTED_SPAN, TESTED_DEPTH = 3.21, 2.26, 0.1245     # kPa on a span in m
TESTED_RACKING = 2.817          # kN sideways on each metre of wall
LOCK_KN = 1.1 / SAFETY          # the most that tests found for one cam lock in hard foam, kN
# How much more than the mean the worst place of a joint carries, from finite elements (docs/proof.md): cam locks and pins; roof bolts; rivets along the walls' heads and
# feet, and the same without a middle beam; the plates between end wall panels; the upright rods of the end walls and the ground screws; foam beside the hinge of a roof held by ties
UNEVEN, UNEVEN_BOLT, UNEVEN_EDGE, UNEVEN_TIED, UNEVEN_LINK, UNEVEN_ROD, HINGE = 1.3, 2.0, 1.75, 2.45, 1.36, 1.1, 1.1
UNEVEN_CUT, UNEVEN_CUT_FOOT = 1.15, 1.08        # more for a house of odd width, with narrower panels in its end walls: pins at the roof panels' corners, and the end walls' feet
UNEVEN_FAR, UNEVEN_PAIR = 1.6, 1.05     # more where upright rods stand at every second joint only: rivets at the walls' heads, and the two pins that are left to a roof panel
AT_DOOR, BEAM_AT_DOOR = 0.27, 1.25      # the strips beside the door: the share of a rod's pull that comes down through one of them, and how unevenly the middle beam's end presses on it
OVER_POSTS = 1.1                # the middle beam runs over the posts in one piece: the first ones carry a tenth more than their share
GLASS_FIBRE = {"thick": 0.005, "lip": 0.04, "young": 23e6, "bends": 240 / SAFETY / 1.25, "shears": 25 / SAFETY / 1.25}     # the frames round the openings, a pultruded channel, EN 13706 grade E23: m, m, kPa, MPa, MPa
BESIDE = 0.105                  # m of the roof's skins that carry what a pin brings in at a panel's corner, from the same
PULLED = 2.6                    # the roof's steel edge beside a rod: its pins pull at the top of it, and this much more than one of them alone bends it there
OVER_SCREW = 0.52               # m of a long wall's outer skin that take what comes down on the last ground screw
GROWS = pi ** 2 / 18.6          # a load that comes in over the whole depth of a steel edge buckles it about half as easily as one from above
SLEEVE = 0.9                    # m: the top of a ground screw is sleeved against frost and grips nothing


def gust_pressure(gust):
    return 0.5 * 1.225 * gust * gust / 1e3


def bolt_in_skins(skin, diameter=10.0):
    """kN a bolt through both skins of a panel holds sideways before it tears them (AISI S100 J3.3.1, washers on both sides). skin: mm net."""
    slender = max(1.8, min(3.0, 4 - 0.1 * diameter / skin))
    return 2 * slender * diameter * skin * 330 * 0.60 / 1e3


def strength_of(core):
    """A core's design numbers: skin strength (MPa), foam strength in shear and pressed (kPa), its shear modulus (MPa), what weeks of load leave of the strength, and creep."""
    if core["made"] != "press":
        return {"skin": core["wrinkle"] / SAFETY, "core": core["core_shear"] / SAFETY, "shear": core["core_shear_modulus"], "crush": core["core_crush"] / SAFETY,
                "weeks": core["weeks"], "creep": core["creep"]}
    density = core["core_density"]
    if not 38 <= density <= 60:
        raise ValueError("panel.core_density: the strength formulas hold from 38 to 60 kg/m3")
    # A pressed skin wrinkles at half the cube root of (steel E x foam E x foam G); both foam moduli rise with density.
    stiffer = (density / 42) ** 1.9
    return {"skin": 0.5 * (210e9 * 4e6 * 3e6) ** (1 / 3) / 1e6 * stiffer ** (2 / 3) / SAFETY, "core": 80 * (density / 42) ** 1.27 / SAFETY, "shear": 3.0 * stiffer,
            "crush": 105 * stiffer / SAFETY, "weeks": core["weeks"], "creep": core["creep"]}


class Strength:
    def __init__(self, kit, world):
        self.k, self.loads = kit, world["loads"]
        self.foam = {role: strength_of(core) for role, core in kit.cores.items()}
        self.steel = kit.skin - ZINC                                                    # m, net
        self.depth, self.roof_depth, self.floor_depth = kit.T - kit.skin, kit.roof_T - kit.skin, kit.floor_T - kit.skin        # between the skins' middles
        self.panel_load = kit.panel_load("wall") * G / 1e3                              # kPa, dead
        self.roof_load = kit.panel_load("roof") * G / 1e3 + 0.03 + kit.design["roof"]["extra_board"] * 40 * G / 1e3
        self.floor_load = kit.panel_load("floor") * G / 1e3 + 0.10
        self.roof_span = kit.B - (kit.T if kit.pressed else 0.04)                       # a panel with a steel edge rests on the wall's outer skin, one with foam edges on the whole wall
        joints = kit.row(kit.wall_rows[1])                                              # m of an end wall that stiffens it; one panel is lost to an opening
        self.cut = any(joints[i + 1] - joints[i] < kit.A - 1e-6 for i in range(kit.end)) and kit.railed        # an odd width: narrower panels in the end walls
        self.end_wall = (sum((joints[i + 1] - joints[i]) ** 2 for i in range(kit.end)) / kit.A if kit.railed else kit.wall_rows[1]) - kit.A     # panels that tip one by one hold as the square of their width
        own = CATALOG["finish"]
        self.rivets = own["rivets"] * own["rivet_kn"]                                   # kN a metre of edge
        t, lip, deep = own["channel_steel"], 0.04, kit.roof_T                           # the folded steel over a roof panel's outer edge, as a beam
        self.edge = (t * deep ** 3 / 12 + 2 * lip * t * (deep / 2) ** 2) / (deep / 2) * 250e3 / 1.1                 # kNm
        self.edge_area = (deep + 2 * lip) * t                                           # m2
        self.beside_door = kit.A - kit.design["door"]["width"]                          # m, both strips together
        self.jamb = self.beside_door * (self.steel + SECOND_SKIN) * 1e3 * self.foam["wall"]["skin"]                 # kN that one of them carries, pressed from above: two skins, half the width

    # ---- one panel as a strip
    def skin_share(self, role, load, span, depth):
        return load * span ** 2 / 8 / (self.steel * depth) / 1e3 / self.foam[role]["skin"]

    def core_share(self, role, load, span, depth):
        return load * span / 2 / depth / self.foam[role]["core"]

    # ---- wind
    def wind(self, gust, site, broken):
        """Shares of strength used at a gust (m/s) by the 'inland' or 'coast' set, windows whole or one broken."""
        k, A, B, H, S = self.k, self.k.A, self.k.B, self.k.H, self.k.S
        plain = gust_pressure(gust)
        Q = plain * ON_WIND
        inside = INSIDE_BROKEN if broken else INSIDE_SHUT
        out = {}
        span = H - 0.03
        out["Wall panel at a corner: skin"] = self.skin_share("wall", (1.2 + inside) * Q, span, self.depth)
        out["Wall panel at a corner: foam"] = self.core_share("wall", (1.2 + inside) * Q, span, self.depth)
        beside = A - k.design["windows"]["width"]           # the strips beside the glass carry the whole panel's wind, on thicker skins
        out["Panel strips beside a window: skin"] = (1.05 * max(1.1, 0.8 + inside) * Q * A * span ** 2 / 8 / (beside * (self.steel + 0.001) * self.depth)
                                                     / 1e3 / self.foam["wall"]["skin"])

        # Beside the door they are half as wide, and its glass-fibre frame helps them, in proportion to its stiffness.
        t, lip, deep = GLASS_FIBRE["thick"], GLASS_FIBRE["lip"], k.T
        sheet = self.beside_door * (self.steel + SECOND_SKIN) * self.depth
        frame = 2 * GLASS_FIBRE["young"] * (t * deep ** 3 / 12 + 2 * lip * t * (deep / 2) ** 2)
        helped = 210e6 * sheet * self.depth / 2 / (210e6 * sheet * self.depth / 2 + frame)
        at_door = 1.05 * (0.8 + inside) * Q * A * span ** 2 / 8 * helped / sheet / 1e3 / self.foam["wall"]["skin"]

        # Upward: suction on the roof, strongest along its windward edge, plus the pressure inside, less nine tenths of the weight.
        zone = min(k.L, 6.0)
        corner_edge, _ = self.roof_lines(1.8, 0.7, inside, zone / 10)
        _, middle = self.roof_lines(1.2, 0.7, inside, zone / 10)
        lee = max(0, zone / 2 - B)
        near = lee - lee * lee / (2 * B)
        middle += (0.7 + inside) * near + (0.2 + inside) * (B / 2 - near)
        lift_edge = corner_edge * Q - HOLDING_DOWN * self.roof_load * B / 2                 # kN a metre of long wall
        lift_middle = middle * Q - HOLDING_DOWN * (self.roof_load * B + (0 if k.tied else 0.1))
        if k.tied:                                          # nothing holds the ridge down but the slopes themselves
            lift_edge += lift_middle / 2
        every, tie = k.every[site], lift_edge * A
        post = 0 if k.tied else lift_middle * S

        # Across the house: the roof hands the upper half of the long walls' wind to the two end walls.
        push = BOTH_SIDES * plain * (H / 2 + STRIP + k.roof_T + k.rise / 2) * k.L / 2                   # kN on each, no load factor
        end_lift = max(0, ((1.2 + inside) * Q - HOLDING_DOWN * self.roof_load) * A * A / 2)             # on a rod in an end wall
        out.update(self.sideways(push, push * ON_WIND, k.design["end_walls"]["rods_" + site], k.design["end_walls"]["plates_" + site], end_lift, (1.2 + inside) * Q * H / 2, every))
        by_rods = "End walls, held square by their rods"
        if every > 1 and by_rods in out:                    # then the rods at the corners also hold a whole metre of the roof's edge, not half a one
            out[by_rods] += UNEVEN_ROD * max(0, tie) / 2 / k.rod["strength"]
        out["Panel strips beside the door: skin"] = at_door + out.get("Panel strips beside the door: skin", 0)

        turning = push * ON_WIND * (H + 0.3) / (k.W - k.T)
        weight = HOLDING_DOWN * (self.panel_load * H * (A + B) + self.floor_load * A * A + 0.1 * A)
        anchors, at_corner = k.design["anchors"], k.design["anchors"][site]["at_corners"]
        out["Tie rod " + k.design["frame"]["rod"]] = tie * every / k.rod["strength"]
        if k.pinned:
            out["Steel edge of the roof, between two rods"] = max(0, lift_edge) * A * A / (8 if every == 1 else 2) / self.edge       # held at one end only, if the next rod is two joints away
            out["Rivets of the roof's steel edge"] = max(0, lift_edge) / (2 * self.rivets)
            if not k.tied:
                out["Ridge studs"] = max(0, lift_middle) * A * every / CATALOG["finish"]["stud_kn"]
        if k.tied:
            out["Ties across the eaves, pressed"] = max(0, lift_middle / 2 * B / k.rise * A) / self.tie_buckles()
        out["Corner anchors, pulled"] = UNEVEN_ROD * (tie + turning - weight) / at_corner / (anchors[anchors[site]["edge"]]["pull_test"] / SAFETY)
        under = OVER_POSTS * post + (0.3 - inside) * Q * S * B - HOLDING_DOWN * (self.floor_load + 0.04) * S * B
        out["Middle anchors, pulled"] = under / (anchors[anchors[site]["middle"]]["pull_test"] / SAFETY)

        out["Anchors, pushed sideways"] = self.anchors_bent(self.side(Q), site)
        return out

    def side(self, Q):
        """kN that wind of this pressure (kPa) puts on the whole house from the side."""
        k = self.k
        return BOTH_SIDES * Q * k.L * (k.design["house"]["clearance"] + 0.1 + k.floor_T + k.roof_T + k.height_side + (k.rise / 2 if k.rise > 0.1 else 0))

    def sideways(self, plain, factored, diagonals, plates=0, lift=0, out_there=0, every=1):
        """The roof is one stiff plate that hands a sideways push (kN on each) to the end walls. These hold it by their locked panels, by two diagonal rods, or by the
        upright rods at every joint. out_there: what suction pulls out of each metre of a wall's head and foot, kN. every: a rod at every joint of the long walls, or at
        every second one; then two pins hold a roof panel instead of four."""
        k = self.k
        flow = factored / k.W
        out = {}
        if k.pressed:                                       # a third of each panel's cam locks is in each long edge; the first seam behind an end wall carries most
            out["Cam locks along the roof's seams"] = UNEVEN * flow * (1 - 2 * k.A / k.L) * k.slope / (k.panel["locks"] / 3 * LOCK_KN)
        if k.pinned:
            out["Rivets at the walls' heads and feet"] = (UNEVEN_TIED if k.tied else UNEVEN_EDGE) * hypot(factored / self.end_wall, out_there) * (UNEVEN_FAR if every > 1 else 1) / self.rivets
            pin = UNEVEN * (UNEVEN_PAIR if every > 1 else UNEVEN_CUT if self.cut else 1) * every * hypot(flow * (1 - 2 * k.A / k.L) * k.B / 2, flow * k.A / 2)
            out["Pins at the roof panels' corners"] = pin / CATALOG["finish"]["corner_kn"]
            out["Roof panel in a storm: skin"] = pin / (2 * self.steel * 1e3 * BESIDE * self.foam["roof"]["skin"])
            out["Steel edge of the roof, pulled by its pins"] = PULLED * pin / every * (k.roof_T / 2 / self.edge + 1.1 / 250e3 / self.edge_area)       # at both its ends, or at one only
        else:
            out["Roof bolts M10, sideways"] = UNEVEN_BOLT * hypot(flow * k.B / 2, flow * k.A / 2) / min(58 * 0.6 * 700 / SAFETY / 1e3, bolt_in_skins(self.steel * 1e3))
        if diagonals:
            out["Diagonal rods M10 in the end walls"] = factored * hypot(3 * k.A, k.H) / (3 * k.A) / (58 * 0.9 * 800 / SAFETY / 1e3)
        elif k.design["end_walls"]["squared_by"] == "rods":  # each panel tips on its foot; the rod at its other edge holds it, and plates that make it tip with its neighbour
            linked = factored * k.H / self.end_wall * (0.45 if plates else 0)
            pull = factored * k.H / self.end_wall * (UNEVEN_CUT_FOOT if self.cut else 1) - linked
            if plates:
                out["Pins between the end walls' panels"] = UNEVEN_LINK * linked / CATALOG["finish"]["link_kn"]
            out["End walls, held square by their rods"] = UNEVEN_ROD * (pull + lift) / k.rod["strength"]
            out["Tubes under the end walls"] = (pull + lift) * LEVER / (k.end_rail["modulus"] * 1e-3 * STEEL_TUBE)
            out["End wall panel's foot, pressed at a corner"] = (pull + SNUG / 2) / (self.steel * 1e3 * PRESSED * self.foam["wall"]["skin"])
            out["Panel strips beside the door: skin"] = AT_DOOR * pull / self.jamb
        else:
            out["End walls, held square by their panels"] = plain / self.end_wall / TESTED_RACKING
        return out

    def tie_buckles(self):
        """kN that bends a tie across the house sideways."""
        return pi ** 2 * 205e6 * self.k.tie["inertia"] * 1e-8 / (self.k.W - 2 * self.k.T) ** 2 / 1.1

    def roof_lines(self, edge_suction, suction, inside, edge):
        """What a roof panel pulls on the wall and on the middle beam, per metre and in units of the gust's pressure."""
        B = self.k.B
        wall_edge = edge - edge ** 2 / (2 * B)
        beam_edge = edge - wall_edge
        return [(edge_suction + inside) * wall_edge + (suction + inside) * (B / 2 - wall_edge),
                (edge_suction + inside) * beam_edge + (suction + inside) * (B / 2 - beam_edge)]

    def anchors_bent(self, push, site):
        """The ground screws share a sideways push (kN) by their stiffness: the thicker kind takes more."""
        k, stiff = self.k, lambda a: a["shaft"] ** 4 - (a["shaft"] - 2 * a["wall"]) ** 4
        edge, middle = k.anchor(site, "edge"), k.anchor(site, "middle")
        whole = (k.anchor_count(site) - k.stands) * stiff(edge) + k.stands * stiff(middle)
        return max(self.anchor_bending(push * stiff(a) / whole, a) for a in (edge, middle))

    def anchor_bending(self, push, a):
        """A ground screw pushed sideways at its head, in the softest clay that passes its pull test (Broms, free head)."""
        d, inner = a["shaft"], a["shaft"] - 2 * a["wall"]
        clay = clay_for_pull(a, a["pull_test"])
        moment = push * (self.k.design["house"]["clearance"] + 1.5 * d + 0.5 * push / (9 * clay * d))   # kNm
        return moment / (pi / 32 * (d ** 4 - inner ** 4) / d * SCREW_TUBE * 1e3)

    # ---- snow and people
    def snow(self, snow):
        k, B, S = self.k, self.k.B, self.k.S
        load = ON_DEAD * self.roof_load + ON_LIVE * snow
        out = {"Roof panel: skin": self.skin_share("roof", load, self.roof_span, self.roof_depth),
               "Roof panel: foam, for weeks": self.core_share("roof", load, self.roof_span, self.roof_depth) / self.foam["roof"]["weeks"]}
        if not k.pressed:                                                               # the folded steel over the panels' edges, under the roof, the walls and their rods
            on_wall = load * (B if k.tied else B / 2)                                   # kN a metre
            foot = on_wall + ON_DEAD * self.panel_load * k.H
            out["Steel edge of the floor, under a wall"] = (foot + SNUG) / self.web(k.floor_T)
            out["Steel edge of the roof, on a wall"] = (GROWS * on_wall + SNUG) / self.web(k.roof_T)
            out["Long wall over the last ground screw"] = (foot * S / 2 + SNUG) / (self.steel * 1e3 * OVER_SCREW * self.foam["wall"]["skin"])
        if k.tied:                                                                      # two slopes lean on each other; the ties keep their feet together
            thrust = load * B * B / 2 / k.rise                                          # kN a metre
            more = self.bulge(thrust)
            out["Roof panel: skin"] = out["Roof panel: skin"] * more + thrust / (2 * self.steel) / 1e3 / self.foam["roof"]["skin"]
            out["Roof panel: foam, for weeks"] *= more * HINGE
            if k.pinned:
                out["Pins that hand the thrust to the ties"] = UNEVEN * thrust * k.A / (2 * CATALOG["finish"]["lip_backed_kn"])
            out["Ties across the eaves, pulled"] = thrust * k.A / (k.tie["area"] * 1e-4 * STEEL_TUBE * 1e3)
            out["Rivets that hand the thrust to the ties"] = thrust / (2 * self.rivets)
            out["Wall panel, pressed by the roof"] = (load * B + ON_DEAD * self.panel_load * k.H) / (2 * self.steel * 1e3) / self.foam["wall"]["skin"]
            return out
        if not k.pressed and not k.design["frame"]["end_posts"]:
            end = (load * B + ON_DEAD * 0.1) * S / 2
            out["End wall under the middle beam's end"] = end / (self.steel * 1e3 * 2 * PRESSED * self.foam["wall"]["skin"])
            out["Strip beside the door, under the middle beam's end"] = BEAM_AT_DOOR * end / 2 / self.jamb              # as if the beam ended right beside the door: here it does
        if k.pressed:
            out["Roof panel, against a tested one"] = (self.roof_load + snow) / (TESTED_ROOF * TESTED_SPAN / self.roof_span * self.roof_depth / TESTED_DEPTH)
        line = load * B + ON_DEAD * 0.1                                                 # on the middle beam, kN/m
        out["Middle beam"] = line * S * S / 8 / k.beam["modulus"] * 1e3 / STEEL_TUBE
        out["Middle post"] = OVER_POSTS * line * S / self.post_holds()
        return out

    def bulge(self, thrust):
        """How many times more a roof panel bends, and its foam carries, because it is pressed along its length (kN a metre) while snow lies on it for weeks: its foam creeps."""
        foam, d = self.foam["roof"], self.roof_depth
        slides = foam["shear"] * 1e3 * d / (1 + foam["creep"])
        holds = 1 / (self.k.slope ** 2 / (pi ** 2 * 210e6 * self.steel * d ** 2 / 2) + 1 / slides)
        return 1 / (1 - min(0.95, thrust / holds))

    def web(self, deep):
        """kN a metre that the folded steel over a panel's edge carries before it buckles, without any help from the foam behind it."""
        t = CATALOG["finish"]["channel_steel"]
        return pi ** 2 * 205e6 / (12 * 0.91) * (t / deep) ** 2 * t / 1.1

    def post_holds(self):
        """kN a post carries before it buckles (KDS 14 31, curve c)."""
        k = self.k
        slender = k.post_long / sqrt(k.post["inertia"] / k.post["area"]) * 100 / pi * sqrt(325 / 205e3)
        phi = 0.5 * (1 + 0.49 * (slender - 0.2) + slender ** 2)
        return min(1, 1 / (phi + sqrt(phi ** 2 - slender ** 2))) * k.post["area"] * 1e-4 * STEEL_TUBE * 1e3

    def floor(self, people):
        k, B, S = self.k, self.k.B, self.k.S
        load = ON_DEAD * (self.floor_load + self.loads["fittings"]) + ON_LIVE * people
        return {"Floor panel: skin": self.skin_share("floor", load, B - 0.1, self.floor_depth), "Floor panel: foam": self.core_share("floor", load, B - 0.03, self.floor_depth),
                "Middle base tube": load * B * S * S / 8 / k.beam["modulus"] * 1e3 / STEEL_TUBE}

    # ---- earthquake
    def quake(self, share_of_weight):
        k = self.k
        fittings = self.loads["fittings"] * k.inside                                    # kN
        total = share_of_weight * (k.kg() * G / 1e3 + fittings)
        low = k.floor_panels * k.panel_kg("floor") + k.tube_metres * 0.75 * k.beam["kg"] + k.inside * 10.4 + k.wall_panels * k.panel_kg("wall") / 2
        upper = share_of_weight * (k.kg() - low) * G / 1e3 / 2                          # kN on each end wall
        out = self.sideways(upper, upper, k.design["end_walls"]["rods_inland"], k.design["end_walls"]["plates_inland"], 0, 0, k.every["inland"])
        out["Anchors, pushed sideways"] = self.anchors_bent(total, "inland")
        return out

    # ---- the ground
    def anchor_pushes(self, snow):
        """Push on an anchor under the middle and under a long wall in deep snow, kN with load factors."""
        k, B, S = self.k, self.k.B, self.k.S
        roof = ON_DEAD * self.roof_load + ON_LIVE * snow
        floor = ON_DEAD * (self.floor_load + self.loads["fittings"]) + 0.5 * self.loads["people"]
        beam, wall = (0, roof * B) if k.tied else (roof * B + ON_DEAD * 0.1, roof * B / 2)
        return {"middle": beam * S + floor * S * B + 0.3, "edge": (wall + floor * B / 2 + ON_DEAD * (self.panel_load * k.H + 0.1)) * S + 0.3}

    def softest_clay(self, snow, site="inland"):
        """Clay strength (kPa) each anchor needs, to pass its pull test and to carry the snow."""
        out = {}
        for line, push in self.anchor_pushes(snow).items():
            a = self.k.anchor(site, line)
            out[f"{line} anchors, pulled to {a['pull_test']:g} kN in the test"] = clay_for_pull(a, a["pull_test"])
            out[f"{line} anchors, pressed with {push:.0f} kN by the snow"] = push / (grip(a) + 9 * pi / 4 * (a["helix"] ** 2 + (a.get("helices", 1) - 1) * (a["helix"] ** 2 - a["shaft"] ** 2)))
        return out

    # ---- what would happen without the anchors, and what bending does to the roof's fall
    def loose(self):
        """The gusts (m/s) at which the house would slide, lift off or tip if it only stood on its base, on wet ground."""
        k = self.k
        weight = k.kg() * G / 1e3                                                       # kN, empty, no load factors: when it moves, not when it may
        tall = k.floor_T + k.roof_T + k.height_side + k.rise / 2
        side, up = BOTH_SIDES * k.L * tall, (0.7 + INSIDE_SHUT) * k.L * k.W             # kN for each kPa of the gust
        rubbing = 0.4
        speed = lambda q: sqrt(q * 2e3 / 1.225)
        return {"slides": speed(rubbing * weight / (side + rubbing * up)), "tips over": speed(weight * k.W / 2 / (side * (k.design["house"]["clearance"] + tall / 2) + up * k.W / 2)),
                "lifts off": speed(weight / up)}

    def sag(self, snow):
        """mm that a roof panel bends in its middle under its own weight and snow that lies for weeks."""
        load, span, d, foam = self.roof_load + snow, self.roof_span, self.roof_depth, self.foam["roof"]
        return (5 * load * span ** 4 / (384 * 210e6 * self.steel * d ** 2 / 2) + (load + self.roof_load * 3 + snow * foam["creep"]) * span ** 2 / 8 / (foam["shear"] * 1e3 * d)) * 1e3

    def fall_left(self, snow):
        """How much of the roof's fall (m each m) is left at the eaves under snow that lies for weeks: below zero, water stands there."""
        load, span, d = self.roof_load + snow, self.roof_span, self.roof_depth
        bends = 210e6 * self.steel * d ** 2 / 2                                         # kNm2 a metre
        slides = self.foam["roof"]["shear"] * 1e3 * d                                           # kN a metre
        return self.k.fall - load * span ** 3 / 24 / bends - (self.roof_load * 3 + snow * self.foam["roof"]["creep"] + load) * span / 2 / slides


SNUG = 3.0                      # kN in each upright rod before anything pushes: tightened by hand on its springs, one rod a metre
LEVER = 0.20                    # m: each rod pulls up on the tube under an end wall, and the wall presses down close beside it: what is left to bend the tube, from finite elements
PRESSED = 0.27                  # m of a wall panel's outer skin that takes the push at its corner, behind its tall steel angle: finite elements find 0.27 to 0.34 (docs/proof.md)


def grip(a):
    """m2 of clay along the shaft below its sleeve"""
    return pi * a["shaft"] * (a["length"] - SLEEVE)


def clay_for_pull(a, pull):
    """Undrained strength at which a screw holds a pull: friction along the shaft and nine times the strength on each helix."""
    return pull / (grip(a) + 9 * pi / 4 * (a["helix"] ** 2 - a["shaft"] ** 2) * a.get("helices", 1))


def highest(shares, top):
    """The highest load at which no share passes 1.0."""
    low, high = 0.0, top
    for _ in range(40):
        mid = (low + high) / 2
        if max(shares(mid).values()) <= 1:
            low = mid
        else:
            high = mid
    return low


def read(kit, world):
    s, goal = Strength(kit, world), world["goal"]
    out = {}
    for site in ("inland", "coast"):
        at = goal["gust_" + site]
        whole, broken = s.wind(at, site, False), s.wind(at, site, True)
        both = {name: max(whole[name], broken[name]) for name in broken}
        limit = highest(lambda gust: {"whole": max(s.wind(gust, site, False).values()), "broken": max(s.wind(gust, site, True).values())}, 120)
        out["gust_" + site] = Reading(limit, detail={f"share of strength used at {at:g} m/s, window broken": both})
    out["snow"] = Reading(highest(lambda load: s.snow(load), 20), note="parts above ground; the anchors are in soft_ground", detail={f"share of strength used at {goal['snow']:.1f} kPa": s.snow(goal["snow"])})
    out["floor_load"] = Reading(highest(lambda load: s.floor(load), 20), detail={f"share of strength used at {goal['floor_load']:.1f} kPa": s.floor(goal["floor_load"])})
    quake = s.quake(world["loads"]["quake"])
    out["quake"] = Reading(max(quake.values()), detail={"share of strength used": quake})
    clay = s.softest_clay(world["loads"]["snow"])
    out["soft_ground"] = Reading(max(clay.values()), detail={"clay strength needed, kPa": clay})
    out["left_behind"] = Reading(0 if kit.design["anchors"]["leaves_nothing"] else 1, note="by design: every anchor is unscrewed")
    return out
