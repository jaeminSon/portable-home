"""One house at a glance: the reading for every target, whether it is reached, and the specification people ask for first.

The page runs a translation of this file (home/translate.py), so it keeps to plain Python.
"""
from . import cost, fire, moves, permission, services, stays_put, weather
from .kit import Kit
from .reading import RANK, Reading

MET, PAPER, MISSED, UNKNOWN = "met", "on paper", "missed", "unknown"


def calculate(kit, world):
    """Every reading that can be worked out for a kit: {target: Reading}."""
    design, out = kit.design, {}
    for part in (stays_put, weather, moves, cost, permission):
        out.update(part.read(kit, world))
    out.update(fire.read(design, kit.cores, design["house"]["rooms"], kit.windows))
    out.update(services.read(design["services"], kit.volume, out["cold_night"].value, world))
    return out


def recorded(design, world):
    """The shared formulas on a design whose strength was calculated elsewhere."""
    f, s, serve = design["facts"], design["facts"]["summer"], design["services"]
    kw = weather.night(f["loss"], f["volume"], serve["fan"], serve["heat_recovery"], world)
    hot = weather.hot_day({**s, "volume": f["volume"], "fan": serve["fan"], "recovery": serve["heat_recovery"]}, world)
    out = {"cold_night": Reading(sum(kw.values()), detail={"kW": kw}), "hot_day": Reading(sum(hot.values()) / 1e3, detail={"kW at the worst hour": {k: v / 1e3 for k, v in hot.items()}}),
           "month_cost": cost.read_month(f["price"] * 1e6, f["move"] * 1e6, world)}
    out.update(services.read(serve, f["volume"], out["cold_night"].value, world))
    return out


def readings(design, world):
    """A reading for every target in world["goal"]: calculated first, then whatever the file's [reading.*] tables put in its place."""
    out = calculate(Kit(design), world) if design["kind"] == "kit" else recorded(design, world)
    for name, given in design.get("reading", {}).items():
        old = out[name] if name in out else Reading(None)
        out[name] = Reading(given.get("value", old.value), given["proof"], given.get("note", old.note), old.detail, given.get("file", ""))
    return {name: out[name] if name in out else Reading(None, "claimed", "nobody has looked yet") for name in world["goal"]}


# ---- judging

def reached(target, value):
    if target.rule == ">=":
        return value >= target.value
    return value <= target.value if target.rule == "<=" else value == target.value


def judge(target, reading):
    if reading.value is None:
        return UNKNOWN
    if not reached(target, reading.value):
        return MISSED
    enough = RANK[reading.proof] >= RANK[target.proof] and (RANK[target.proof] < 3 or reading.proof == target.proof)
    return MET if enough else PAPER


def show(value):
    """A value as people write it."""
    if value is None:
        return "?"
    if value is True or value is False:
        return "yes" if value else "no"
    size, whole = abs(value), round(value)
    if abs(value - whole) < 1e-9 and size < 1e6:
        return f"{whole:,}"
    if size >= 1000:
        return f"{value:,.0f}"
    if size >= 100:
        return f"{value:.0f}"
    if size >= 10:
        return f"{value:.1f}"
    return f"{value:.2f}" if size >= 1 else f"{value:.3f}"


def show_reading(target, reading):
    """The value, with enough digits to tell it from a target it misses by a hair."""
    text, value = show(reading.value), reading.value
    if value is None or value is True or value is False:
        return text
    return f"{value:.4g}" if text == show(target.value) and not reached(target, value) else text


# ---- the specification

def row(id, group, name, value, unit=""):
    return {"id": id, "group": group, "name": name, "value": value, "unit": unit}


def specification(kit, world, readings):
    """[{id, group, name, value, unit}]: size, strength, warmth, work and money, in the order a buyer asks."""
    k, of, won = kit, {name: reading.value for name, reading in readings.items()}, cost.standing(kit, world)
    warm, h, coast = weather.year(k, world), moves.hours(k, world), cost.coast_set(k, world)
    cut = sum(kind["count"] for kind in k.kinds if kind["cut"])
    lengths = {f"{kind['role']} {kind['long']:.3f} {kind['width']:.3f} {kind['thick']:.3f}": 1 for kind in k.kinds}
    return [
        row("price", "Price", "Standing on its anchors", sum(won.values()) / 1e6, "million won"),
        row("price_m2", "Price", "For each square metre inside", of["price_m2"], "million won"),
        row("coast_set", "Price", "More for a site at the coast", coast["won"] / 1e6, "million won"),
        row("move_cost", "Price", "One move, with a paid crew", of["move_cost"], "million won"),
        row("month_cost", "Price", "A month, over its life", of["month_cost"], "thousand won"),
        row("heating", "Price", "Heating, a year", warm["won"] / 1e3, "thousand won"),
        row("outside", "Size", "Outside", f"{k.L:.2f} × {k.W:.2f}", "m"),
        row("inside", "Size", "Room inside", k.inside, "m²"),
        row("headroom", "Size", "Room height", of["headroom"], "m"),
        row("kg", "Size", "Weight without its anchors", k.kg() / 1e3, "t"),
        row("lift", "Size", "Heaviest piece", of["lift"], "kg"),
        row("gust_inland", "Strength", "Gust, inland anchors", of["gust_inland"], "m/s"),
        row("gust_coast", "Strength", "Gust, coast anchors", of["gust_coast"], "m/s"),
        row("snow", "Strength", "Snow", of["snow"], "kPa"),
        row("floor_load", "Strength", "People on the floor", of["floor_load"], "kPa"),
        row("loss", "Warmth", "Heat lost a degree", warm["loss"], "W/K"),
        row("cold_night", "Warmth", "Heater for −15 °C", of["cold_night"], "kW"),
        row("hot_day", "Warmth", "Cooler for 35 °C and sun", of["hot_day"], "kW"),
        row("coldest_corner", "Warmth", "Coldest corner at −15 °C", of["coldest_corner"], "°C"),
        row("panels", "Work", "Panels", k.panels),
        row("shapes", "Work", "Different panel sizes", len(lengths)),
        row("cut", "Work", "Cut to a narrower width", cut),
        row("pieces", "Work", "Pieces to handle at a move", k.pieces()),
        row("up_hours", "Work", "Building it, two people", h["up"] + h["anchors in"], "h"),
        row("down_hours", "Work", "Taking it down, two people", h["down"] + h["anchors out"], "h"),
        row("coast_hours", "Work", "More at the coast, two people", coast["hours"], "h"),
        row("hookup_hours", "Work", "Connecting power, water, sewage", of["hookup_hours"], "person-hours"),
        row("amps", "Work", "Plug", of["amps"], "A")]
