"""Category 3, plugs in: current, connections at a move, frost on the water pipe, fresh air. Works on a [services] table and a few numbers of the house."""
from math import log, pi

from .catalog import CATALOG
from .kit import WAYS
from .reading import Reading


def ways(services):
    return [CATALOG["connect"][services[way]] for way in WAYS]


def frost_hours(pipe, insulation, outside=-15.0, start=5.0):
    """Hours until ice blocks a standing water pipe: cooled from `start` to 0 °C, then a fifth of its water frozen."""
    inner, foam = pipe - 0.004, 0.035
    around = 1 / (10 * pi * (pipe + 2 * insulation))                                    # still-ish air on the outside
    resistance = log((pipe + 2 * insulation) / pipe) / (2 * pi * foam) + around          # K for each W a metre
    loss = -outside / resistance
    water = pi / 4 * inner ** 2 * 1000                                                   # kg a metre
    return (water * 4186 * start + water * 334e3 * 0.2) / loss / 3600


# ---- how far each connection may reach

def voltage_lost(amps, metres, mm2, volts=220):
    """The share of the voltage a copper cable loses, there and back."""
    return 2 * amps * metres * 0.0225 / mm2 / volts             # ohm mm2/m, a warm cable


def pressure_lost(litres_a_minute, metres, inner):
    """kPa lost in a smooth plastic pipe (Blasius)."""
    speed = litres_a_minute / 60e3 / (pi / 4 * inner ** 2)
    friction = 0.316 / (speed * inner / 1.1e-6) ** 0.25
    return friction * metres / inner * 1000 * speed ** 2 / 2 / 1e3


def reaches(amps, floor_height, depth=0.0):
    """Metres from the house to the site's own connection that each way may cover. depth: of the sewer's inlet below the ground."""
    r = CATALOG["reach"]
    return {"plug": r["volts_lost"] / voltage_lost(amps, 1.0, r["cable"]), "hose": r["bar_lost"] / pressure_lost(r["tap"], 1.0, r["pipe"]),
            "drain": max(0.0, floor_height - 0.15 + depth) / r["drain_fall"], "pumped drain": 100.0}


def cost_of(way, metres, services):
    """Person-hours at every move, and won once, to connect the house one way over this distance."""
    better = way.get("price_recovery", 0) * max(0.0, services["heat_recovery"] - 0.75)
    return [way["person_hours"] + way.get("minutes_m", 0) * metres * 2 / 60, way.get("price", 0) + better + way.get("price_m", 0) * metres]


def hookup(services):
    """Person-hours to connect the house, and what the ways cost in won."""
    hours, won = {}, {}
    for way in ways(services):
        hours[way["name"]], won[way["name"]] = cost_of(way, services["reach"], services)
    return hours, won


def read(services, volume, night_kw, world):
    w, out = world["winter"], {}
    power = CATALOG["connect"][services["cooling"]].get("heat_pump", w["heat_pump"])
    heating = night_kw / power
    out["amps"] = Reading((heating + w["other_power"]) * 1e3 / w["volts"], detail={"kW": {"heat pump on the cold night": heating, "water heater, hob and the rest": w["other_power"]}})

    trades = [way["name"] for way in ways(services) if way["trade"]]
    out["trades"] = Reading(len(trades), note="; ".join(trades))
    hours, _ = hookup(services)
    out["hookup_hours"] = Reading(sum(hours.values()), "estimated", detail={"person-hours": hours})

    if services["riser_drains_itself"]:
        out["frost"] = Reading(168, note="a week or more: the pipe is empty")
    else:
        hours = {f"with {mm:g} mm of foam": frost_hours(services["riser_pipe"], mm / 1e3, w["outside"]) for mm in (0, 20, 50, 100)}
        out["frost"] = Reading(frost_hours(services["riser_pipe"], services["riser_insulation"], w["outside"]), detail={"hours until blocked": hours})

    out["fresh_air"] = Reading(services["fan"] / volume, detail={"m3 an hour": {"fan": services["fan"], "needed for half the room's air": volume / 2}})
    return out
