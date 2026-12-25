"""The drawing: it has the parts that the kit counts, where the kit puts them, and other programs can open it."""
import json
import struct
import unittest
from collections import Counter

from home import api, glb, proof, score as S, shape, spec
from home.kit import Kit
from home.moves import hours
from tests import GOAL, Case, line, study

WORLD = GOAL.world()
KITS = ("line-kit", "open-kit", "wool-floor-kit", "warm-kit", "brick-kit")
EVERYTHING = ("windows.shade=0.65", "services.riser_drains_itself=true", "fire.alarms=1", "fire.extinguishers=1", "end_walls.rods_inland=true")


def count(design, site="inland"):
    """How many of each part stand there."""
    n = Counter()
    for p in shape.parts(design, WORLD):
        if p["only"] in ("", site) and not p["view"]:
            n[p["name"]] += len(p["at"]) * (len(p["pieces"]) if p["name"] == "Tie across" else 1)
    return n


class Parts(Case):
    def test_as_many_as_the_kit_counts(self):
        designs = [line(design=name) for name in KITS] + [line("house.length=7.4", "house.width=4.5"), line("roof.rod_every_inland=1", "end_walls.plates_inland=1"), *(study(steps=n) for n in range(3, 11))]
        for design in designs:
            k = Kit(design)
            for site in ("inland", "coast"):
                n = count(design, site)
                rods = 2 * len(k.rod_joints(site)) + 2 * (k.end - 1)
                with self.subTest(design=design["name"], length=k.L, site=site):
                    self.assertEqual(sum(v for name, v in n.items() if name.endswith((" panel", "panel at a corner"))), k.panels)
                    self.assertEqual(n["Upright rod"], rods)
                    self.assertEqual(n["Plate over a rod"], rods if k.pinned else 0)
                    self.assertEqual(n["Ridge stud"], len(k.stud_joints(site)) if k.studs else 0)
                    self.assertEqual(sum(n[name] for name in shape.SCREWS), k.anchor_count(site))
                    self.assertEqual((n["Middle post"], n["Door"] // 2, n["Window"] // 2, n["Tie across"]), (k.posts, 1, k.windows, k.across))

    def test_nothing_is_forgotten(self):
        for design in (study("roof.extra_board=0.02", *EVERYTHING), *(line(*EVERYTHING, design=name) for name in KITS)):
            drawn = {p["name"] for p in shape.parts(design, WORLD)}
            for part in Kit(design).parts():
                with self.subTest(design=design["name"], part=part.name):
                    self.assertIn(part.name, shape.DRAWN, "draw it in home/shape.py, or say there that it is not drawn")
                    self.assertLessEqual(set(shape.DRAWN[part.name]), drawn)

    def test_everything_stands_where_the_house_is(self):
        for name in KITS:
            design = line(design=name)
            k = Kit(design)
            for p in shape.parts(design, WORLD):
                if p["stage"] and p["name"] not in ("Power cable", "Water pipe", "Drain", "Air conditioner"):
                    for at in p["at"]:
                        for solid in p["pieces"]:
                            for x, y, z in shape.corners(solid, at):
                                self.assertTrue(-.15 < x < k.W + .15 and -3.5 < y < 5 and -.15 < z < k.L + .15, (name, p["name"], x, y, z))

    def test_nothing_drawn_for_a_house_without_a_drawing(self):
        self.assertEqual(shape.parts({"kind": "recorded"}, WORLD), [])
        self.assertGreater(len(shape.parts(line(design="folding-house"), WORLD)), 10)


class Views(Case):
    def test_every_line_has_its_place(self):
        """Whatever check a view lists, the page can point at a part for it that is drawn."""
        every, linked = {p["name"] for p in shape.parts(line("services.wiring=wires in the panels"), WORLD)}, set()
        for name in S.names():
            design = line(*(EVERYTHING if name != "folding-house" else ()), design=name)
            readings, drawn = spec.readings(design, WORLD), {p["name"] for p in shape.parts(design, WORLD)}
            every |= drawn
            for v in shape.views(design, WORLD)[1:]:
                linked |= {n for names in v["links"].values() for n in names}
                for detail in readings[v["id"]].detail.values():
                    for label in detail:
                        if v["scale"] == "share":
                            self.assertTrue(set(shape.drawn_for(v["links"], label)) & drawn, f"{name}, {v['id']}: the page cannot place {label}; add it to home/shape.py")
        self.assertLessEqual(linked, every, "names in home/shape.py that nobody draws")

    def test_every_check_is_compared_with_finite_elements(self):
        """A check by hand that no line of the comparison names would never be put to the test."""
        named = {check for _, checks, _ in proof.PAIRS for check in checks}
        for name in KITS:
            for site in ("inland", "coast"):
                self.assertLessEqual(set(proof.by_hand(Kit(line(design=name)), WORLD, site)) - named, {"End walls, held square by their panels", "Roof panel, against a tested one"}, name)

    def test_the_hours_of_the_stages_are_the_hours_of_the_score(self):
        for name in KITS:
            design = line(design=name)
            h = hours(Kit(design), WORLD)
            self.near(sum(s["hours"] for s in shape.stages(design, WORLD)), h["up"] + h["anchors in"], 1e-9)

    def test_the_coast_view_names_its_rods(self):
        about = lambda design: next(v["about"] for v in shape.views(design, WORLD) if v["id"] == "gust_coast")
        self.assertIn("a rod at every joint", about(line("roof.rod_every_inland=2", "roof.rod_every_coast=1")))
        self.assertNotIn("a rod at every joint", about(line("roof.rod_every_inland=1", "roof.rod_every_coast=1")))


def opened(data):
    """A .glb file taken apart as its standard says: the description and the numbers."""
    magic, version, size = struct.unpack_from("<4sII", data)
    assert (magic, version, size) == (b"glTF", 2, len(data)) and size % 4 == 0
    long, kind = struct.unpack_from("<I4s", data, 12)
    assert kind == b"JSON"
    held, kind = struct.unpack_from("<I4s", data, 20 + long)
    assert kind == b"BIN\0" and 28 + long + held == size
    return json.loads(data[20:20 + long]), data[28 + long:]


class ForOtherPrograms(Case):
    @classmethod
    def setUpClass(cls):
        cls.g, cls.numbers = opened(api.model("line-kit"))

    def read(self, n):
        a = self.g["accessors"][n]
        view, form, wide = self.g["bufferViews"][a["bufferView"]], {5126: "f", 5123: "H", 5125: "I"}[a["componentType"]], {"VEC3": 3, "SCALAR": 1}[a["type"]]
        self.assertEqual(view["byteLength"], a["count"] * wide * struct.calcsize(form))
        flat = struct.unpack_from(f"<{a['count'] * wide}{form}", self.numbers, view["byteOffset"])
        return [flat[i:i + 3] for i in range(0, len(flat), 3)] if wide == 3 else flat

    def test_every_solid_is_closed_and_faces_outwards(self):
        """The volume that a mesh encloses, summed over its triangles, is above zero only if all of them turn the right way."""
        for mesh in self.g["meshes"]:
            shapes = mesh["primitives"][0]
            points, order = self.read(shapes["attributes"]["POSITION"]), self.read(shapes["indices"])
            self.assertLess(max(order), len(points))
            volume = 0.0
            for i in range(0, len(order), 3):
                a, b, c = points[order[i]], points[order[i + 1]], points[order[i + 2]]
                volume += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
            self.assertGreater(volume, 0, mesh["name"])

    def test_as_large_as_the_house(self):
        k, low, high = Kit(line()), [9.0] * 3, [-9.0] * 3
        for node in self.g["nodes"][1:]:
            if "Wall panel" in node["name"]:
                a = self.g["accessors"][self.g["meshes"][node["mesh"]]["primitives"][0]["attributes"]["POSITION"]]
                at = node.get("translation", [0, 0, 0])
                low, high = [min(l, m + t) for l, m, t in zip(low, a["min"], at)], [max(h, m + t) for h, m, t in zip(high, a["max"], at)]
        self.near(high[0] - low[0], k.W, 1e-6)
        self.near(high[2] - low[2], k.L, 1e-6)

    def test_every_part_has_its_name(self):
        names = Counter(node["name"] for node in self.g["nodes"])
        self.assertEqual(names["Upright rod"], Kit(line()).ties)
        self.assertEqual(self.g["asset"]["version"], "2.0")
        self.assertEqual(sorted(self.g["nodes"][0]["children"]), list(range(1, len(self.g["nodes"]))))
        coast, _ = opened(api.model("line-kit", site="coast"))
        self.assertGreater(Counter(node["name"] for node in coast["nodes"])["Upright rod"], names["Upright rod"])

    def test_colours_come_from_the_design(self):
        g, _ = opened(api.model("line-kit", {"look.wall": "#ff0000"}))
        self.assertIn([1.0, 0.0, 0.0, 1], [m["pbrMetallicRoughness"]["baseColorFactor"] for m in g["materials"]])
        self.assertEqual(glb.linear("#808080")[0], .2159)


if __name__ == "__main__":
    unittest.main()
