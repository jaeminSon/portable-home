"""Seven questions people ask about a small house, answered in plain words from the numbers of one kit.

Each answer: {id, question, short, say: sentences, heading, bars: [{name, value, text}], limit: where a bar would be full or None,
chart: None or {x, y, lines: [{name, points}], marks}, view: what the page shows on the house}. prove.py writes them into
docs/proof.md; the page runs a translation of this file for the house on screen.
"""
from . import best, services, weather
from .catalog import CATALOG
from .stays_put import INSIDE_BROKEN, G, Strength, gust_pressure

WALL_CHECKS = ["Wall panel at a corner: skin", "Wall panel at a corner: foam", "Panel strips beside a window: skin", "Panel strips beside the door: skin", "Rivets at the walls' heads and feet", "Pins between the end walls' panels", "End walls, held square by their rods",
               "End walls, held square by their panels", "Diagonal rods M10 in the end walls", "Tubes under the end walls", "End wall panel's foot, pressed at a corner"]


def bars_of(checks, names=None, prefix=""):
    """The most loaded checks first, as bars."""
    out = [{"name": prefix + name, "value": share, "text": f"{share:.0%}"} for name, share in checks.items() if (names is None or name in names) and share > 0.005]
    return sorted(out, key=lambda bar: -bar["value"])


def used(share, whose="its"):
    """A share of strength in words."""
    return f"{share:.0%} of {whose} strength" + ("" if share <= 1 else " (too much)")


def tonnes(kn):
    return f"{kn:.0f} kN (the weight of {kn / G:.1f} t)"


def walls(k, world, s):
    goal, out = world["goal"], {}
    storm = s.wind(goal["gust_inland"], "inland", True)
    bars = bars_of(storm, WALL_CHECKS)
    held = "steel rods pull the roof down on them" if k.pinned else "cam locks and rods hold them"
    out["short"] = f"The panels stand on steel, and {held}. In a {goal['gust_inland']:g} m/s gust the most loaded place uses {used(bars[0]['value'])}."
    push = 1.3 * gust_pressure(goal["gust_inland"]) * (k.H / 2 + k.roof_T + k.rise / 2) * k.L / 2
    say = [f"Each wall panel is a shelf between floor and roof: two steel skins {(k.T - k.skin) * 1e3:.0f} mm apart carry the bending, the core between them the shear.",
           f"The roof is one stiff plate. It hands half of the wind on the long walls, {tonnes(push)}, to each end wall."]
    if k.railed:
        rods = 2 * len(k.rod_joints("coast")) + 2 * (k.end - 1)
        more = f", {rods} at the coast" if rods > k.ties else ""
        say.append(f"There every panel would like to tip over its lower corner. The rod at its other edge holds it back: {k.ties} rods in all{more}, each good for {k.rod['strength']:.0f} kN.")
        say.append("Rivets and pins at the head and the foot keep the panels from sliding.")
    else:
        say.append("There the panels are locked to each other and work as one wall.")
    return {**out, "id": "walls", "question": "How do the walls stand?", "say": say, "heading": "Share of strength used in the storm", "bars": bars[:6], "limit": 1.0, "chart": None, "view": "gust_inland"}


