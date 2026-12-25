"""Category 4, fire safety: the core's class, alarms, and ways out. Distance to neighbours is a check at the site."""
from .reading import Reading

# The smallest opening a person gets out of (US home code R310), m2 and m
CLEAR, WIDE, HIGH, SILL = 0.53, 0.51, 0.61, 1.12
SASH = 0.05                     # m of frame and sash lost on each side


def opening(windows):
    """Clear width and height of an open window, m. `opens`: the share of its width that opens; a sliding window has half, a side-hung one all."""
    return (windows["width"] - 2 * SASH) * windows["opens"], (windows["height"] - 2 * SASH) if windows["opens"] > 0 else 0.0


def read(design, cores, rooms, windows, doors=1):
    out = {"core": Reading(all(core["core_semi_noncombustible"] for core in cores.values()), "claimed", "asked of the maker")}
    fire = design["fire"]
    missing = max(0, rooms - fire["alarms"]) + max(0, 1 - fire["extinguishers"])
    out["fire_kit"] = Reading(missing, detail={"in the kit": {"smoke alarms": fire["alarms"], "extinguishers": fire["extinguishers"], "rooms": rooms}})
    w, h = opening(design["windows"])
    fits = w * h >= CLEAR and w >= WIDE and h >= HIGH and design["windows"]["sill"] <= SILL
    out["exits"] = Reading(doors + (windows if fits else 0), detail={"an open window, m": {"clear width": w, "clear height": h, "sill": design["windows"]["sill"]}})
    return out
