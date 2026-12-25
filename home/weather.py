"""Category 2, keeps weather out: insulation, cold bridges at the joints, a winter night, a summer day, damp corners."""
from math import asin, cos, exp, pi, radians, sin

from .catalog import CATALOG
from .joints import AIR, BOARD, PLYWOOD, STAINLESS, VINYL, joint
from .reading import Reading


# ---- insulation

def layers(kit, role):
    """The plain panel from air to air, m2K/W: the still air on both sides, the foam, and what lies on it."""
    thick = {"wall": kit.T, "roof": kit.roof_T, "floor": kit.floor_T}[role]
    extra = {"wall": 0, "roof": kit.design["roof"]["extra_board"] / BOARD, "floor": 0.012 / PLYWOOD + 0.002 / VINYL}[role]
    return {"air": {"wall": 0.13, "roof": 0.10, "floor": 0.17}[role] + 0.04, "foam": (thick - 2 * kit.skin) / kit.cores[role]["core_conductivity"], "extra": extra}


def u_values(kit):
    """W/m2K of a wall, the roof and the floor, away from joints."""
    return {role: 1 / sum(layers(kit, role).values()) for role in ("wall", "roof", "floor")}


def joints(kit):
    """For each kind of joint: heat lost beyond the plain panels, W/mK, and the coldest inside surface (0 outside, 1 inside)."""
    T, R, F, p = kit.T, kit.roof_T, kit.floor_T, kit.cores["wall"]
    wall, roof, floor = [kit.cores[role]["core_conductivity"] for role in ("wall", "roof", "floor")]
    return {"wall": joint(p, "wall", T, wall), "roof": joint(p, "roof", R, roof), "floor": joint(p, "floor", F, floor),
            "foot": joint(p, "foot", (T + F) / 2, (wall + floor) / 2), "head or corner": joint(p, "head or corner", (T + R) / 2, (wall + roof) / 2)}


# ---- winter

def blocks(kit, u):
    """W a degree lost through the strips of hard foam in the inner ends of the floor and roof panels, beyond the foam they replace."""
    if kit.pressed:
        return 0.0
    own, out = CATALOG["finish"], 0.0
    for role in ("roof", "floor"):
        parts = layers(kit, role)
        foam = parts["foam"] * kit.cores[role]["core_conductivity"] / own["block_conductivity"]
        out += 2 * own["block"] * kit.L * (1 / (parts["air"] + foam + parts["extra"]) - u[role])
    return out


def heat_loss(kit):
    """W for each degree of difference, by where it goes, without the air."""
    d, u, j = kit.design, u_values(kit), joints(kit)
    frames = kit.windows * 2 * (d["windows"]["width"] + d["windows"]["height"]) + 2 * (d["door"]["width"] + d["door"]["height"])
    steep = kit.slope / kit.B
    return {"walls": kit.wall_area * u["wall"], "roof": kit.inside * steep * u["roof"], "floor": kit.inside * u["floor"],
            "windows and door": kit.windows * kit.window_area * d["windows"]["u"] + kit.door_area * d["door"]["u"],
            "joints": sum(j[name]["loss"] * metres for name, metres in kit.joints.items()) + frames * 0.03 + blocks(kit, u)
                      + (kit.bolts * 58e-6 / kit.T + kit.studs * 84.3e-6 / kit.roof_T) * STAINLESS}


def night(loss, volume, fan, recovery, world):
    """kW to keep the house warm on the design night, by where the heat goes. `loss` is W per degree, by part."""
    w = world["winter"]
    degrees = w["inside"] - w["outside"]
    air = {"fresh air": fan * AIR * (1 - recovery), "leaks": w["leaks"] * volume * AIR}
    return {name: v * degrees / 1e3 for name, v in {**loss, **air}.items()}


def year(kit, world):
    """What a winter takes: W a degree with the air, kWh of heat, and won for it with a heat pump and with a plain heater."""
    e, serve = CATALOG["energy"], kit.design["services"]
    loss = sum(heat_loss(kit).values()) + (serve["fan"] * (1 - serve["heat_recovery"]) + world["winter"]["leaks"] * kit.volume) * AIR
    heat = loss * 24 * e["degree_days"] / 1e3
    return {"loss": loss, "heat": heat, "won": heat / e["season"] * e["price_kwh"], "won_heater": heat * e["price_kwh"]}


# ---- summer

def sun_taken_in(colour):
    """The share of the sun that a paint takes in, guessed from its colour (#rrggbb): 0.25 for white, 0.95 for black. A paint's data sheet knows better:
    some dark paints throw back the part of the sun one cannot see."""
    if len(colour) != 7 or colour[0] != "#":
        raise ValueError(f"{colour} is no colour: write it as #rrggbb, for example #f6f7f7")
    light = 0.0
    for start, weight in ((1, 0.2126), (3, 0.7152), (5, 0.0722)):
        v = int(colour[start:start + 2], 16) / 255
        light += weight * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4)
    return 0.95 - 0.70 * light


def sun_on(hour, summer):
    """Clear July sky (ASHRAE): the sun's height and direction, and its strength square on, W/m2. Hours by the sun."""
    tilt = radians(23.45 * sin(2 * pi * (284 + summer["day"]) / 365))
    turn, north = radians(15 * (hour - 12)), radians(summer["latitude"])
    height = asin(sin(north) * sin(tilt) + cos(north) * cos(tilt) * cos(turn))
    if height <= 0.02:
        return 0.0, (0.0, 0.0), 0.0
    south = sin(north) * cos(tilt) * cos(turn) - cos(north) * sin(tilt)
    west = cos(tilt) * sin(turn)
    return height, (south, west), 1085 * exp(-0.207 / sin(height))


