"""The calculator for other programs. Choices go in; the total price, the specification, the parts, the strength come out.

Everything is plain data (dictionaries, lists, numbers, text) that fits in JSON. The same through other doors: ask.py on a command line,
mcp_server.py for AI agents, page/engine.js in a browser.

    from home import api
    api.calculate("line-kit", {"panel.wall": 0.15})["price"]["won"]

design: the name of a file in designs/. choices: settings to change, {"panel.wall": 0.15}; settings() lists them with their ranges.
A wrong name or a house that cannot be built raises ValueError with a sentence that says why.
"""
from . import answers as talk, best as looking, cost, glb, proof, score, settings as own, shape, spec, whole
from .kit import Kit

WORDS = {score.MET: "met", score.PAPER: "on_paper", score.MISSED: "missed", score.UNKNOWN: "unknown"}


def tidy(value):
    """Numbers as short as they are true: six digits."""
    if isinstance(value, float):
        return round(value) if abs(value) >= 1e6 else float(f"{value:.6g}")
    if isinstance(value, dict):
        return {str(k): tidy(v) for k, v in value.items()}
    return [tidy(v) for v in value] if isinstance(value, (list, tuple)) else value


def chosen(name, choices=None):
    """A design with some settings changed."""
    if choices is not None and not isinstance(choices, dict):
        raise ValueError('choices must be settings with their values, such as {"panel.wall": 0.15}')
    design = score.load(name)
    try:
        score.change(design, choices or {})
        if design["kind"] == "kit":
            Kit(design)
    except KeyError as e:
        raise ValueError(f"missing setting {e}") from None
    return design


def a_kit(name, choices=None):
    design = chosen(name, choices)
    if design["kind"] != "kit":
        raise ValueError(f"{name} is a record of a house that was calculated elsewhere; only kits can be calculated: {', '.join(n for n in score.names() if score.load(n)['kind'] == 'kit')}")
    return Kit(design)


# ---- what there is

def designs():
    """The houses to start from: what they are, cost and weigh."""
    out = []
    for name in score.names():
        design, got = score.load(name), calculate(name)
        line = {"design": name, "name": design["name"], "about": design["about"], "can_be_changed": design["kind"] == "kit"}
        if design["kind"] == "kit":
            line |= {"price_won": got["price"]["won"], "room_m2": tidy(Kit(design).inside)}
        out.append({**line, "targets_met": got["targets"]["met"], "missed": got["targets"]["missed_ones"]})
    return out


def settings(design="line-kit"):
    """What can be chosen: every setting with its range or options, its unit and its value in this design. In the settings' own units: metres, shares."""
    now, out = a_kit(design).design, []
    for s in own.SETTINGS:
        line = {"path": s["path"], "group": s["group"], "name": s["name"], "value": own.value_of(now, s["path"]), "about": s["about"]}
        if s["kind"] == "range":
            line |= {"low": s["low"], "high": s["high"], "shown_as": f"value x {s['factor']} {s['unit']}".strip() if s["factor"] != 1 else s["unit"]}
        elif s["kind"] == "options":
            line["options"] = [value for value, _ in s["options"]]
        else:
            line["form"] = "#rrggbb"
        out.append(line)
    return out


def schema(design="line-kit"):
    """The same as a JSON Schema, for programs that make their own forms."""
    out = {}
    for s in settings(design):
        about = f"{s['name']}{' (' + s['shown_as'] + ')' if s.get('shown_as') else ''}. {s['about']}".strip()
        if "low" in s:
            out[s["path"]] = {"type": "number", "minimum": s["low"], "maximum": s["high"], "default": s["value"], "description": about}
        elif "options" in s:
            out[s["path"]] = {"enum": s["options"], "default": s["value"], "description": about}
        else:
            out[s["path"]] = {"type": "string", "pattern": "^#[0-9a-fA-F]{6}$", "default": s["value"], "description": about}
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", "title": f"Choices for {design}", "type": "object", "properties": out}


