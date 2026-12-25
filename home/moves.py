"""Category 5, moves and repeats: weight, hours, truck and container."""
from math import ceil, floor

from .catalog import CATALOG
from .reading import Reading


def minutes_up(kit, world):
    """Minutes for two people, step by step, without the anchors."""
    m, own = world["minutes"], CATALOG["minutes"]
    pieces = ceil(kit.perimeter / kit.B - 1e-6)
    base = kit.tubes * 3 // kit.lines + (2 if kit.railed else 0)
    out = {"unload and sort": m["unload"], "base tubes, levelled": m["level_base"] + m["base_rail"] * base,
           "floor panels": (m["floor_panel"] + (0 if kit.pressed else own["clip"])) * kit.floor_panels,
           "strips at foot and head": 2 * m["strip"] * pieces if kit.pressed else 0,
           "wall panels": m["wall_panel"] * kit.wall_panels + (m["wall_panel"] * 4 if kit.rise > 0.1 and not kit.pinned else 0),
           "posts and beam": m["post_or_beam"] * (kit.posts + (0 if kit.tied else kit.tubes // kit.lines)) + own["tie_across"] * kit.across,
           "roof panels": m["roof_panel"] * kit.roof_panels}
    if kit.pinned:
        out["ridge studs and cap"] = own["ridge_cap"] + own["stud"] * kit.studs
        out["upright rods"] = m["tie"] * kit.diagonals + own["rod"] * kit.ties + own["link"] * kit.links
    else:
        out["through-bolts"] = m["bolt"] * kit.bolts
        out["eaves rail and tie rods"] = m["tie"] * (pieces + kit.ties + kit.diagonals)
    out["roof board"] = m["roof_board"] * kit.W * kit.L if kit.design["roof"]["extra_board"] else 0
    out["roof cover"] = m["roof_cover"] if kit.covered else 0
    out["skirt"] = m["skirt"] * pieces if kit.pressed else 0
    out["windows and door"] = m["opening"] * kit.openings
    out["floor boards, last checks"] = m["finish"]
    return out


def hours(kit, world):
    """Hours for two people: the shell up, the anchors in, the shell down, the anchors out."""
    m = world["minutes"]
    up, anchors = sum(minutes_up(kit, world).values()) / 60, m["screw"] * kit.anchor_count() / 60
    return {"up": up, "anchors in": anchors, "down": m["taking_down"] * up, "anchors out": m["screw_out"] * anchors}


def container(kit, world):
    """Panels lie flat in stacks, across the container if they fit through its door, or along it; the rest goes on and beside them."""
    t = world["truck"]
    long = max(k["long"] for k in kit.kinds) + 0.02
    across = floor(t["container_length"] / kit.A) if long <= t["door_width"] else 0
    along = floor(t["container_length"] / long) * floor(t["door_width"] / kit.A)
    stacks = max(1, across, along)
    thick = sum(k["count"] * (k["thick"] + 0.005) for k in kit.kinds)
    height = ceil(kit.panels / stacks) * thick / kit.panels + 0.10
    room = t["container_length"] * t["door_width"] * t["door_height"]
    return {"panel length against the door's width" if across else "panel length against the container's": long / (t["door_width"] if across else t["container_length"]),
            "stack against the door's height": height / t["door_height"], "volume, 85 % of the container used": kit.volume_packed() / (0.85 * room)}


def read(kit, world):
    heavy = kit.pieces_kg()
    out = {"lift": Reading(max(heavy.values()), detail={"kg": heavy}), "crane": Reading(0, note="roof panels go up on a hand-cranked lift")}
    h, steps = hours(kit, world), {k: v / 60 for k, v in minutes_up(kit, world).items() if v}
    out["up_hours"] = Reading(h["up"] + h["anchors in"], "estimated", detail={"hours for two people": {"anchors in": h["anchors in"], **steps}})
    out["down_hours"] = Reading(h["down"] + h["anchors out"], "estimated", detail={"hours for two people": {"shell": h["down"], "anchors out": h["anchors out"]}})
    parts = {"panels": sum(kit.panel_total().values()), "tubes and posts": sum(p.kg for p in kit.parts() if p.name in ("Steel tubes: base lines and middle beam", "Posts", "Ties across the eaves"))}
    out["load"] = Reading(kit.kg() + kit.anchor_kg(), detail={"kg": {**parts, "everything else": kit.kg() - sum(parts.values()), "anchors, inland": kit.anchor_kg()}})
    box = container(kit, world)
    out["container"] = Reading(max(box.values()) <= 1, detail={"share used": box})
    out["rebuilds"] = Reading(None, "claimed", "no test yet")
    return out
