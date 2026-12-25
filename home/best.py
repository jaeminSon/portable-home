"""Looks for better houses: which step of insulation saves the most heat for its price, and which mix of settings is best at something.

The page runs a translation of this file (home/translate.py), so it keeps to plain Python.
"""
from math import ceil

from . import cost, fire, moves, services, spec, weather
from .catalog import CATALOG
from .kit import Kit
from .settings import changed, copied, put, value_of
from .stays_put import Strength

ROOM = 1.0                      # the share of strength a found house may use
FIRM_GROUND = 55.0              # kPa: the clay a found house may ask for, firm garden soil. Softer ground needs an extra set (target soft_ground)


# What short_of() looks at, and the targets a setting can turn, in words: "it misses ..."
MISSES = {"snow": "the snow", "floor_load": "the people on the floor", "quake": "the earthquake", "gust_inland broken": "the storm inland", "gust_inland whole": "the storm inland", "gust_coast broken": "the storm at the coast",
          "gust_coast whole": "the storm at the coast", "ground": "firm garden soil", "u_wall": "the law's insulation in the walls", "u_roof": "the law's insulation in the roof", "u_floor": "the law's insulation in the floor",
          "cold_night": "the cold night", "hot_day": "the hot day", "lift": "what two people can lift", "container": "a 20-foot container", "load": "a small truck's load", "area_law": "33 m² by the law's measure", "room": "room for two",
          "headroom": "the headroom", "daylight": "the daylight", "fresh_air": "the fresh air", "exits": "a second way out",
          "gust_inland": "the storm inland", "gust_coast": "the storm at the coast", "soft_ground": "soft ground", "coldest_corner": "dry corners in the cold", "amps": "one 32 A plug", "trades": "moving without a trade",
          "hookup_hours": "the hours to connect it", "frost": "the frost on the water pipe", "up_hours": "the hours to build it", "down_hours": "the hours to take it down", "price_m2": "the price of a square metre",
          "move_cost": "the price of a move", "month_cost": "the price of a month"}


def over(value, limit):
    """By which share a value passes its highest allowed one."""
    return max(0.0, value / limit - 1)


def under(value, limit):
    return max(0.0, 1 - value / limit)


def short_of(kit, world, sites=("inland", "coast")):
    """By how much a house misses each thing it must do: {what: share}. Empty when it does all of them. Tests and signatures are left out: no setting here brings them."""
    k, goal, s, out = kit, world["goal"], Strength(kit, world), {}
    shares = {"snow": s.snow(goal["snow"]), "floor_load": s.floor(goal["floor_load"]), "quake": s.quake(world["loads"]["quake"])}
    for site in sites:
        for broken in (True, False):
            shares[f"gust_{site} {'broken' if broken else 'whole'}"] = s.wind(goal["gust_" + site], site, broken)
    for name, parts in shares.items():
        out[name] = over(max(parts.values()), ROOM)
    out["ground"] = over(max(s.softest_clay(world["loads"]["snow"]).values()), FIRM_GROUND)
    u, serve = weather.u_values(k), k.design["services"]
    for role in ("wall", "roof", "floor"):
        out["u_" + role] = over(u[role], goal["u_" + role])
    out["cold_night"] = over(sum(weather.night(weather.heat_loss(k), k.volume, serve["fan"], serve["heat_recovery"], world).values()), goal["cold_night"])
    out["hot_day"] = over(sum(weather.hot_day(weather.kit_shell(k), world).values()) / 1e3, goal["hot_day"])
    out["lift"] = over(max(k.pieces_kg().values()), goal["lift"])
    out["container"] = over(max(moves.container(k, world).values()), 1.0)
    out["load"] = over(k.kg() + k.anchor_kg(), goal["load"])
    out["area_law"], out["room"] = over(k.area_law, goal["area_law"]), under(k.inside, goal["room"])
    out["headroom"] = under(min(k.headroom, k.height_side), goal["headroom"])
    out["daylight"], out["fresh_air"] = under(k.windows * k.window_area / k.inside, goal["daylight"]), under(serve["fan"] / k.volume, goal["fresh_air"])
    wide, high = fire.opening(k.design["windows"])
    out["exits"] = max(under(wide * high, fire.CLEAR), under(wide, fire.WIDE), under(high, fire.HIGH))
    return {name: v for name, v in out.items() if v > 1e-9}


