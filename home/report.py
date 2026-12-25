"""docs/proof.md with its pictures, and docs/line-kit.svg for the README: written by prove.py from what it solved and from the model's own answers."""
from . import best, drawing, leave_out, score as S, services, spec
from .answers import answers
from .kit import Kit
from .moves import hours, minutes_up

DOCS, MAIN, BEFORE = S.ROOT / "docs", "line-kit", "brick-kit"
SHOTS = (("inland", "storm", "Storm inland"), ("coast", "storm", "Storm at the coast"), ("inland", "snow", "Snow"))         # what the picture shows: site, load, title
TIMES = 20                      # how much larger than life the picture bends the house
ENOUGH = 0.02                   # the formulas may lie this much below the finite elements before it is said


def table(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *["| " + " | ".join(str(v).replace("|", "/") for v in row) + " |" for row in rows], ""]


def two(v):
    return "–" if v is None else f"**{v:.2f}**" if v > 1.005 else f"{v:.2f}"


def house_picture(design, world):
    k, readings = Kit(design), spec.readings(design, world)
    coast = 2 * len(k.rod_joints("coast")) + 2 * (k.end - 1)
    facts = {"title": f"The {design['name'].lower()}", "about": f"{k.L:.2f} × {k.W:.2f} m outside, {k.inside:.0f} m² inside, {k.kg() / 1e3:.1f} t. No piece is heavier than {readings['lift'].value:.0f} kg.",
             "layers": [[f"Roof: {k.roof_panels} panels", f"{k.slope:.2f} m long, two abreast"], [f"Middle beam on {k.posts} posts", "it carries half of the snow"],
                        [f"Walls: {k.wall_panels} panels", f"{k.H:.2f} m tall, {k.windows:.0f} with a window,\none with the door"], [f"Floor: {k.floor_panels} panels", f"{k.B:.2f} m long, loose boards on top"],
                        [f"{k.anchor_count()} ground screws", "under steel tubes, no concrete"], [f"{k.ties} upright rods", f"tie the roof to the base,\n{coast} at the coast" if coast > k.ties else "tie the roof to the base"]]}
    (DOCS / f"{MAIN}.svg").write_text(drawing.apart(k, design, world, facts), encoding="utf-8")


def bent_picture(design, world, shots):
    goal = world["goal"]
    about = {"Storm inland": f"{goal['gust_inland']:g} m/s, a window broken", "Storm at the coast": f"{goal['gust_coast']:g} m/s, a window broken", "Snow": f"{goal['snow']:g} kPa, lying for weeks"}
    (DOCS / "proof-house.svg").write_text(drawing.bent(Kit(design), [{"title": title, "about": f"{about[title]}, bent {TIMES}×", "bent": shots[(site, load)], "wind": load == "storm"} for site, load, title in SHOTS]), encoding="utf-8")


def charts(found):
    by = {a["id"]: a for a in found}
    ladder, sewage = by["warmth"]["chart"], by["sewage"]["chart"]
    points = ladder["lines"][0]["points"]
    low = 5 * int(min(p[1] for p in points) / 5 - 1)
    same = max(i for i in range(1, len(points)) if all(p[2] == points[1][2] for p in points[1:i + 1]))            # how long the first kind of step is taken
    named = [(0, 0, f"as designed: {points[0][1]:.1f} W", (12, -8, "start")), (0, same, points[1][2], (6, 26, "start")), (0, len(points) - 1, f"the most that fits: {points[-1][1]:.1f} W", (0, 28, "end"))]
    (DOCS / "proof-warmth.svg").write_text(drawing.lines("What more insulation costs", "Each dot is the step that saves the most heat for its price", ladder, named, low), encoding="utf-8")
    named = [(0, len(sewage["lines"][0]["points"]) - 1, sewage["lines"][0]["name"], (14, 5, "start")), (1, round(0.8 * (len(sewage["lines"][1]["points"]) - 1)), sewage["lines"][1]["name"], (0, 28, "middle"))]
    (DOCS / "proof-sewage.svg").write_text(drawing.lines("Work to connect the sewage", "At every move, by the distance to the site's sewer", sewage, named), encoding="utf-8")