def floor(k, world, s, readings):
    gust = world["goal"]["gust_inland"]
    push, count, loose = s.side(gust_pressure(gust)), k.anchor_count("inland"), s.loose()
    bent, limit = s.wind(gust, "inland", True)["Anchors, pushed sideways"], readings["gust_inland"].value
    a = k.anchor("inland", "edge")
    say = [f"A {gust:g} m/s gust pushes the house sideways with {tonnes(push)}. {count} ground screws share it, {push / count:.1f} kN each, and use {used(bent, 'their')}.",
           f"If the house only stood on wet ground, it would slide at {loose['slides']:.0f} m/s, tip over at {loose['tips over']:.0f} and lift off at {loose['lifts off']:.0f}.",
           f"A screw is a steel tube {a['shaft'] * 1e3:.0f} mm thick and {a['length']:g} m long. Each one is pulled with {a['pull_test']:g} kN before the floor goes on, and comes out again when the house moves.",
           "The floor panels lie on the steel tubes. " + ("Pins on the tubes hook into their steel edges, so none can slide off." if k.pinned else "Bolts hold them there.")]
    speeds = [["slides, if it only stood there", loose["slides"]], ["tips over, if it only stood there", loose["tips over"]], ["lifts off, if it only stood there", loose["lifts off"]], ["what it must stand", gust], ["what it stands with its screws", limit]]
    return {"id": "floor", "question": "Why does the floor not slip?", "short": f"It is screwed to the ground. Without its {count} screws a {loose['slides']:.0f} m/s gust would push it away; with them it stands {limit:.0f} m/s.", "say": say,
            "heading": "Gusts, m/s", "bars": [{"name": name, "value": v, "text": f"{v:.0f}"} for name, v in speeds], "limit": None, "chart": None, "view": "gust_inland"}


def roof(k, world, s):
    goal = world["goal"]
    snow, storm = s.snow(goal["snow"]), s.wind(goal["gust_inland"], "inland", True)
    worst, left, sag = bars_of(snow), s.fall_left(goal["snow"]), s.sag(goal["snow"])
    lift, weight = (0.7 + INSIDE_BROKEN) * gust_pressure(goal["gust_inland"]) * k.L * k.W, s.roof_load * k.L * k.W
    rods = max(v for name, v in storm.items() if name.startswith("Tie rod") or name == "End walls, held square by their rods")
    say = [f"Rain: the roof falls {k.fall * 100:.0f} cm in every metre. When {goal['snow']:g} kPa of snow has lain on it for weeks, its panels sag {sag:.0f} mm and {left * 100:.1f} cm in a metre are left at the eaves, " + ("so no water stands on it." if left > 0.005 else "so water would stand there."),
           f"Snow: the core carries it across to the walls and the middle. It uses {used(worst[0]['value'])}, counted for snow that lies for weeks, when foam holds only {s.foam['roof']['weeks']:.0%} of what it holds for a minute.",
           f"Wind: a {goal['gust_inland']:g} m/s gust lifts the roof with {tonnes(lift)}, and the roof weighs only {weight / G:.1f} t. The upright rods hold the rest down and use {used(rods, 'their')}."]
    say.append("A tube across the eaves at every joint keeps the two slopes from sliding apart." if k.tied else f"Down the middle a steel beam on {k.posts} posts carries it" + (", and a steel stud at every seam holds it on the beam." if k.studs else ", bolted on."))
    bars = [*bars_of(snow, None, "Snow. ")[:4], *bars_of(storm, ["Pins at the roof panels' corners", "Roof bolts M10, sideways", "Cam locks along the roof's seams", "Ridge studs", "End walls, held square by their rods"], "Storm. ")[:3]]
    return {"id": "roof", "question": "How does the roof stand rain, snow and wind?", "short": f"It falls to both sides, its core is thick enough for weeks of snow, and rods tie it to the ground. Under {goal['snow']:g} kPa of snow it uses {used(worst[0]['value'])}.", "say": say,
            "heading": "Share of strength used", "bars": bars, "limit": 1.0, "chart": None, "view": "snow"}


