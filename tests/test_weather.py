import unittest
from math import cos, radians, sin

from home import weather
from home.catalog import CATALOG
from home.kit import Kit
from tests import GOAL, Case, as_written, line_kit, study_kit

WORLD = GOAL.world()


class Insulation(Case):
    def test_by_hand(self):
        foam = 0.124 / 0.022
        got = weather.u_values(study_kit("roof.extra_board=0.03"))
        self.assertAlmostEqual(got["wall"], 1 / (0.13 + 0.04 + foam))
        self.assertAlmostEqual(got["roof"], 1 / (0.10 + 0.04 + foam + 0.03 / 0.022))
        self.assertAlmostEqual(got["floor"], 1 / (0.17 + 0.04 + foam + 0.012 / 0.13 + 0.002 / 0.17))

    def test_joints_against_the_study(self):
        """Loss (W/mK) and coldest surface (°C at 20 inside, -15 outside), from another solver."""
        for stop, want in ((.060, {"wall": (.011, 17.4), "roof": (.012, 17.4), "floor": (.011, 17.7), "foot": (.052, 14.9), "head or corner": (.053, 14.0)}),
                           (0, {"wall": (.011, 18.0), "roof": (.012, 18.0), "floor": (.011, 18.2), "foot": (.106, 13.6), "head or corner": (.112, 10.0)})):
            got = weather.joints(study_kit(f"panel.skin_stop={stop}"))
            for name, (loss, coldest) in want.items():
                with self.subTest(skin_stop=stop, joint=name):
                    self.assertAlmostEqual(got[name]["loss"], loss, delta=.0021)
                    self.assertAlmostEqual(-15 + 35 * got[name]["coldest"], coldest, delta=.11)

    def test_whole_house_against_the_study(self):
        for steps, want in ((7, (19.9, 9.7, 6.0)), (6, (17.5, 8.4, 5.3))):
            got = weather.heat_loss(study_kit(steps=steps))
            for value, share in ((got["walls"] + got["roof"] + got["floor"], want[0]), (got["windows and door"], want[1]), (got["joints"], want[2])):
                self.assertAlmostEqual(value, share, delta=.11)

    def test_hard_foam_in_the_panels_ends(self):
        """40 mm of 0.045 foam instead of 0.022 along both sides of the middle line, over 8 m, in the roof and in the floor."""
        kit = Kit(as_written())
        foam = kit.cores["roof"]["core_conductivity"]
        roof = 1 / (.14 + .189 / .045) - 1 / (.14 + .189 / foam)
        floor = 1 / (.21 + .119 / .045 + .012 / .13 + .002 / .17) - 1 / (.21 + .119 / foam + .012 / .13 + .002 / .17)
        self.near(weather.blocks(kit, weather.u_values(kit)), 2 * .04 * 8 * (roof + floor), 1e-6)
        self.assertEqual(weather.blocks(study_kit(), {}), 0)                                # the first kit has none

    def test_thicker_is_warmer_everywhere(self):
        kit = lambda *c: sum(weather.heat_loss(Kit(as_written(*c))).values())
        for change in ("panel.wall=0.15", "panel.roof=0.21", "panel.floor=0.14", "windows.u=0.9"):
            self.assertLess(kit(change), kit(), change)


class Night(Case):
    def test_by_hand(self):
        """40 W/K of walls, a fan of 30 m3/h that wins back three quarters, 0.1 of 80 m3 leaking; 35 degrees."""
        got = weather.night({"walls": 40}, 80, 30, .75, WORLD)
        self.assertAlmostEqual(sum(got.values()), (40 + 30 * .335 * .25 + 8 * .335) * 35 / 1e3)

    def test_a_winter(self):
        """Every degree-day costs 24 hours of the loss; a heat pump gives back its season's factor."""
        kit, e = line_kit(), CATALOG["energy"]
        got = weather.year(kit, WORLD)
        night = sum(weather.night(weather.heat_loss(kit), kit.volume, kit.design["services"]["fan"], kit.design["services"]["heat_recovery"], WORLD).values())
        self.near(got["loss"], night * 1e3 / 35, 1e-9)                                      # the same W a degree as on the design night
        self.near(got["heat"], got["loss"] * 24 * e["degree_days"] / 1e3, 1e-9)
        self.near(got["won_heater"] / got["won"], e["season"], 1e-9)


