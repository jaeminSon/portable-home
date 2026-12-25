"""The cross-sections of the panels' joints, and the table of what they lose. Slow: about a tenth of a second for each section."""
import json
from functools import lru_cache
from pathlib import Path

from .heatflow import INSIDE, Section

STEEL, GLASS_FIBRE, PLYWOOD, VINYL, SPONGE, PLASTIC = 50, 0.30, 0.13, 0.17, 0.05, 0.20
FILE = Path(__file__).parent / "joints.json"
JOINTS = json.loads(FILE.read_text()) if FILE.exists() else {}
THICKNESS, FOAM = [0.06, 0.08, 0.10, 0.125, 0.15, 0.175, 0.20, 0.25, 0.30], [0.018, 0.022, 0.030, 0.038, 0.045]
NAMES = ("wall", "roof", "floor", "foot", "head or corner")
SLOT = 10                       # mm: a strip milled out of the inside skin under the middle of the wall
LIP = 20                        # mm the skins of a panel from the line reach into its tongue-and-groove joint


def flat(p, thick, floor):
    """Two panels edge to edge. Pressed ones have hard-foam rails and a plastic strip inside; those from the line have the skins turned into the joint."""
    th, foam, skin, far = thick * 1e3, p["core_conductivity"], p["skin"] * 1e3, 400
    top = th + (14 if floor else 0)
    s = Section(-far, far, -20, top + 20).paint(-far, far, top, top + 20, INSIDE)
    pressed = p["made"] == "press"
    stop, rail = (p["skin_stop"] * 1e3, p["rail_width"] * 1e3) if pressed else (0, 0)
    for d in (1, -1):
        s.paint(1.5 * d, far * d, 0, th, foam)
        if pressed:
            s.paint(1.5 * d, (1.5 + rail) * d, 0, th, p["rail_conductivity"])
        s.paint(1.5 * d, far * d, 0, skin, STEEL).paint((stop + 1.5) * d, far * d, th - skin, th, STEEL)
        if stop:
            s.paint(1.5 * d, (stop + 1.5) * d, th - 1, th, PLASTIC)
        if not pressed:
            s.paint(1.5 * d, (1.5 + skin) * d, 0, LIP, STEEL).paint(1.5 * d, (1.5 + skin) * d, th - LIP, th, STEEL)
    s.paint(-1.5, 1.5, 0, th, SPONGE)
    if floor:
        s.paint(-far, far, th, th + 12, PLYWOOD).paint(-far, far, th + 12, th + 14, VINYL)
    return s


def edge(p, thick, floor, slot=SLOT, steel=True):
    """A panel's edge standing on another's face, flush outside: the foot, the head and the corner.
    steel: the folded channel over the lying panel's outer end, and the angle under the standing one, of the panels from the line. A corner has neither."""
    th, foam, skin, far, boards = thick * 1e3, p["core_conductivity"], p["skin"] * 1e3, 700, 14 if floor else 0
    s = Section(-20, far, -20, far).paint(th, far, th + boards, far, INSIDE)
    s.paint(0, far, 0, th, foam)
    y = th + 8
    if p["made"] == "press":
        stop, rail = p["skin_stop"] * 1e3, p["rail_width"] * 1e3
        s.paint(0, rail, 0, th, p["rail_conductivity"]).paint(0, far, 0, skin, STEEL).paint(stop, far, th - skin, th, STEEL)
        if stop:
            s.paint(0, stop, th - 1, th, PLASTIC)
        s.paint(0, th, th, th + 5, GLASS_FIBRE).paint(0, th, th + 5, th + 8, SPONGE)
        s.paint(0, th, y, far, foam).paint(0, th, y, y + rail, p["rail_conductivity"]).paint(0, skin, y, far, STEEL).paint(th - skin, th, y + stop, far, STEEL)
        if stop:
            s.paint(th - 1, th, y, y + stop, PLASTIC)
    else:                                                       # a cut edge: plastic cap, the skins to the end, the inside one with a slot under the wall
        s.paint(0, far, 0, skin, STEEL).paint(0, far, th - skin, th, STEEL)
        if slot:
            s.paint(th / 2 - slot / 2, th / 2 + slot / 2, th - 1, th, PLASTIC)
        s.paint(0, 2, skin, th - skin, PLASTIC)
        s.paint(0, th, th, y, SPONGE)
        if steel:
            s.paint(0, 1.5, 0, th, STEEL).paint(0, 40, 0, 1.5, STEEL).paint(0, 40, th - 1.5, th, STEEL).paint(0, min(60, 0.45 * th), y - 1.5, y, STEEL)
        s.paint(0, th, y, far, foam).paint(0, skin, y, far, STEEL).paint(th - skin, th, y, far, STEEL).paint(skin, th - skin, y, y + 2, PLASTIC)
    if floor:
        s.paint(th, far, th, th + 12, PLYWOOD).paint(th, far, th + 12, th + 14, VINYL)
    return s


def work_out(p, name, thick, slot=SLOT):
    plain = (thick - 2 * p["skin"]) / p["core_conductivity"]
    wall, roof, floor = 1 / (0.17 + plain), 1 / (0.14 + plain), 1 / (0.21 + plain + 0.012 / PLYWOOD + 0.002 / VINYL)
    side = 0.7 - thick
    section, surface, beside = {
        "wall": lambda: (flat(p, thick, False), 0.13, 0.8 * wall), "roof": lambda: (flat(p, thick, False), 0.10, 0.8 * roof), "floor": lambda: (flat(p, thick, True), 0.17, 0.8 * floor),
        "foot": lambda: (edge(p, thick, True, slot), 0.13, (side - 0.014) * wall + side * floor), "head or corner": lambda: (edge(p, thick, False, slot), 0.13, 2 * side * wall)}[name]()
    return {"loss": section.solve(surface).heat - beside, "coldest": section.solve(0.25).coldest}                   # still air behind furniture: 0.25


@lru_cache(maxsize=None)
def _solved(numbers, name, thick):
    return work_out(dict(numbers), name, thick)


def solved(panel, name, thick, foam):
    keys = ("made", "skin", "rail_width", "rail_conductivity", "skin_stop")
    return _solved((*((k, panel[k]) for k in keys), ("core_conductivity", foam)), name, thick)


def one(task):
    family, name, thick, foam = task
    p = {"made": family, "skin": 0.0005, "core_conductivity": foam, "rail_width": 0.04, "rail_conductivity": 0.04, "skin_stop": 0.06}
    return work_out(p, name, thick)


def write():
    """Solve every section of the table, on several processors, and write home/joints.json."""
    from multiprocessing import Pool
    tasks = [(family, name, thick, foam) for family in ("press", "line") for name in NAMES for thick in THICKNESS for foam in FOAM]
    with Pool(6) as pool:
        got = dict(zip(tasks, pool.map(one, tasks, chunksize=4)))
    out = {family: {"thickness": THICKNESS, "foam": FOAM, **({"for": [0.04, 0.04, 0.06]} if family == "press" else {}),
                    **{name: {what: [[round(got[family, name, t, f][what], 5) for f in FOAM] for t in THICKNESS] for what in ("loss", "coldest")} for name in NAMES}} for family in ("press", "line")}
    FILE.write_text(json.dumps(out, separators=(",", ":")).replace('"foot"', '\n"foot"').replace('"wall"', '\n"wall"').replace('"line"', '\n"line"') + "\n")