def figures(kit, world):
    """What a search can make smaller."""
    h = moves.hours(kit, world)
    return {"price": sum(cost.standing(kit, world).values()) / 1e6 / kit.inside, "loss": weather.year(kit, world)["loss"] / kit.inside,
            "hours": h["up"] + h["anchors in"] + h["down"] + h["anchors out"], "kg": (kit.kg() + kit.anchor_kg()) / kit.inside}


AIMS = {"price": "costs least", "loss": "is warmest", "hours": "goes up quickest", "kg": "is lightest"}
# What a search may turn, and by how much at a time. A list: the values it tries. Windows, rooms and height are for the people who will live there to choose.
TURNS = [["panel.wall", 0.005], ["panel.roof", 0.005], ["panel.floor", 0.005], ["windows.shade", 0.05], ["roof.fall", [0.02, 0.07, 0.08, 0.10, 0.12, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50]],
         ["frame.beam", ["75x75x3.2", "100x100x3.2", "100x100x4.5", "125x125x3.2", "125x125x4.5"]], ["frame.post", ["50x50x2.3", "75x75x3.2", "100x100x3.2"]], ["frame.end_rail", ["50x50x2.3", "75x75x3.2"]],
         ["frame.rod", ["M10 strong", "M12 strong"]], ["roof.rod_every_inland", [1, 2]], ["end_walls.plates_inland", [0, 1]], ["end_walls.plates_coast", [0, 1]],
         ["anchors.inland.edge", ["short", "long"]], ["anchors.inland.middle", ["short", "long"]], ["anchors.coast.at_corners", [1, 2, 3]], ["anchors.inland.at_corners", [1, 2]]]


def found_choices(file, found, choices=()):
    """What a search changed against the design's file, {setting: value}, without what follows from another choice, such as the width from the walls.
    choices: settings to look at besides the search's own."""
    out = {}
    for path in [*choices, "panel.wall_core", "panel.roof_core", "panel.floor_core", "frame.spacing", "house.width", *[turn[0] for turn in TURNS]]:
        value = value_of(found, path)
        if value != value_of(file, path):
            out[path] = value
    for path in [*out]:
        rest = {name: value for name, value in out.items() if name != path}
        if value_of(changed(file, rest), path) == out[path]:
            out = rest
    return out


def tried(design, changes):
    """The design with some settings changed, [path, value] each, as a Kit; None if no such product is on sale or it does not fit."""
    new = copied(design)
    for path, value in changes:
        put(new, path, value)
    try:
        return Kit(new)
    except ValueError:
        return None


def neighbours(design, turns, cores, world, keep=()):
    """Every single step away from a design, as changes: numbers by one, three and eight steps; another core with the thickness it needs against the cold. keep: settings to leave alone."""
    out = []
    for path, turn in turns:
        if path in keep:
            continue
        now = value_of(design, path)
        if isinstance(turn, list):
            out.extend([[[path, v]] for v in turn if v != now])
        else:
            out.extend([[[path, round(now + by * turn, 4)]] for by in (-8, -3, -1, 1, 3, 8)])
    for spans in range(2, 7):                                   # the ground screws stay evenly spaced
        s = round(design["house"]["length"] / spans + 0.0004, 3)
        if 1.2 <= s <= 3.5 and abs(s - design["frame"]["spacing"]) > 0.002 and "frame.spacing" not in keep:
            out.append([["frame.spacing", s]])
    for role, air in (("wall", 0.17), ("roof", 0.14), ("floor", 0.314)):
        for name in cores:
            if name != design["panel"][role + "_core"] and "panel." + role + "_core" not in keep and "panel." + role not in keep:
                needs = (1 / world["goal"]["u_" + role] - air) * CATALOG["core"][name]["core_conductivity"] + 0.001
                out.append([["panel." + role + "_core", name], ["panel." + role, ceil(needs * 200) / 200]])
    return out