def warmth(k, world, readings):
    warm, parts, steps = weather.year(k, world), weather.heat_loss(k), best.ladder(k.design, world)
    air = warm["loss"] - sum(parts.values())
    first, last = steps[0], steps[-1]
    pump, heater, most = best.worth_it(world), best.worth_it(world, True), world["goal"]
    say = [f"For every degree between inside and outside {warm['loss']:.1f} W go out. That is {warm['heat']:,.0f} kWh in a winter in Seoul: about {warm['won'] / 1e3:,.0f} thousand won with the heat pump, {warm['won_heater'] / 1e3:,.0f} with a plain heater."]
    if len(steps) > 1:
        say.append(f"The most that still fits: {last['loss']:.1f} W, {1 - last['loss'] / first['loss']:.0%} less, for {(last['price'] - first['price']) / 1e6:.1f} million won more. Then a panel gets too heavy for two people or the container is full: walls {last['wall'] * 1e3:.0f} mm, roof {last['roof'] * 1e3:.0f}, floor {last['floor'] * 1e3:.0f}, windows {last['window']:g} W/m²K, a fan that gives back {last['recovery']:.0%}.")
        say.append(f"The cheapest next step is {steps[1]['step']}: {steps[1]['won_for_each'] / 1e3:,.0f} thousand won for each W. Over {world['life']['years']} years a W saved is worth {pump / 1e3:,.0f} thousand won with the heat pump and {heater / 1e3:,.0f} with a plain heater. " +
                   ("So more insulation pays with a plain heater only." if pump < steps[1]["won_for_each"] <= heater else "So this step pays for itself." if steps[1]["won_for_each"] <= pump else "So more insulation than this does not pay for itself."))
    say.append(f"Near every edge a slot cuts the inside skin, so no sheet of steel runs from the cold into the room. On the design night the coldest corner stays at {readings['coldest_corner'].value:.1f} °C. The law asks for {most['u_wall']:g}, {most['u_roof']:g} and {most['u_floor']:g} W/m²K in wall, roof and floor.")
    rows = [*[[name, v] for name, v in parts.items()], ["air", air]]
    chart = {"x": "million won more", "y": "W for each degree", "lines": [{"name": "the cheapest steps, one after the other", "points": [[(p["price"] - first["price"]) / 1e6, p["loss"], p["step"]] for p in steps]}]}
    return {"id": "warmth", "question": "How is the heat kept inside, and what is the most one can do?", "short": f"{k.T * 1e3:.0f} mm of {k.panel['wall_core']} in the walls, {k.roof_T * 1e3:.0f} in the roof, {k.floor_T * 1e3:.0f} in the floor. {warm['loss']:.0f} W go out for every degree.", "say": say,
            "heading": "Where the heat goes, W for each degree", "bars": sorted([{"name": name, "value": v, "text": f"{v:.1f}"} for name, v in rows], key=lambda bar: -bar["value"]), "limit": None, "chart": chart, "view": "cold_night"}


def work(k, ways):
    """Person-hours of some ways to connect a house, as bars. ways: names in catalog.toml."""
    s, out = k.design["services"], []
    for name in ways:
        way = CATALOG["connect"][name]
        hours, _ = services.cost_of(way, s["reach"], s)
        out.append({"name": way["name"], "value": hours, "text": f"{hours:.1f} h"})
    return out


def power(k, readings, far):
    s, amps = k.design["services"], readings["amps"].value
    wires = work(k, ["plug", "plug-in skirting", "wires in the panels"])
    own, _ = services.cost_of(CATALOG["connect"][s["wiring"]], s["reach"], s)
    say = [f"The house draws {amps:.0f} A on the coldest night. One cable of {CATALOG['reach']['cable']:g} mm² with a plug brings that, up to {far['plug']:.0f} m from the site's box; beyond that the lights would dim.",
           "Inside, the sockets sit in a skirting duct whose pieces plug into each other, with a box of breakers beside the door. No wire runs in a panel, so a panel can stand anywhere." if s["wiring"] == "plug-in skirting" else "Inside, wires run in tubes in the panels. An electrician pulls them at every move.",
           "The site's own box and its earth rod are an electrician's work, once."]
    return {"id": "power", "question": "How is electricity connected?", "short": f"One plug outside, and {own:.1f} person-hours inside.", "say": say, "heading": "Person-hours at every move", "bars": wires, "limit": None, "chart": None, "view": "hookup_hours"}