# ---- choices in, a house out

def priced(kit, world):
    won = cost.standing(kit, world)
    total = sum(won.values())
    return {"won": round(total), "won_m2": round(total / kit.inside), "of_which": {name: round(v) for name, v in cost.heaps(kit, world).items()}}


def calculate(design="line-kit", choices=None):
    """The total price, the specification and every target of one house."""
    goal, made = score.Goal(), chosen(design, choices)
    world, results = goal.world(), score.score(made, goal)
    count = {word: sum(status == s for s, _ in results.values()) for status, word in WORDS.items()}
    out = {"design": design, "name": made["name"], "choices": choices or {}}
    if made["kind"] == "kit":
        kit = Kit(made)
        out |= {"price": priced(kit, world), "specification": tidy(spec.specification(kit, world, {name: r for name, (_, r) in results.items()}))}
    out["targets"] = {**count, "of": len(results), "missed_ones": [t.id for t in goal.targets if results[t.id][0] == score.MISSED],
                      "each": [{"id": t.id, "category": t.category, "name": t.name, "value": tidy(results[t.id][1].value), "unit": t.unit, "must_be": f"{t.rule} {score.show(t.value)}", "must_have": t.level == "must",
                                "status": results[t.id][0], "proof": results[t.id][1].proof} for t in goal.targets]}
    return out


def compare(design="line-kit", choices=None, other=None, other_choices=None):
    """What a change does: a house with choices against the same house as its file has it, or against any other."""
    after, before = calculate(design, choices), calculate(other or design, other_choices)
    a_kit(design), a_kit(other or design)
    rows = [{"id": b["id"], "name": b["name"], "unit": b["unit"], "before": b["value"], "after": a["value"]} for b, a in zip(before["specification"], after["specification"]) if a["value"] != b["value"]]
    was = {t["id"]: t for t in before["targets"]["each"]}
    moved = [{"id": t["id"], "name": t["name"], "must_be": t["must_be"], "before": was[t["id"]]["value"], "after": t["value"], "status_before": was[t["id"]]["status"], "status_after": t["status"]}
             for t in after["targets"]["each"] if t["status"] != was[t["id"]]["status"]]
    more = after["price"]["won"] - before["price"]["won"]
    return {"before": {"design": before["design"], "choices": before["choices"], "won": before["price"]["won"]}, "after": {"design": design, "choices": after["choices"], "won": after["price"]["won"]},
            "won_more": more, "of_which": {name: diff for name in {**before["price"]["of_which"], **after["price"]["of_which"]} if (diff := after["price"]["of_which"].get(name, 0) - before["price"]["of_which"].get(name, 0))},
            "specification": rows, "targets_that_changed": moved}


def best(design="line-kit", aim="price", choices=None, sites=("inland", "coast"), cores=()):
    """The best house in one respect within every limit on strength, warmth, weight and size: what you chose stays, the search turns the rest.

    aim: price, loss (heat), hours or kg. sites: where it must stand storms. cores: other panel cores it may use. Takes some seconds.
    """
    if aim not in looking.AIMS:
        raise ValueError(f"aim must be one of {', '.join(looking.AIMS)}, not {aim}")
    if not sites or any(site not in ("inland", "coast") for site in sites):
        raise ValueError("sites must be inland, coast or both")
    world, start = score.Goal().world(), a_kit(design, choices).design
    found = looking.search(start, aim, world, cores=tuple(cores), sites=tuple(sites), keep=tuple(choices or {}))
    changed, kit = looking.found_choices(score.load(design), found["design"], list(choices or {})), Kit(found["design"])
    return {"design": design, "aim": f"{looking.AIMS[aim]}, for {' and '.join(sites)}", "choices": changed, "price": priced(kit, world), "figures": tidy(found["figures"]), "figures_before": tidy(looking.figures(Kit(start), world)),
            "still_misses": {looking.MISSES[name]: tidy(by) for name, by in found["misses"].items()}, "houses_tried": found["tries"]}


