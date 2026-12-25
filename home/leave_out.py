"""What could go? One kind of part at a time is taken out of the finite-element house, and the storms come again.

prove.py runs this on the line kit and writes the table into docs/proof.md. A part whose loss changes nothing has no reason to be carried.
"""
from .kit import Kit
from .settings import changed
from .whole import PIN, House

LOADS = ("storm", "storm along the house")          # snow and people do not pull at these joints


def of(house, *names):
    """The numbers of the springs that stand for these joints."""
    return [n for n, s in enumerate(house.f.springs) if s["about"] in names]


def rods(house, *walls):
    return [r["spring"] for r in house.rods if r["wall"] in walls]


def place(house, spring):
    return house.f.nodes[house.f.springs[spring]["nodes"][0]]


def at_odd_joints(house):
    """The rods of the long walls with their plates, and the ridge studs, at joints 1, 3, 5 ..."""
    k = house.k
    spots = [house.seams[i] for i in range(1, k.rows, 2)]
    near = lambda z: any(abs(z - spot) < 0.02 for spot in spots)
    plates = [n for n in of(house, "plate over a rod") if near(place(house, n)[2]) and not 0 <= place(house, n)[0] <= k.W]
    studs = [n for n in of(house, "ridge plate", "ridge stud") if near(place(house, n)[2])]
    return [*[r["spring"] for r in house.rods if r["wall"] in ("left", "right") and near(r["at"])], *plates, *studs]


FULL = {"roof.rod_every_inland": 1}
# site, what is different, settings to change, joints to take out, and what follows for the kit
STUDY = [
    ("inland", "As designed: rods at every second joint, ridge studs at the joints between", {}, None, ""),
    ("inland", "A rod and a stud at every joint", FULL, None, "Eight rods, eight plates and three studs more help little. **Left out.**"),
    ("inland", "Rods and studs left out at the same joints", FULL, at_odd_joints, "A roof panel then hangs on one end only. **Never like this.**"),
    ("inland", "Pinned plates between the end walls' panels added", {"end_walls.plates_inland": 1}, None, "They change little inland. **Left out.**"),
    ("inland", "No rods along the long walls", {}, lambda h: rods(h, "left", "right"), "Needed."),
    ("inland", "No rods on the end walls", {}, lambda h: rods(h, "near", "far"), "Needed."),
    ("inland", "No ridge studs", {}, lambda h: of(h, "ridge plate", "ridge stud"), "Needed."),
    ("coast", "As designed: a rod and a stud at every joint, plates between the end walls' panels", {}, None, ""),
    ("coast", "Rods at every second joint, studs between", {"roof.rod_every_coast": 2}, None, "Needed: the coast set brings the missing ones."),
    ("coast", "No rods along the long walls", {}, lambda h: rods(h, "left", "right"), "Needed."),
    ("coast", "No rods on the end walls", {}, lambda h: rods(h, "near", "far"), "Needed."),
    ("coast", "No plates between the end walls' panels", {}, lambda h: of(h, "plate between end wall panels"), "Needed."),
    ("coast", "No pins in the plates over the rods", {}, lambda h: [n for n in of(h, "plate over a rod") if h.f.springs[n]["k"] == PIN], "Needed."),
    ("coast", "No rivets at the walls' feet", {}, lambda h: of(h, "wall foot, sideways"), "Needed."),
    ("coast", "No strips in the corners", {}, lambda h: of(h, "corner"), "They carry nothing. They stay as seals."),
]


def run(design, world, number):
    """One line of the table: {site, what, so, storm: the highest share, where, lean in mm}."""
    site, what, choices, out, so = STUDY[number]
    house = House(Kit(changed(design, choices)), world, site, (lambda h: h.without(out(h))) if out else None)
    found = {}
    for case in house.cases():
        if case["name"] in LOADS:
            try:
                got = house.solve(case)
                name = max(got["shares"], key=got["shares"].get)
                found[case["name"]] = [round(got["shares"][name], 2), name, round(got["sideways"])]
            except ValueError:                                          # it does not come to rest
                found[case["name"]] = [99.0, "nothing holds it", 999]
    worst = max(found.values())
    return {"site": site, "what": what, "so": so, "storm": worst[0], "where": worst[1], "lean": max(f[2] for f in found.values())}