def both_ways(store):
    """The line kit's parts, by hand and by finite elements, at both sites."""
    here, there = [{r["name"]: r for r in store[MAIN][site]["table"]} for site in ("inland", "coast")]
    names = [*here, *[n for n in there if n not in here]]
    cells = lambda r: [two(r["hand"]), two(r["finite"]), r["case"] if r["finite"] > 0.005 else ""] if r else ["", "", ""]
    return table(["Part", "Inland: by hand", "finite elements", "in the", "Coast: by hand", "finite elements", "in the"], [[n, *cells(here.get(n)), *cells(there.get(n))] for n in names])


def other_kits(store, names):
    rows = []
    for n in names:
        for site in ("inland", "coast"):
            got = store[n][site]
            most = max(got["table"], key=lambda r: r["finite"])
            low = [f"{r['name'].lower()} {two(r['hand'])} / {two(r['finite'])}" for r in got["table"] if r["hand"] is not None and r["finite"] > r["hand"] + ENOUGH]
            rows.append([S.load(n)["name"], site, f"{most['name'].lower()}: {two(most['hand'])} / {two(most['finite'])}", "stands" if most["finite"] <= 1.005 else "**too much**", "; ".join(low) or "none"])
    return table(["Kit", "Site", "Most used part, by hand / finite elements", "", "Where the formula is the lower one"], rows)


def gone(world):
    """What the first kit had and the line kit does not need any more."""
    old, new = Kit(S.load(BEFORE)), Kit(S.load(MAIN))
    up = lambda k: hours(k, world)["up"] + hours(k, world)["anchors in"]
    spent, now = minutes_up(old, world), minutes_up(new, world)
    rows = [["Cam locks in the panels' edges", old.locks, "Pins put each panel in its place, rods press the house together. They were also overloaded in a storm."],
            ["Bolts through floor and roof panels", old.bolts, f"{spent['through-bolts'] / 60:.1f} h of work, a hole through the insulation each, and overloaded in a storm."],
            ["Roof cover with battens", 1, f"The panels' own steel is the roof, with a fall of {new.fall:.0%}. The cover took {spent['roof cover'] / 60:.0f} h at every move."],
            ["Skirt and its wedges", 1, f"The floor's steel edge ends in a drip. Saves {spent['skirt']:.0f} minutes."],
            ["Strips under and over the walls", 2 * old.side + 2 * old.end, f"Riveted on in the factory. Saves {spent['strips at foot and head']:.0f} minutes."],
            ["Eaves rail", 1, f"The roof panels' own steel edge does it. With the rods it took {spent['eaves rail and tie rods'] / 60:.1f} h; the rods alone take {now['upright rods'] / 60:.1f}."],
            ["Diagonal rods in the end walls", 4, "They crossed the door. The upright rods hold the end walls square."],
            ["Panels cut to a narrower width", sum(k["count"] for k in old.kinds if k["cut"]), "Two plain corners instead of a pinwheel, and a length in whole metres."],
            ["Posts at the ends of the middle beam", 2, "The end walls carry the beam's ends."]]
    return [f"The first kit has {old.pieces():,} pieces to handle and takes two people {up(old):.1f} h. This one has {new.pieces():,} and takes {up(new):.1f} h. What went, and what does its work now:", "",
            *table(["Part of the first kit", "Count", "Why it can go"], [[a, f"{b:,}", c] for a, b, c in rows])]


LIMITS = """- **Nothing here is a test.** The strength of the panels comes from makers' sheets of similar products. The chosen maker's own sheet, a pulled ground screw, a pin in its steel edge and one loaded panel have to confirm it.
- **Rain and air.** No calculation shows that the joints keep out driving rain, or how much air leaks. That needs a wall and a roof edge under a spray and in front of a fan.
- **Ten rebuilds.** How holes, seals and rivets look after ten moves is unknown.
- **Wind from a corner** is not calculated, only from the side and from the end, with the pressures the European code gives for these.
- **Soft ground.** Under {clay:.0f} kPa of clay strength the screws need more length, more of them, or mats.
- **How the steel behaves beyond its limit** is left out: the elements are elastic, joints may open and slip, and a skin counts as lost as soon as it would wrinkle.
- **An engineer** has to repeat this with the full Korean code (KDS 41) and sign it."""


