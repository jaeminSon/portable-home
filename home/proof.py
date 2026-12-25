"""Both calculations side by side: the hand formulas of stays_put.py and the finite elements of whole.py, for every load and every kind of part.

The page runs a translation of this file (home/translate.py).
"""
from .stays_put import Strength

# What to compare: a name, the checks by hand, and the parts in finite elements. The last ones have no formula: finite elements find them little used.
PAIRS = [
    ["Wall panels: skin", ["Wall panel at a corner: skin", "End wall panel's foot, pressed at a corner", "Wall panel, pressed by the roof", "End wall under the middle beam's end", "Long wall over the last ground screw"], ["Wall panels: skin"]],
    ["Wall panels: foam", ["Wall panel at a corner: foam"], ["Wall panels: foam"]],
    ["Panels round the openings", ["Panel strips beside a window: skin", "Panel strips beside the door: skin", "Strip beside the door, under the middle beam's end"],
     ["Panels round the openings: skin", "Panels round the openings: foam"]],
    ["Rivets at the walls' heads and feet", ["Rivets at the walls' heads and feet"], ["Wall panels' heads, riveted", "Wall panels' feet, riveted"]],
    ["Pins between the end walls' panels", ["Pins between the end walls' panels"], ["Pins between the end walls' panels"]],
    ["Pins at the roof panels' corners", ["Pins at the roof panels' corners", "Pins that hand the thrust to the ties"], ["Pins at the roof panels' corners"]],
    ["Cam locks", ["Cam locks along the roof's seams"], ["Cam locks between the panels"]],
    ["Roof bolts", ["Roof bolts M10, sideways"], ["Roof bolts M10, sideways"]],
    ["Roof panels: skin", ["Roof panel: skin", "Roof panel in a storm: skin"], ["Roof panels: skin"]],
    ["Roof panels: foam", ["Roof panel: foam, for weeks"], ["Roof panels: foam"]],
    ["Floor panels: skin", ["Floor panel: skin"], ["Floor panels: skin"]],
    ["Floor panels: foam", ["Floor panel: foam"], ["Floor panels: foam"]],
    ["Middle beam", ["Middle beam"], ["Middle beam"]],
    ["Posts", ["Middle post"], ["Posts"]],
    ["Ties across the eaves", ["Ties across the eaves, pulled", "Ties across the eaves, pressed"], ["Ties across the eaves"]],
    ["Base tubes", ["Middle base tube"], ["Base tubes"]],
    ["Tubes under the end walls", ["Tubes under the end walls"], ["Tubes under the end walls"]],
    ["Upright rods", ["End walls, held square by their rods", "Tie rod"], ["Upright rods"]],
    ["Ridge studs", ["Ridge studs"], ["Ridge studs"]],
    ["Steel over the panels' edges", ["Steel edge of the roof, between two rods", "Steel edge of the roof, pulled by its pins", "Rivets of the roof's steel edge", "Rivets that hand the thrust to the ties", "Steel edge of the floor, under a wall", "Steel edge of the roof, on a wall"], ["Steel over the panels' edges"]],
    ["Ground screws, pulled", ["Corner anchors, pulled", "Middle anchors, pulled"], ["Ground screws, pulled"]],
    ["Ground screws, bent", ["Anchors, pushed sideways"], ["Ground screws, bent"]],
    ["Diagonal rods", ["Diagonal rods M10 in the end walls"], ["Diagonal rods"]],
    ["Eaves rail", [], ["Eaves rail"]],
    ["Frames round the openings", [], ["Glass-fibre frames round the openings"]],
    ["Angles at the walls' heads and feet", [], ["Angles at the walls' heads and feet"]]]


def by_hand(kit, world, site):
    """The highest share of strength for every check, over all loads."""
    s, goal, out = Strength(kit, world), world["goal"], {}
    for checks in (s.wind(goal["gust_" + site], site, True), s.wind(goal["gust_" + site], site, False), s.snow(goal["snow"]), s.floor(goal["floor_load"]), s.quake(world["loads"]["quake"])):
        for name, share in checks.items():
            short = "Tie rod" if name.startswith("Tie rod") else name
            out[short] = max(out.get(short, 0.0), share)
    return out


def side_by_side(hand, cases):
    """[{name, hand, finite, case}] for every kind of part that a house has. cases: {load: {part: share}}, from whole.House.solve."""
    out = []
    for name, checks, parts in PAIRS:
        most, at = 0.0, ""
        for case, shares in cases.items():
            for part in parts:
                if shares.get(part, 0.0) > most:
                    most, at = shares[part], case
        mine = [hand[c] for c in checks if c in hand]
        if most > 0.005 or mine:
            out.append({"name": name, "hand": max(mine) if mine else None, "finite": most, "case": at})
    return out
