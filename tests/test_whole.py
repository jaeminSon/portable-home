"""The whole house in finite elements: it is in balance, it agrees with the hand formulas, and what docs/proof.md says still holds for the files as they are."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from home import leave_out, proof, report
from home.kit import Kit
from home.whole import LOADS, House
from prove import STORE, kept
from tests import GOAL, Case, line

WORLD = GOAL.world()


def allowed(hand):
    """The most that finite elements may find where a formula says this: a hair more, or a tenth more where the part uses little of its strength and decides nothing."""
    return hand + .02 if hand > .6 else 1.1 * hand + .02


class Balance(Case):
    @classmethod
    def setUpClass(cls):
        """A house of 4 m, so that it takes a moment only."""
        cls.house = House(Kit(line("house.length=4", "windows.count=2")), WORLD, "inland")
        cls.cases = {c["name"]: c for c in cls.house.cases()}
        cls.got = {name: cls.house.solve(cls.cases[name]) for name in ("storm", "snow")}

    def test_the_ground_holds_what_the_loads_bring(self):
        """Everything that wind, snow and weight push on the house comes out of the ground screws again, to a thousandth."""
        for name, got in self.got.items():
            loads = [force for _, force in self.cases[name]["loads"].values()]
            size = sum(abs(f[k]) for f in loads for k in range(3))
            pull = lambda *springs: sum(got["pulls"][a["springs"][n]] for a in self.house.anchors for n in springs)
            for way, held in ((0, -pull(0, 3)), (1, pull(1)), (2, -pull(2, 4, 5))):
                with self.subTest(load=name, way="xyz"[way]):
                    self.assertAlmostEqual(sum(f[way] for f in loads), held, delta=.001 * size)

    def test_the_loads_are_the_right_size(self):
        """Snow: 1.2 times the weight and what stands on the floor, 1.6 times 3 kPa on the roof as seen from above."""
        k = self.house.k
        down = -sum(force[1] for _, force in self.cases["snow"]["loads"].values())
        roof = 1.6 * 3.0 * k.L * k.W
        rest = 1.2 * (k.kg() * 9.81 / 1e3 + WORLD["loads"]["fittings"] * k.inside)
        self.near(down, roof + rest, .05)                       # loose parts such as rods and plates are lumped or left out
        push = sum(force[0] for _, force in self.cases["storm"]["loads"].values())
        self.assertGreater(push, 0)

    def test_the_loads_have_their_names(self):
        self.assertEqual(list(self.cases), list(LOADS))

    def test_it_stands(self):
        for name, got in self.got.items():
            self.assertLess(max(got["shares"].values()), 1.0, name)
            self.assertLess(got["sideways"], 40, name)
        self.assertGreater(self.got["snow"]["roof"], 2)         # mm: it does bend

    def test_without_its_rods_it_does_not(self):
        bare = House(self.house.k, WORLD, "inland", lambda h: h.without(leave_out.rods(h, "left", "right", "near", "far")))
        try:
            got = bare.solve(self.cases["storm"])
            self.assertGreater(max(got["shares"].values()), 1.0)
        except ValueError:
            pass                                                # it does not come to rest at all


class OtherSizes(Case):
    def test_the_formulas_are_on_the_safe_side(self):
        """Sizes nobody tuned the formulas on, in the storm and under snow. In the page's engine, which is quicker."""
        theirs = self.in_javascript("""return given.houses.map(([design, site]) => {
                const kit = new E.kit.Kit(design), house = new E.whole.House(kit, given.world, site), cases = {};
                for (const c of house.cases()) if (['storm', 'snow'].includes(c.name)) cases[c.name] = house.solve(c).shares;
                return E.proof.side_by_side(E.proof.by_hand(kit, given.world, site), cases);
            });""", world=WORLD, houses=[[line("house.length=7.6", "house.width=4.4", "panel.wall=0.14"), "inland"], [line("house.length=6", "windows.count=3", "house.wall=2.4"), "coast"]])
        for table in theirs:
            self.assertGreater(len(table), 14)
            for row in table:
                with self.subTest(part=row["name"]):
                    self.assertLessEqual(row["finite"], .5 if row["hand"] is None else allowed(row["hand"]))


class Kept(Case):
    """docs/proof.json holds the last run of prove.py for every kit. These tests read it, so they cost nothing."""

    def test_it_fits_the_files(self):
        for name in json.loads(STORE.read_text()):
            self.assertIsNotNone(kept(name), f"docs/proof.json was worked out before the last change to {name}, its loads or its formulas: python3 prove.py, then python3 prove.py --leave-out")

    def test_the_table_and_the_document_are_fresh(self):
        """What prove.py would write now, from the same results."""
        store = json.loads(STORE.read_text(encoding="utf-8"))
        for name, sites in store.items():
            for site in ("inland", "coast"):
                got = sites[site]
                self.alike(got["table"], proof.side_by_side(got["hand"], {load: c["shares"] for load, c in got["cases"].items()}), where=f"{name}, {site}")
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(report, "DOCS", Path(folder)):
            report.write(GOAL, store, None, store[report.MAIN]["left_out"])
            for file in Path(folder).iterdir():
                with self.subTest(file=file.name):
                    self.assertTrue(file.read_text(encoding="utf-8") == (STORE.parent / file.name).read_text(encoding="utf-8"), "out of date: python3 prove.py --write")

    def test_no_formula_is_kinder_than_the_finite_elements(self):
        """Except where the kit is too weak at that site by hand as well: then the formulas have done their work."""
        for name, sites in json.loads(STORE.read_text()).items():
            for site in ("inland", "coast"):
                table = sites[site]["table"]
                if all((row["hand"] or 0) <= 1 for row in table):
                    for row in table:                           # a part without a formula has to use less than half of its strength
                        with self.subTest(kit=name, site=site, part=row["name"]):
                            self.assertLessEqual(row["finite"], .5 if row["hand"] is None else allowed(row["hand"]))

    def test_the_main_kit_stands(self):
        for site in ("inland", "coast"):
            for row in json.loads(STORE.read_text())["line-kit"][site]["table"]:
                self.assertLessEqual(max(row["finite"], row["hand"] or 0), 1.0, f"{site}, {row['name']}")

    def test_what_is_left_out_and_what_is_needed(self):
        """Each line of the study says what its numbers say."""
        lines = json.loads(STORE.read_text())["line-kit"]["left_out"]
        self.assertEqual([(row["site"], row["what"]) for row in lines], [(s[0], s[1]) for s in leave_out.STUDY])
        for row in lines:
            with self.subTest(what=row["what"], site=row["site"]):
                self.assertEqual(row["storm"] > 1, row["so"].startswith("Needed") or "Never" in row["so"])

    def test_no_part_is_passed_over(self):
        """Whatever the finite elements judge has its line in the comparison."""
        known = {part for _, _, parts in proof.PAIRS for part in parts}
        for name, sites in json.loads(STORE.read_text()).items():
            for site in ("inland", "coast"):
                for case in sites[site]["cases"].values():
                    self.assertLessEqual(set(case["shares"]), known, name)


if __name__ == "__main__":
    unittest.main()