# ---- a closer look

def questions(design="line-kit", choices=None):
    """Seven questions with their answers in words and numbers: walls, floor, roof, warmth, power, water, sewage."""
    kit, world = a_kit(design, choices), score.Goal().world()
    return [{"id": a["id"], "question": a["question"], "answer": a["short"], "more": a["say"], a["heading"]: {b["name"]: b["text"] for b in a["bars"]}} for a in talk.answers(kit, world, spec.calculate(kit, world))]


def prove(design="line-kit", choices=None, site="inland", loads=None):
    """The whole house in finite elements: the share of its strength that each kind of part uses, beside the hand formula's. 1.0 is the limit.

    loads: some of the names in whole.LOADS, or all of them. All take about 15 seconds.
    """
    if site not in ("inland", "coast"):
        raise ValueError(f"site must be inland or coast, not {site}")
    unknown = [name for name in loads or () if name not in whole.LOADS]
    if unknown:
        raise ValueError(f"no load is called {', '.join(unknown)}; there are {', '.join(whole.LOADS)}")
    kit, world = a_kit(design, choices), score.Goal().world()
    house, cases = whole.House(kit, world, site), {}
    for case in house.cases():
        if not loads or case["name"] in loads:
            got = house.solve(case)
            cases[case["name"]] = {"shares": {k: round(v, 3) for k, v in got["shares"].items()}, "moved": {k: round(got[k], 1) for k in ("sideways", "roof", "floor", "pulled", "pressed", "aside")}}
    hand = {k: round(v, 3) for k, v in proof.by_hand(kit, world, site).items()}
    table = proof.side_by_side(hand, {name: c["shares"] for name, c in cases.items()})
    worst = max(table, key=lambda row: row["finite"])
    return {"design": design, "choices": choices or {}, "site": site, "stands": worst["finite"] <= 1, "most_used": worst, "nodes": len(house.f.nodes), "springs": len(house.f.springs), "table": table, "cases": cases, "hand": hand}


def parts(design="line-kit", choices=None):
    """What to order: panels by size, everything else by name, and the ground screws of both sites."""
    k = a_kit(design, choices)
    panels = [{"for": p["role"], "count": p["count"], "width_m": p["width"], "length_m": p["long"], "thick_mm": p["thick"] * 1e3, "core": k.panel[p["role"] + "_core"],
               "kg_each": sum(k.panel_materials(p["role"], p["long"], p["thick"], p["width"]).values())} for p in k.kinds]
    screws = [{"site": site, "under": line, "count": k.stands if line == "middle" else k.anchor_count(site) - k.stands, "tube_mm": a["shaft"] * 1e3, "length_m": a["length"], "helix_mm": a["helix"] * 1e3, "pull_test_kn": a["pull_test"]}
              for site in ("inland", "coast") for line in ("edge", "middle") for a in (k.anchor(site, line),)]
    return tidy({"design": design, "choices": choices or {}, "panels": panels, "of_the_wall_panels": {"with a window": k.windows, "with the door": 1},
                 "other_parts": [{"name": p.name, "count": p.count, "kg": p.kg, "fitted_in_the_factory": p.fitted} for p in k.parts() if p.count and p.name not in ("Panels", "less the openings in door and window panels")], "ground_screws": screws,
                 "more_for_the_coast": cost.coast_set(k, score.Goal().world()), "kg": k.kg(), "kg_with_screws": k.kg() + k.anchor_kg()})


def model(design="line-kit", choices=None, site="inland"):
    """The house as the bytes of a .glb file, which Pascal, Blender and browsers open."""
    return glb.write(chosen(design, choices), score.Goal().world(), site)


def drawing(design="line-kit", choices=None):
    """The same as solids: [{name, stage, look, pieces, at, about}], as home/shape.py explains them."""
    return tidy(shape.parts(chosen(design, choices), score.Goal().world()))
