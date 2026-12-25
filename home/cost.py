"""Category 6, lifetime cost: the shell from its materials and hours, a move, and the cost of a month."""
from math import ceil

from .catalog import CATALOG
from .moves import hours
from .reading import Reading
from .services import hookup


def line_panels(kit, prices):
    """Won for the panels bought from a continuous line: by the square metre, a narrow one as half or a whole one; thicker skins by the kilogram."""
    out = 0.0
    for k in kit.kinds:
        width = kit.A if not k["cut"] else kit.A * ceil(2 * k["width"] / kit.A - 1e-6) / 2
        core = kit.cores[k["role"]]
        a_metre = core["price_m2"] + core["price_mm"] * k["thick"] * 1e3 + (kit.skin - 0.0005) * 2 * 7850 * prices["skins"]
        out += k["count"] * width * k["long"] * a_metre
    wall = kit.cores["wall"]
    return out + (kit.gables * 1.3 * (wall["price_m2"] + wall["price_mm"] * kit.T * 1e3) if kit.rise > 0.1 else 0)


def shell(kit, world):
    """Won for the shell as it leaves the factory: materials, bought parts and hours, before the margin."""
    p, k, own = world["prices"], kit, CATALOG["finish"]
    materials = {}
    for part in k.parts():
        for name, kg in part.materials.items():
            if name in p:
                materials[name] = materials.get(name, 0) + kg * p[name]
            if name == "angles":
                materials["steel"] = materials.get("steel", 0) + kg * p["steel"]
            if name == "caps":
                materials["plastic caps"] = materials.get("plastic caps", 0) + kg * own["cap_price"]
    if not k.pressed:
        materials["panels from the line"] = line_panels(k, p)
        materials["foam"] = 0
    fire, roof, w = k.design["fire"], k.W * k.L * k.design["roof"]["extra_board"], k.design["windows"]
    glass = k.windows * k.window_area * (1.2 - w["u"]) + k.door_area * (1.2 - k.design["door"]["u"])        # better or worse than the ordinary ones
    shaded = k.windows * k.window_area * max(0.0, 0.5 - w["sun"])
    bought = {"windows and door": k.opening_area * p["opening"] + glass * CATALOG["window"]["better"] + shaded * CATALOG["window"]["less_sun"], "roof cover": (k.W + 0.5) * (k.L + 0.5) * p["roof_cover"] if k.covered else 0,
              "roof board": roof * p["roof_board"], "post heads, lift and cradles": k.posts * p["post_head"] + p["lift_and_cradles"],
              "blinds": k.windows * p["blind"] * k.blind(), "valve that empties the water pipe": p["drain_valve"] if k.design["services"]["riser_drains_itself"] else 0,
              "alarms and extinguishers": fire["alarms"] * p["alarm"] + fire["extinguishers"] * p["extinguisher"],
              "springs under the rods": 0 if k.pressed else k.ties * own["spring_price"]}
    work = ((0.6 if k.pressed else own["cut_hours"]) * k.panels + 2.5 * k.openings + 12 + 0.5 * k.L / k.A + own["corner_hours"] * (k.corner_plates + 1.4 * k.link_corners)) * p["hour"]
    return {**materials, **bought, "factory hours": work}


def standing(kit, world):
    """Won for the house standing on its anchors inland, delivered for the first time."""
    p, inside = world["prices"], shell(kit, world)
    _, way = hookup(kit.design["services"])
    out = {**{name: v * p["margin"] for name, v in inside.items() if v}, "anchors": p["anchors_fixed"] + p["anchor"] * kit.anchor_kg() + p["post_on_screw"] * kit.posts,
           "first delivery": p["first_delivery"]}
    if sum(way.values()):
        out["fan, wiring, cooler, pipes to the site's connections"] = sum(way.values())
    return out