def water(k, readings, far):
    s = k.design["services"]
    hours, won = services.cost_of(CATALOG["connect"][s["water"]], s["reach"], s)
    dry = "A valve lets the pipe run empty when the water stops, so frost finds nothing to burst." if s["riser_drains_itself"] else f"The pipe stands in {s['riser_insulation'] * 1e3:.0f} mm of foam. Without power it is blocked by ice after {readings['frost'].value:.0f} hours at −15 °C."
    say = ["One hose coupling in the floor hatch joins the house to the site's tap. Every pipe inside comes ready with kitchen and bathroom.", dry,
           f"A {CATALOG['reach']['pipe'] * 1e3:.0f} mm pipe brings {CATALOG['reach']['tap']:g} litres a minute over {far['hose']:.0f} m before a bar of pressure is lost.",
           f"On the ground the pipe lies in foam with a heating cable. Each metre takes {CATALOG['connect'][s['water']]['minutes_m']:g} minute for two people and {CATALOG['connect'][s['water']]['price_m']:,} won once."]
    return {"id": "water", "question": "How does water come in?", "short": f"Through one hose coupling: {hours:.1f} person-hours.", "say": say, "heading": "Person-hours at every move", "bars": work(k, [s["water"]]), "limit": None, "chart": None, "view": "hookup_hours"}


def sewage(k, far):
    s, lines = k.design["services"], []
    for name, label in (("drain", "drain that falls by itself"), ("pumped drain", "pump and thin hose")):
        end = min(60.0, far[name])
        lines.append({"name": label, "points": [[end * i / 12, services.cost_of(CATALOG["connect"][name], end * i / 12, s)[0], ""] for i in range(13)]})
    here = min(("drain", "pumped drain") if s["reach"] <= far["drain"] else ("pumped drain",), key=lambda name: services.cost_of(CATALOG["connect"][name], s["reach"], s)[0])
    pump = CATALOG["connect"]["pumped drain"]["price"]
    hours, _ = services.cost_of(CATALOG["connect"][s["sewage"]], s["reach"], s)
    say = [f"A 100 mm pipe with a rubber coupling falls 1 in 80 to the site's sewer. From {k.design['house']['clearance']:g} m above the ground that reaches {far['drain']:.0f} m, if the sewer's inlet lies at the ground.",
           f"A pump box under the floor and a 32 mm hose need no fall, reach {far['pumped drain']:.0f} m and take less work for every metre. The pump costs {pump:,} won and needs power.",
           (f"With {s['reach']:g} m to the site's sewer the least work is the " if s["reach"] else "Right beside the site's sewer the least work is the ") + ("pump, by a little. " if here == "pumped drain" and s["reach"] < 2 else "pump. " if here == "pumped drain" else "pipe. ")
           + (f"The kit takes the pipe all the same while it reaches: it needs no power, has nothing that wears out and costs {pump:,} won less." if s["sewage"] == "drain" and here == "pumped drain" else ""),
           "Where no sewer is near, a tank or a small treatment plant is the site's part, with its own permit. It is not in the price."]
    return {"id": "sewage", "question": "Where does the sewage go?", "short": f"Out through the same hatch, {'by its own fall' if s['sewage'] == 'drain' else 'pumped through a thin hose'}: {hours:.1f} person-hours.", "say": say, "heading": "Person-hours at every move", "bars": work(k, ["drain", "pumped drain"]), "limit": None,
            "chart": {"x": "metres to the sewer", "y": "person-hours", "lines": lines}, "view": "hookup_hours"}


def answers(kit, world, readings):
    s = Strength(kit, world)
    far = services.reaches(readings["amps"].value, kit.design["house"]["clearance"])
    return [walls(kit, world, s), floor(kit, world, s, readings), roof(kit, world, s), warmth(kit, world, readings), power(kit, readings, far), water(kit, readings, far), sewage(kit, far)]
