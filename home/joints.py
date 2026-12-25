"""Cold bridges: what a joint loses beyond the plain panels on both sides of it, looked up in home/joints.json.

The table is worked out by home/heatflow.py from the joints' cross-sections (python3 prove.py --joints writes it again).
Between its thicknesses and conductivities the values are drawn straight.
"""
from .joint_table import JOINTS, solved

# Conductivity, W/mK
STEEL, STAINLESS, GLASS_FIBRE, PLYWOOD, VINYL, SPONGE, PLASTIC = 50, 17, 0.30, 0.13, 0.17, 0.05, 0.20
BOARD = 0.022                   # foam board under the roof cover
AIR = 0.335                     # Wh to warm a m3 of air by one degree


def between(axis, value):
    """The place of a value on an axis: the step below it and how far it is to the next. Outside the table the last step goes on."""
    at = 0
    while at < len(axis) - 2 and value > axis[at + 1]:
        at += 1
    return at, (value - axis[at]) / (axis[at + 1] - axis[at])


def look(rows, i, a, j, b):
    return (rows[i][j] * (1 - a) + rows[i + 1][j] * a) * (1 - b) + (rows[i][j + 1] * (1 - a) + rows[i + 1][j + 1] * a) * b


def joint(panel, name, thickness, foam):
    """{loss: W/mK, coldest: 0 outside to 1 inside} of one kind of joint between panels of this thickness and conductivity."""
    family = "line"
    if panel["made"] == "press":
        family = "press"
        if [panel["rail_width"], panel["rail_conductivity"], panel["skin_stop"]] != JOINTS["press"]["for"]:
            return solved(panel, name, thickness, foam)               # an edge that is not in the table
    t = JOINTS[family]
    i, a = between(t["thickness"], thickness)
    j, b = between(t["foam"], foam)
    return {"loss": look(t[name]["loss"], i, a, j, b), "coldest": look(t[name]["coldest"], i, a, j, b)}