def search(design, aim, world, cores=(), sites=("inland", "coast"), turns=TURNS, rounds=60, pairs=True, weights=None, keep=()):
    """Looks at every single step away from a design, takes the best one, and goes on while that helps; when none does, it looks at all pairs of steps.
    Returns the design found, its figures, and what it still misses. cores: the names of other cores it may swap in. keep: settings it must leave as they are.

    aim: one of AIMS. weights: other figures that count too, {name: how much}, so that the last won or hour is not chased at any price.
    """
    def worth(kit):
        of, miss = figures(kit, world), short_of(kit, world, sites)
        total = of[aim] / first[aim]
        for name, weight in (weights or {}).items():
            total += weight * of[name] / first[name]
        return total + 20 * sum(miss.values()) + 0.02 * len(miss)
    best = copied(design)
    first = figures(Kit(best), world)
    value, tries = worth(Kit(best)), 0
    for _ in range(rounds):
        found, steps = None, neighbours(best, turns, cores, world, keep)
        for both in (False, True):
            if found is None and (pairs or not both):
                for i in range(len(steps)):
                    for j in range(i if both else 1):
                        if both and steps[i][0][0] == steps[j][0][0]:
                            continue
                        kit = tried(best, [*steps[i], *steps[j]] if both else steps[i])
                        tries += 1
                        if kit is not None:
                            v = worth(kit)
                            if v < value - 1e-6:
                                found, value = kit.design, v
        if found is None:
            break
        best = found
    kit = Kit(best)
    return {"design": best, "figures": figures(kit, world), "misses": short_of(kit, world, sites), "tries": tries}


def work(kit, world):
    """Person-hours at every move: down, up again, and connected."""
    connect, _ = services.hookup(kit.design["services"])
    return 2 * sum(moves.hours(kit, world).values()) + sum(connect.values())


def difference(design, changes, world, targets):
    """What some changes do: won, W/K, kg and person-hours at every move more; the targets the house then misses, and those it misses no longer. None if such a house cannot be built."""
    now, new = Kit(design), tried(design, changes)
    if new is None:
        return None
    before, after = spec.readings(design, world), spec.readings(new.design, world)
    was, then = [t.id for t in targets if spec.judge(t, before[t.id]) == spec.MISSED], [t.id for t in targets if spec.judge(t, after[t.id]) == spec.MISSED]
    return {"won": sum(cost.standing(new, world).values()) - sum(cost.standing(now, world).values()), "loss": weather.year(new, world)["loss"] - weather.year(now, world)["loss"], "kg": new.kg() - now.kg(),
            "work": work(new, world) - work(now, world), "breaks": [name for name in then if name not in was], "mends": [name for name in was if name not in then]}


# ---- insulation, step by step

STEPS = [["10 mm more wall", "panel.wall", 0.010], ["10 mm more roof", "panel.roof", 0.010], ["10 mm more floor", "panel.floor", 0.010], ["better windows", "windows.u", -0.1],
         ["a better fan", "services.heat_recovery", 0.05]]


def stand(kit, world, name=""):
    """Where a house stands on the ladder."""
    warm = weather.year(kit, world)
    return {"step": name, "loss": warm["loss"], "price": sum(cost.standing(kit, world).values()), "kg": max(kit.panel_kg("wall"), kit.panel_kg("roof"), kit.panel_kg("floor")),
            "won": warm["won"], "won_heater": warm["won_heater"], "wall": kit.T, "roof": kit.roof_T, "floor": kit.floor_T, "window": kit.design["windows"]["u"], "recovery": kit.design["services"]["heat_recovery"]}


def ladder(design, world):
    """From a design upward: at each rung the step that saves the most heat for its price, until a piece is too heavy to lift, the load too large for its container, or nothing better is on sale."""
    now, goal = copied(design), world["goal"]
    kit = Kit(now)
    out = [stand(kit, world, "as it is")]
    while len(out) < 200:
        best, here = None, out[-1]
        for name, path, by in STEPS:
            new = tried(now, [[path, round(value_of(now, path) + by, 4)]])
            if new is None or max(new.pieces_kg().values()) > goal["lift"] or max(moves.container(new, world).values()) > 1 or new.kg() + new.anchor_kg() > goal["load"]:
                continue
            there = stand(new, world, name)
            saved = here["loss"] - there["loss"]
            if saved > 1e-9 and (best is None or (there["price"] - here["price"]) / saved < best[0]):
                best = [(there["price"] - here["price"]) / saved, there, new.design]
        if best is None:
            break
        best[1]["won_for_each"] = best[0]                       # won for each W/K less
        out.append(best[1])
        now = best[2]
    return out


def worth_it(world, heater=False):
    """What a W/K less is worth over the house's life: the heat it saves each winter, with interest."""
    e, n = CATALOG["energy"], world["life"]
    a_year = 24 * e["degree_days"] / 1e3 * e["price_kwh"] / (1 if heater else e["season"])
    i = n["interest"]
    return a_year * (1 - (1 + i) ** -n["years"]) / i