def coast_set(kit, world):
    """What a site at the coast needs on top of the inland set, and nobody carries anywhere else: {pieces: {name: count}, kg, won, hours for two people}."""
    k, p, own, least, walls = kit, world["prices"], CATALOG["finish"], CATALOG["minutes"], kit.design["end_walls"]
    more = lambda count: max(0, count("coast") - count("inland"))
    rods = more(lambda site: 2 * len(k.rod_joints(site))) if k.pinned else 0
    studs = more(lambda site: len(k.stud_joints(site))) if k.studs else 0
    links = more(lambda site: 2 * (k.end - 1) * walls["plates_" + site])
    diagonals, screws = more(lambda site: 4 * walls["rods_" + site]), more(lambda site: k.anchor_count(site))
    steel = rods * (k.rod_kg() + own["plate_kg"]) + studs * own["stud_plate_kg"] + links * own["link_kg"] + diagonals * 3.5
    heavier = max(0, k.anchor_kg("coast") - k.anchor_kg("inland"))
    won = (steel * p["steel"] + studs * own["stud_kg"] * p["stainless"] + rods * own["spring_price"]) * p["margin"] + heavier * p["anchor"]
    minutes = rods * least["rod"] + studs * least["stud"] + links * least["link"] + diagonals * world["minutes"]["tie"] + screws * world["minutes"]["screw"]
    pieces = {"upright rods with their plates": rods, "ridge studs": studs, "plates between the end walls' panels": links, "diagonal rods": diagonals, "more ground screws": screws}
    return {"pieces": {name: count for name, count in pieces.items() if count}, "kg": steel + studs * own["stud_kg"] + heavier, "won": won, "hours": minutes / 60}


HEAPS = {"Panels": ["panels from the line", "skins", "foam", "rails", "locks", "gaskets", "plastic caps", "glass_fibre", "second_skins"], "Windows and door": ["windows and door", "blinds"],
         "Tubes, rods, lift": ["steel", "stainless", "post heads, lift and cradles", "springs under the rods"], "Work in the factory": ["factory hours"], "Ground screws, tools, tests": ["anchors"],
         "Fan, wiring, cooler, pipes": ["fan, wiring, cooler, pipes to the site's connections"], "Floor boards": ["plywood", "vinyl"], "Roof cover": ["roof cover", "roof board"],
         "Alarms and valve": ["alarms and extinguishers", "valve that empties the water pipe"], "First delivery": ["first delivery"]}


def heaps(kit, world):
    """The price of the standing house in a few heaps, won. Whatever no heap names goes to the last one."""
    left = standing(kit, world)
    out = {name: sum(left.get(line, 0) for line in lines) for name, lines in HEAPS.items()}
    named = [line for lines in HEAPS.values() for line in lines]
    out["Other parts"] = sum(v for line, v in left.items() if line not in named)
    return {name: v for name, v in out.items() if v > 0}


def move(kit, world):
    p = world["prices"]
    return {"truck": p["truck"], "screw driver": p["machine"], "two people": 2 * sum(hours(kit, world).values()) / 8 * p["day"]}


def month(price, one_move, world):
    """Won a month over the house's life: the price repaid with interest, repairs and moves."""
    n = world["life"]
    i = n["interest"]
    repay = price * (i / (1 - (1 + i) ** -n["years"]) if i else 1 / n["years"])
    return {"the price, with interest": repay / 12, "repairs": n["repairs"] * price / 12, "moves": n["moves"] * one_move / n["years"] / 12}


def read_month(price, one_move, world):
    parts = month(price, one_move, world)
    return Reading(sum(parts.values()) / 1e3, "estimated", detail={"thousand won a month": {k: v / 1e3 for k, v in parts.items()}})


def read(kit, world):
    price, one_move, own, serve = standing(kit, world), move(kit, world), world["prices"], kit.design["services"]
    _, ways = hookup(serve)
    apart = sum(ways[CATALOG["connect"][serve[way]]["name"]] for way in ("air", "cooling"))
    million = {name: price[name] / 1e6 for name in sorted(price, key=lambda name: -price[name])}
    return {"price_m2": Reading(sum(price.values()) / 1e6 / kit.inside, "estimated", f"{(sum(price.values()) - apart) / 1e6 / kit.inside:.3f} without the fan and the air conditioner, which this category leaves out" if apart else "",
                                {"million won in all": million}),
            "move_cost": Reading(sum(one_move.values()) / 1e6, "estimated", f"{(own['truck'] + own['machine']) / 1e6:.2f} with your own hands", {"million won": {k: v / 1e6 for k, v in one_move.items()}}),
            "month_cost": read_month(sum(price.values()), sum(one_move.values()), world)}