def write(goal, store, shots=None, study=None):
    """docs/proof.md and its pictures. shots: the bent house for the picture, {(site, load): House.bent()}; without them the last picture stays. study: the lines of leave_out."""
    world, design = goal.world(), S.load(MAIN)
    kit, readings = Kit(design), spec.readings(design, world)
    found = answers(kit, world, readings)
    house_picture(design, world)
    charts(found)
    if shots:
        bent_picture(design, world, shots)
    cases = {(site, name): c for site in ("inland", "coast") for name, c in store[MAIN][site]["cases"].items()}
    lean, sag = [cases[(site, "storm")]["moved"]["sideways"] for site in ("inland", "coast")], cases[("inland", "snow")]["moved"]["roof"]
    out = ["# Why it stands, stays warm and connects easily", "",
           f"`python3 prove.py` writes this page from `designs/{MAIN}.toml`, the targets and the loads. Do not edit it by hand.", "",
           "Strength is worked out twice. The formulas (`home/stays_put.py`) are quick and score the designs. The finite elements (`home/fem.py`, `home/whole.py`) cut the whole house into small pieces, "
           f"{store[MAIN]['inland']['nodes']:,} points with {store[MAIN]['inland']['springs']:,} springs for the joints, and let joints open, slip and press. The two share only the loads and the strength of each part. "
           "Where they differ, the formula has to be on the safe side; `tests/test_whole.py` lets it be lower by 0.02, and by a tenth more where a part uses less than 0.6 of its strength. A share is the load on a part over its strength, with load and safety factors in it: 1 is the limit.", "",
           "## In short", "", *table(["Question", "Answer"], [[f"[{a['question']}](#{anchor(a['question'])})", a["short"]] for a in found]),
           "## The house under load", "", "![The finite-element house in a storm inland, in a storm at the coast and under snow](proof-house.svg)", "",
           f"In the storm the walls lean {lean[0]:.0f} mm inland and {lean[1]:.0f} mm at the coast. Under the snow the roof sags {sag:.0f} mm. Inland every second joint of the eaves has no rod: there the edge lifts a little, and a stud at the ridge holds the panel instead.", ""]
    for a in found:
        out += [f"## {a['question']}", "", a["short"], "", *[f"- {line}" for line in a["say"]], ""]
        if a["id"] in ("warmth", "sewage"):
            out += [f"![{a['chart']['y']} by {a['chart']['x']}](proof-{a['id']}.svg)", ""]
        out += table([a["heading"], ""], [[bar["name"], f"**{bar['text']}**" if a["limit"] and bar["value"] > a["limit"] else bar["text"]] for bar in a["bars"]])
    out += ["## By hand and by finite elements", "", "Every kind of part of the line kit, at its worst place and under its worst load. More than 1 is too much.", "", *both_ways(store),
            "The other kits. Wherever a formula is clearly lower than the finite elements, the kit fails at that site by hand as well:", "", *other_kits(store, [n for n in store if n != MAIN])]
    out += ["## What could go, and what could not", ""]
    if study:
        rows = [[f"{line['what']}", line["site"], "**nothing holds it**" if line["storm"] > 50 else f"{two(line['storm'])}, {line['where'].lower()}", "" if line["storm"] > 50 else f"{line['lean']} mm", line["so"]] for line in study]
        out += ["A part that carries nothing should not be carried. So each kind of part was taken out of the finite-element house, one at a time, and the storms came again (`python3 prove.py --leave-out`):", "",
                *table(["What is different", "Site", "Most used part in the storm", "Leans", "So"], rows)]
    else:
        out += ["Not worked out for the present design: run `python3 prove.py --leave-out`.", ""]
    out += gone(world) + ["## What this does not show", "", LIMITS.format(clay=readings["soft_ground"].value), ""]
    (DOCS / "proof.md").write_text("\n".join(out), encoding="utf-8")


def anchor(title):
    """How GitHub names a heading in a link."""
    return "".join(c for c in title.lower().replace(" ", "-") if c.isalnum() or c == "-")