class Paint(Case):
    def test_colours(self):
        self.near(weather.sun_taken_in("#ffffff"), .25, 1e-9)
        self.near(weather.sun_taken_in("#000000"), .95, 1e-9)
        self.near(weather.sun_taken_in("#808080"), .95 - .7 * .2159, .001)                  # a grey of half the code throws back a fifth of the light
        self.assertLess(weather.sun_taken_in("#00ff00"), weather.sun_taken_in("#0000ff"))   # the eye's weights: green is light, blue is dark
        for wrong in ("white", "#fff", "ffffff0"):
            with self.assertRaises(ValueError):
                weather.sun_taken_in(wrong)

    def test_a_dark_roof_is_hotter(self):
        hot = lambda *c: sum(weather.hot_day(weather.kit_shell(line_kit(*c)), WORLD).values())
        self.assertGreater(hot('look.roof="#202020"'), hot('look.roof="#ffffff"'))


class Summer(Case):
    def shell(self, **changes):
        return {"walls": [10] * 4, "glass": [0] * 4, "roof": 30, "floor": 30, "volume": 0, "fan": 0, "recovery": 0,
                "u": {"wall": .2, "roof": .2, "floor": .2, "window": 1.0}, "sun": {"wall": 0, "roof": 0, "glass": .5}, **changes}

    def test_no_sun_by_hand(self):
        """At three o'clock it is 35 outside and 26 inside; the roof also loses 4 degrees to the sky. Two people at 130 W and 300 W of appliances."""
        got = weather.hot_day(self.shell(), WORLD)
        self.assertEqual(sum(weather.hot_day(self.shell(roof=0, floor=0, walls=[0] * 4), WORLD).values()), 560)
        self.assertAlmostEqual(got["walls"], 40 * .2 * 9)
        self.assertAlmostEqual(got["roof"], 30 * .2 * 5)
        self.assertAlmostEqual(got["floor"], 30 * .2 * 9)
        self.assertAlmostEqual(got["people and appliances"], 560)

    def test_sun_at_noon(self):
        """21 July at 37 degrees north: the sun stands 90 - 37 + 20.4 degrees high, in the south."""
        height, (south, west), beam = weather.sun_on(12, WORLD["summer"])
        self.assertAlmostEqual(height, radians(73.4), delta=radians(.3))
        self.assertAlmostEqual(west, 0)
        self.assertAlmostEqual(south, cos(height))
        self.assertAlmostEqual(weather.on_wall(12, 0, WORLD["summer"]), beam * (cos(height) + .068 + .1 * (.136 + sin(height))))

    def test_morning_mirrors_afternoon(self):
        for facing in (0, 90, 180):
            self.assertAlmostEqual(weather.on_wall(9, -facing, WORLD["summer"]), weather.on_wall(15, facing, WORLD["summer"]))

    def test_glass_counts(self):
        """The house is turned until the glass gets the most sun; ten square metres that let half through."""
        got = weather.hot_day(self.shell(glass=[10, 0, 0, 0]), WORLD)
        self.assertGreater(got["sun through glass"], 10 * .5 * 500)
        self.assertLess(got["sun through glass"], 10 * .5 * 900)

    def test_the_sky_is_worked_out_once(self):
        """The same hours for every house, and other hours for another summer."""
        self.assertIs(weather.july(WORLD["summer"]), weather.july(dict(WORLD["summer"])))
        self.assertNotEqual(weather.july(WORLD["summer"]), weather.july({**WORLD["summer"], "latitude": 33}))
        self.assertEqual(len(weather.july(WORLD["summer"])), 8 * 31)                        # turned eight ways, every half hour from five to eight

    def test_blinds(self):
        bare, shaded = (weather.hot_day(weather.kit_shell(study_kit(f"windows.shade={b}")), WORLD)["sun through glass"] for b in (0, 0.65))
        self.assertAlmostEqual(shaded, .35 * bare, delta=.1 * bare)
