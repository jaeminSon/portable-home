"""The choices, what follows from one, and the search for better houses."""
import unittest

from home import best, cost, score as S, settings, weather
from home.kit import FOAM_ON_SALE, ON_SALE, Kit
from tests import GOAL, Case, line, line_kit, study

WORLD = GOAL.world()
FOUND = {}


def cheapest(*sites):
    """One search for all tests here."""
    if sites not in FOUND:
        FOUND[sites] = best.search(line(), "price", WORLD, sites=sites)
    return FOUND[sites]


class Choices(Case):
    def test_a_thicker_wall_grows_outwards(self):
        """The room and the end walls' whole panels stay; a width of your own wins."""
        d = line()
        T, W = d["panel"]["wall"], d["house"]["width"]
        self.near(settings.changed(d, {"panel.wall": T + .02})["house"]["width"], W + .04, 1e-9)
        for order in ({"panel.wall": T + .02, "house.width": 4.5}, {"house.width": 4.5, "panel.wall": T + .02}):
            self.assertEqual(settings.changed(d, order)["house"]["width"], 4.5)
        self.assertEqual(d["house"]["width"], W, "the first design was changed too")
        pinwheel = study()
        self.assertEqual(settings.changed(pinwheel, {"panel.wall": .15})["house"]["width"], pinwheel["house"]["width"])

    def test_a_longer_house_keeps_its_screws_close(self):
        """8 m in three spans of 2.667; 9 m need four of 2.25; 7 m three of 2.334."""
        d = line("house.length=8", "frame.spacing=2.667")
        for length, spacing in ((9, 2.25), (7, 2.334), (8, 2.667)):
            self.assertEqual(settings.changed(d, {"house.length": length})["frame"]["spacing"], spacing)

    def test_the_same_from_a_command_line_and_from_a_program(self):
        self.assertEqual(line("panel.wall=0.16", "house.length=9"), settings.changed(line(), {"house.length": 9, "panel.wall": .16}))

    def test_every_setting_does_something(self):
        """Each one is in the design, may take the value it has, and changes a number when it is turned. The door and the frames only change their colour."""
        def numbers(d):
            kit = Kit(d)
            return [{id: (r.value, status) for id, (status, r) in S.score(d, GOAL).items()}, cost.standing(kit, WORLD), cost.coast_set(kit, WORLD)]
        base = numbers(line())
        for s in settings.SETTINGS:
            now = settings.value_of(line(), s["path"])
            with self.subTest(setting=s["path"]):
                if s["kind"] == "range":
                    self.assertTrue(s["low"] <= now <= s["high"], now)
                    others = [v for v in (now + s["more"][0], now - s["more"][0], s["low"], s["high"]) if s["low"] - 1e-9 <= v <= s["high"] + 1e-9]
                elif s["kind"] == "options":
                    self.assertIn(now, [v for v, _ in s["options"]])
                    others = [v for v, _ in s["options"] if v != now]
                else:
                    others = ["#777777"]
                kits = [best.tried(line(), [[s["path"], v], *([["roof.fall", .25]] if v == "ties" else [])]) for v in others]
                if s["path"] not in ("look.door", "look.frame"):
                    self.assertTrue(any(numbers(kit.design) != base for kit in kits if kit), others)

    def test_ranges_are_what_is_on_sale(self):
        for s in settings.SETTINGS:
            table, key = s["path"].split(".")
            if s["kind"] == "range" and key in ON_SALE.get(table, {}):
                self.assertEqual([s["low"], s["high"]], [max(s["low"], ON_SALE[table][key][0]), min(s["high"], ON_SALE[table][key][1])])
        for core in line_kit().cores.values():
            for name, (low, high) in FOAM_ON_SALE.items():
                self.assertTrue(name not in core or low <= core[name] <= high)


