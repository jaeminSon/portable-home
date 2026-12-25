"""What can be chosen about a kit: every setting that the page, ask.py and the search in best.py may turn, with its range and unit.

`range`: any value between low and high. `options`: only these. `colour`: #rrggbb. Ranges of what is on sale come from kit.py.
The page runs a translation of this file (home/translate.py).
"""
from math import ceil

from .catalog import CATALOG
from .kit import ON_SALE, TUBES


def number(path, group, name, step, unit="", factor=1, low=None, high=None, about="", more=None):
    table, key = path.split(".")
    if low is None:
        low, high = ON_SALE[table][key]
    return {"path": path, "group": group, "name": name, "kind": "range", "low": low, "high": high, "step": step, "unit": unit, "factor": factor, "about": about, "more": more}


def pick(path, group, name, options, about=""):
    return {"path": path, "group": group, "name": name, "kind": "options", "options": options, "about": about}


def colour(path, name):
    return {"path": path, "group": "Look", "name": name, "kind": "colour", "about": "The sun it takes in follows from it."}


LINE_CORES = [[name, name] for name, core in CATALOG["core"].items() if core["made"] == "line"]
EVERY = [[1, "every joint"], [2, "every second joint"]]
# How a value is shown: value x factor, in `unit`. step is in the setting's own unit. more: a step worth looking at, and what to call it.
SETTINGS = [
    number("house.length", "Size", "Length", 0.01, "m", more=[1.0, "1 m more"]),
    number("house.width", "Size", "Width", 0.01, "m", more=[0.1, "10 cm more"]),
    number("house.wall", "Size", "Wall height", 0.01, "m", more=[0.1, "10 cm more"]),
    number("panel.wall", "Panels", "Wall thickness", 0.001, "mm", 1000, about="The room keeps its width: the house grows outward.", more=[0.01, "10 mm more"]),
    number("panel.roof", "Panels", "Roof thickness", 0.001, "mm", 1000, more=[0.01, "10 mm more"]),
    number("panel.floor", "Panels", "Floor thickness", 0.001, "mm", 1000, more=[0.01, "10 mm more"]),
    number("panel.skin", "Panels", "Steel skins", 0.00001, "mm", 1000, more=[0.0001, "0.1 mm more"]),
    pick("panel.wall_core", "Panels", "Wall core", LINE_CORES),
    pick("panel.roof_core", "Panels", "Roof core", LINE_CORES),
    pick("panel.floor_core", "Panels", "Floor core", LINE_CORES),
    number("windows.width", "Windows", "Width", 0.01, "m", low=0.4, high=0.95, more=[0.05, "5 cm more"]),
    number("windows.height", "Windows", "Height", 0.01, "m", low=0.4, high=1.6, more=[0.1, "10 cm more"]),
    number("windows.count", "Windows", "How many", 1, low=2, high=12, more=[1, "one more"]),
    number("windows.opens", "Windows", "Share that opens", 0.01, "%", 100, about="All of it: side-hung. Half: sliding. Nothing: fixed glass.", more=[-0.1, "10 % less"]),
    number("windows.u", "Windows", "Heat through the glass", 0.01, "W/m²K", more=[-0.1, "0.1 less"]),
    number("windows.sun", "Windows", "Sun the glass lets in", 0.01, "%", 100, more=[-0.05, "5 % less"]),
    number("windows.shade", "Windows", "Sun kept out by outside blinds", 0.01, "%", 100, more=[0.1, "10 % more"]),
    pick("roof.held_by", "Frame", "Roof held by", [["posts", "beam on posts"], ["ties", "ties across the eaves"]], "Ties need a fall of 15 % or more, and no post stands in the room."),
    number("roof.fall", "Frame", "Fall of the roof", 0.001, "%", 100, more=[0.01, "1 % more"]),
    number("frame.spacing", "Frame", "Between ground screws", 0.001, "m", more=[-0.2, "20 cm less"]),
    pick("frame.beam", "Frame", "Base tubes and middle beam", [[size, size] for size in TUBES if size != "50x50x2.3"]),
    pick("frame.rod", "Frame", "Upright rods", [[name, name] for name in CATALOG["rod"]]),
    pick("roof.rod_every_inland", "Frame", "Rods along the long walls, inland", EVERY, "Where a rod is left out, a stud at the ridge holds the roof instead. A roof held by ties always has one at every joint."),
    pick("roof.rod_every_coast", "Frame", "The same at the coast", EVERY, "The extra rods and studs belong to the coast set."),
    number("services.fan", "Services", "Fresh air", 1, "m³/h", low=20, high=60, more=[5, "5 m³/h more"]),
    number("services.heat_recovery", "Services", "Heat the fan gives back", 0.01, "%", 100, more=[0.05, "5 % more"]),
    number("services.reach", "Services", "Way to the site's connections", 0.5, "m", low=0, high=100, more=[10, "10 m more"]),
    pick("services.sewage", "Services", "Sewage", [["drain", "falls by itself"], ["pumped drain", "pumped"]]),
    pick("services.cooling", "Services", "Cooler", [["one-piece cooler", "one piece"], ["split cooler", "split"]]),
    pick("services.riser_drains_itself", "Services", "Water pipe empties itself", [[True, "yes"], [False, "no"]]),
    colour("look.wall", "Walls"), colour("look.roof", "Roof"), colour("look.door", "Door"), colour("look.frame", "Window frames")]


def table_of(design, path):
    """The table a setting is in, and its key."""
    tables = path.split(".")
    for name in tables[:-1]:
        design = design[name]
    return [design, tables[-1]]


def value_of(design, path):
    table, key = table_of(design, path)
    return table[key]


FIRST = ("panel.wall", "house.length")          # changing these changes another setting too, so they go first: what you choose yourself wins


def put(design, path, value):
    """Change one setting in place. A thicker wall grows outward when the end walls stand between the long ones: so their panels stay whole.
    A longer house keeps its ground screws evenly spaced, and no farther apart than they were."""
    table, key = table_of(design, path)
    was = table[key]
    table[key] = value
    if value == was:
        return
    if path == "panel.wall" and design["house"]["corners"] == "straight":
        design["house"]["width"] = round(design["house"]["width"] + 2 * (value - was), 4)
    if path == "house.length":
        spans = ceil(value / design["frame"]["spacing"] - 1e-3)
        design["frame"]["spacing"] = round(value / spans + 0.0004, 3)


def changed(design, choices):
    """A copy of a design with some settings changed. choices: {path: value}."""
    out = copied(design)
    for path in [*[p for p in FIRST if p in choices], *[p for p in choices if p not in FIRST]]:
        put(out, path, choices[path])
    return out


def copied(value):
    """A copy that can be changed without changing the first."""
    if isinstance(value, dict):
        return {name: copied(v) for name, v in value.items()}
    return [copied(v) for v in value] if isinstance(value, list) else value
