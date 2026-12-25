"""Category 7, permission: what the law lets two people stay in."""
from .reading import Reading


def read(kit, world):
    signed = kit.design["permission"]["engineer_signed"]
    return {"area_law": Reading(kit.area_law), "room": Reading(kit.inside),
            "headroom": Reading(min(kit.headroom, kit.height_side), detail={"m": {"at the long walls": kit.height_side, "in the middle": kit.height_middle, "under the ties or the middle beam": kit.headroom}}),
            "daylight": Reading(kit.windows * kit.window_area / kit.inside),
            "engineer": Reading(signed, "claimed" if signed else "calculated", "" if signed else "nobody has been asked yet")}