class Search(Case):
    def test_what_it_finds_does_everything(self):
        found = cheapest("inland", "coast")
        self.assertEqual(found["misses"], {})
        self.assertEqual(best.short_of(Kit(found["design"]), WORLD), {})
        self.assertLessEqual(found["figures"]["price"], best.figures(line_kit(), WORLD)["price"] + 1e-9)

    def test_nothing_near_it_is_better(self):
        found = cheapest("inland", "coast")
        for step in best.neighbours(found["design"], best.TURNS, (), WORLD):
            kit = best.tried(found["design"], step)
            if kit is not None and not best.short_of(kit, WORLD):
                self.assertGreaterEqual(best.figures(kit, WORLD)["price"], found["figures"]["price"] - 1e-6, step)

    def test_the_main_design_is_close_to_the_cheapest(self):
        """designs/line-kit.toml is meant to be the cheapest that does everything, rounded to sizes one likes to order. More than 1 % off means a search has news for it."""
        self.assertLess(best.figures(line_kit(), WORLD)["price"] / cheapest("inland", "coast")["figures"]["price"], 1.01)
        self.assertEqual(best.short_of(line_kit(), WORLD), {})

    def test_inland_alone_is_no_dearer(self):
        self.assertLessEqual(cheapest("inland")["figures"]["price"], cheapest("inland", "coast")["figures"]["price"] + 1e-9)

    def test_what_you_chose_stays(self):
        d = settings.changed(line(), {"panel.wall": .16, "roof.fall": .12})
        found = best.search(d, "price", WORLD, pairs=False, keep=("panel.wall", "roof.fall"))
        self.assertEqual((found["design"]["panel"]["wall"], found["design"]["roof"]["fall"]), (.16, .12))

    def test_it_names_only_what_it_turned(self):
        """A width that follows from the wall is no choice of its own."""
        d = settings.changed(line(), {"panel.wall": .16, "house.length": 9})
        self.assertEqual(best.found_choices(line(), d, ["house.length"]), {"house.length": 9, "panel.wall": .16})
        self.assertEqual(best.found_choices(line(), line()), {})

    def test_every_miss_has_words(self):
        """In "it misses ..." every target that a setting can turn, and everything short_of() looks at."""
        self.assertLessEqual({t.id for t in GOAL.targets} - set(best.MISSES), {"snow", "engineer", "left_behind", "crane", "airtight", "rain", "rebuilds", "core", "fire_kit", "no_glue"})
        weak = line_kit("panel.wall=0.05", "panel.roof=0.05", "panel.floor=0.05", "roof.fall=0.02", "windows.width=0.45", "windows.height=0.5", "windows.count=2", "house.wall=2.0", "services.fan=20")
        out = best.short_of(weak, WORLD)
        self.assertGreater(len(out), 12)
        self.assertLessEqual(set(out), set(best.MISSES))
        self.assertTrue(all(v > 0 for v in out.values()))

    def test_it_judges_as_the_targets_do(self):
        """Where short_of() sees nothing missing, the score misses only what no setting turns or what costs money or work."""
        missed = {id for id, (status, _) in S.score(line(), GOAL).items() if status == S.MISSED}
        self.assertLessEqual(missed, {"soft_ground", "price_m2", "engineer", "up_hours", "down_hours", "move_cost", "month_cost", "hookup_hours"})

    def test_what_a_change_does(self):
        got = best.difference(line(), [["panel.wall", line()["panel"]["wall"] + .02]], WORLD, GOAL.targets)
        self.assertGreater(got["won"], 0)
        self.assertLess(got["loss"], 0)
        self.assertGreater(got["kg"], 0)
        self.assertIsNone(best.difference(line(), [["panel.wall", .9]], WORLD, GOAL.targets))


class Ladder(Case):
    def test_steps_get_dearer(self):
        """Always the cheapest step first, each a little warmer, until a panel is too heavy, the container full or nothing better on sale."""
        steps = best.ladder(line(), WORLD)
        self.assertGreater(len(steps), 5)
        for a, b in zip(steps, steps[1:]):
            self.assertLess(b["loss"], a["loss"])
            self.assertGreater(b["price"], a["price"])
            self.near(b["won_for_each"], (b["price"] - a["price"]) / (a["loss"] - b["loss"]), 1e-9)
        self.assertLessEqual(steps[-1]["kg"], WORLD["goal"]["lift"])
        self.near(steps[0]["loss"], weather.year(line_kit(), WORLD)["loss"], 1e-9)

    def test_what_a_watt_is_worth(self):
        """2,700 degree-days are 64.8 kWh for each W/K; paid back over 20 years at 2 % that is 16.35 times a year's saving."""
        e = weather.CATALOG["energy"]
        self.near(best.worth_it(WORLD, True), 24 * e["degree_days"] / 1e3 * e["price_kwh"] * (1 - 1.02 ** -20) / .02, 1e-9)
        self.near(best.worth_it(WORLD, True) / best.worth_it(WORLD), e["season"], 1e-9)


if __name__ == "__main__":
    unittest.main()