def on_wall(hour, facing, summer):
    """Sun on a wall, W/m2. `facing`: degrees from south, west positive."""
    height, (south, west), beam = sun_on(hour, summer)
    square = south * cos(radians(facing)) + west * sin(radians(facing))
    return beam * (max(0.0, square) + 0.136 * 0.5 + 0.2 * 0.5 * (0.136 + sin(height)))


KNOWN = {}


def july(summer):
    """The same for every house, so worked out once. For each way it can be turned and each half hour: the air outside, the sun on its roof and on its four sides."""
    key = " ".join(f"{v:g}" for v in summer.values())
    if key not in KNOWN:
        hours = []
        mean, swing = (summer["hottest"] + summer["coolest"]) / 2, (summer["hottest"] - summer["coolest"]) / 2
        for turned in range(0, 360, 45):
            for half in range(10, 41):
                hour = half / 2
                height, _, beam = sun_on(hour, summer)
                hours.append([mean + swing * cos(2 * pi * (hour - 15) / 24), beam * (sin(height) + 0.136), [on_wall(hour, turned + 90 * side, summer) for side in range(4)]])
        KNOWN[key] = hours
    return KNOWN[key]


def hot_day(shell, world):
    """The hour with the most cooling, W by source, with the house turned the worst way.

    shell: walls, glass = m2 on each of the four sides, a quarter turn apart; roof, floor, volume; u = {wall, roof, floor,
    window}; sun = {wall, roof, glass}: shares taken in or let through; fan and recovery. Everything the sun brings counts at
    once: a light house stores little.
    """
    s, u, sun = world["summer"], shell["u"], shell["sun"]
    walls, glass = shell["walls"], shell["glass"]
    inside, leaks = s["inside"], world["winter"]["leaks"] * shell["volume"]                                         # m3/h
    air = shell["fan"] * (1 - shell["recovery"]) + leaks
    damp = (shell["fan"] + leaks) * 1.15 / 3600 * 2.45e6 * (s["damp_outside"] - s["damp_inside"])
    people = s["people"] * s["heat_a_person"] + s["appliances"]
    wall_u, roof_u, wall_sun, roof_sun = u["wall"], shell["roof"] * u["roof"], sun["wall"] / 17, sun["roof"] / 17
    warmed = shell["floor"] * u["floor"] + sum(glass) * u["window"] + air * AIR                                     # W a degree
    most, at = -1.0, None
    for hour in july(s):
        out, on_roof, on_sides = hour
        warm = out - inside
        total = warmed * max(0.0, warm) + roof_u * max(0.0, warm + roof_sun * on_roof - 4)
        for side in range(4):
            total += glass[side] * sun["glass"] * on_sides[side] + walls[side] * wall_u * max(0.0, warm + wall_sun * on_sides[side])
        if total > most:
            most, at = total, hour
    out, on_roof, on_sides = at
    warm = max(0.0, out - inside)
    return {"sun through glass": sum(glass[side] * sun["glass"] * on_sides[side] for side in range(4)),
            "walls": sum(walls[side] * wall_u * max(0.0, out - inside + wall_sun * on_sides[side]) for side in range(4)),
            "roof": roof_u * max(0.0, out - inside + roof_sun * on_roof - 4), "floor": shell["floor"] * u["floor"] * warm, "warmth through glass": sum(glass) * u["window"] * warm,
            "fresh air and leaks": air * AIR * warm + damp, "people and appliances": people}


def kit_shell(kit):
    d, w = kit.design, kit.design["windows"]
    more = (kit.windows + 1) // 2                         # windows in the first long wall
    glass = [more * kit.window_area, 0.0, (kit.windows - more) * kit.window_area, 0.0]
    gable = kit.gables / 2 if kit.rise > 0.1 else 0
    walls = [kit.L * kit.H - glass[0], kit.W * kit.H + gable - kit.door_area, kit.L * kit.H - glass[2], kit.W * kit.H + gable]
    return {"walls": walls, "glass": glass, "roof": kit.inside * kit.slope / kit.B, "floor": kit.inside, "volume": kit.volume, "u": {**u_values(kit), "window": w["u"]},
            "sun": {"wall": sun_taken_in(d["look"]["wall"]), "roof": sun_taken_in(d["look"]["roof"]), "glass": w["sun"] * (1 - w["shade"])},
            "fan": d["services"]["fan"], "recovery": d["services"]["heat_recovery"]}


def read(kit, world):
    u, w = u_values(kit), world["winter"]
    out = {f"u_{part}": Reading(v) for part, v in u.items()}
    kw = night(heat_loss(kit), kit.volume, kit.design["services"]["fan"], kit.design["services"]["heat_recovery"], world)
    out["cold_night"] = Reading(sum(kw.values()), detail={"kW": kw})
    hot = hot_day(kit_shell(kit), world)
    out["hot_day"] = Reading(sum(hot.values()) / 1e3, detail={"kW at the worst hour": {k: v / 1e3 for k, v in hot.items()}})
    corners = {name: w["outside"] + (w["inside"] - w["outside"]) * j["coldest"] for name, j in joints(kit).items()}
    out["coldest_corner"] = Reading(min(corners.values()), note="panel joints only, not the window frames", detail={"°C behind furniture": corners})
    out["airtight"] = Reading(None, "claimed", "no test yet")
    out["rain"] = Reading(None, "claimed", "no test yet")
    return out
