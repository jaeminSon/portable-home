import json
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from home import score as S
from home.reading import Reading
from tests import GOAL, study


class Judging(unittest.TestCase):
    def test_status(self):
        calculated, tested = GOAL.by_id["cold_night"], GOAL.by_id["airtight"]           # at most 1.5 kW; at most 3.0 in a test
        for target, reading, want in ((calculated, Reading(1.4), S.MET), (calculated, Reading(1.5), S.MET), (calculated, Reading(1.6), S.MISSED),
                                      (calculated, Reading(None), S.UNKNOWN), (calculated, Reading(1.4, "claimed"), S.PAPER), (calculated, Reading(1.4, "tested"), S.MET),
                                      (tested, Reading(2.0), S.PAPER), (tested, Reading(2.0, "tested"), S.MET), (tested, Reading(2.0, "quoted"), S.PAPER),
                                      (tested, Reading(4.0, "tested"), S.MISSED), (GOAL.by_id["core"], Reading(False), S.MISSED)):
            with self.subTest(target=target.id, value=reading.value, proof=reading.proof):
                self.assertEqual(S.judge(target, reading), want)

    def test_numbers_as_written(self):
        self.assertEqual([S.show(v) for v in (None, True, 7.0, 1234.6, 45.23, 1.234, 0.1721)], ["?", "yes", "7", "1,235", "45.2", "1.23", "0.172"])
        self.assertEqual(S.show_reading(GOAL.by_id["u_wall"], Reading(.1702)), "0.1702")          # not "0.170, missed"


class Proof(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.folder / "evidence").mkdir()

    def read(self, **given):
        return S.readings({**study(), "reading": given}, GOAL, self.folder)

    def test_a_test_needs_its_report(self):
        claim = {"value": 2.6, "proof": "tested", "file": "evidence/blower-door.md"}
        with self.assertRaisesRegex(ValueError, "has to be there"):
            self.read(airtight=claim)
        (self.folder / "evidence" / "blower-door.md").write_text("2.6 an hour at 50 Pa")
        self.assertEqual(self.read(airtight=claim)["airtight"].value, 2.6)
        for elsewhere in ("", "blower-door.md", "evidence", "evidence/../evidence", "evidence/README.md"):
            with self.subTest(file=elsewhere), self.assertRaises(ValueError):
                self.read(airtight={**claim, "file": elsewhere})

    def test_a_wish_does_not_replace_a_calculation(self):
        for proof in ("claimed", "estimated", "calculated"):
            with self.subTest(proof=proof), self.assertRaisesRegex(ValueError, "already"):
                self.read(cold_night={"value": 0.5, "proof": proof})
        self.assertEqual(self.read(airtight={"value": 2, "proof": "estimated"})["airtight"].value, 2)          # nobody knew better

    def test_slips(self):
        for given in ({"airtigth": {"value": 1, "proof": "claimed"}}, {"airtight": {"value": 1, "proof": "sure"}}):
            with self.assertRaises(ValueError):
                self.read(**given)


class Designs(unittest.TestCase):
    def test_trying_a_change(self):
        d = study("panel.wall=0.15", "services.riser_drains_itself=true", "services.cooling=one-piece cooler", 'anchors.inland.edge="long"', 'look.roof="#102030"')
        self.assertEqual((d["panel"]["wall"], d["services"]["riser_drains_itself"], d["services"]["cooling"], d["anchors"]["inland"]["edge"], d["look"]["roof"]), (.15, True, "one-piece cooler", "long", "#102030"))
        for wrong in ("panel.wal=0.15", "panels.wall=0.15", "panel.wall", "panel=0.15", "panel.wall=thick", "services.riser_drains_itself=1", "windows.count=many"):
            with self.subTest(change=wrong), self.assertRaises(ValueError):
                study(wrong)
        self.assertEqual(study("windows.count=auto")["windows"]["count"], "auto")

    def test_a_design_that_extends_another(self):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (folder / "designs").mkdir()
        write = lambda name, text: (folder / "designs" / f"{name}.toml").write_text(text)
        write("base", 'name = "Base"\nkind = "kit"\n[house]\nlength = 8\nrooms = 1\n')
        write("small", 'extends = "base"\nname = "Small"\n[house]\nlength = 6\n[reading.airtight]\nvalue = 2\nproof = "claimed"\n')
        self.assertEqual(S.load("small", folder), {"name": "Small", "kind": "kit", "house": {"length": 6, "rooms": 1}, "reading": {"airtight": {"value": 2, "proof": "claimed"}}})
        write("slip", 'extends = "base"\n[house]\nlenght = 6\n')
        write("a", 'extends = "b"\n')
        write("b", 'extends = "a"\n')
        for name, message in (("slip", "house.lenght"), ("a", "circle"), ("nowhere", "no design")):
            with self.subTest(design=name), self.assertRaisesRegex(ValueError, message):
                S.load(name, folder)


class Ratchet(unittest.TestCase):
    def setUp(self):
        self.now = {"kit": S.score(study(), GOAL)}
        self.old = json.loads(S.dumps(S.snapshot(GOAL, self.now)))

    def goal(self, **changes):
        g = S.Goal()
        for name, change in changes.items():
            g.by_id[name] = replace(g.by_id[name], **change)
        return g

    def test_same_again(self):
        self.assertEqual((S.yardstick_changes(self.old, GOAL), S.steps(self.old, self.now)), ([], ([], [])))

    def test_moved_goalposts(self):
        self.assertEqual(S.yardstick_changes(self.old, self.goal(price_m2={"value": 1.2})), ["target price_m2: value 0.8 became 1.2"])
        self.assertEqual(S.yardstick_changes(self.old, self.goal(snow={"level": "aim", "proof": "calculated"})), ["target snow: level must became aim", "target snow: proof tested became calculated"])
        gone, easier = self.goal(), self.goal()
        del gone.by_id["rain"]
        easier.assumptions["winter"]["outside"] = -5
        self.assertEqual(S.yardstick_changes(self.old, gone), ["target rain is gone"])
        self.assertEqual(S.yardstick_changes(self.old, easier), ["assumption winter.outside changed from -15 to -5"])

    def test_better_and_worse(self):
        smaller = {"kit": S.score(study(steps=6), GOAL)}
        losses, gains = S.steps(self.old, smaller)
        self.assertEqual(([], ["area_law"]), (losses, [g["target"] for g in gains]))
        losses, gains = S.steps(json.loads(S.dumps(S.snapshot(GOAL, smaller))), self.now)
        self.assertEqual((["area_law"], []), ([x["target"] for x in losses], gains))
        self.assertEqual([x["now"] for x in S.steps(self.old, {})[0]], ["gone"])

    def test_finding_out_is_no_step_back(self):
        """Unknown, then missed: something was learned."""
        self.assertEqual(self.now["kit"]["airtight"][0], S.UNKNOWN)
        measured = {"kit": S.score({**study(), "reading": {"airtight": {"value": 9, "proof": "estimated"}}}, GOAL)}
        self.assertEqual(measured["kit"]["airtight"][0], S.MISSED)
        self.assertEqual(S.steps(self.old, measured), ([], []))
