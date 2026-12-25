import unittest
from math import log, pi

from home import cost, fire, moves, permission, services
from home.catalog import CATALOG
from home.kit import Kit
from tests import GOAL, Case, as_written, line, line_kit, study, study_kit

WORLD = GOAL.world()


def price(kit):
    return sum(cost.standing(kit, WORLD).values())


class PlugsIn(Case):
    def test_current(self):
        got = services.read(study()["services"], 80, 1.9, WORLD)            # 1.9 kW of heat takes 1 kW of power at -15 °C
        self.assertAlmostEqual(got["amps"].value, (1 + 3.2) * 1000 / 220)
        self.assertEqual(got["fresh_air"].value, 30 / 80)
        self.assertEqual((got["trades"].value, round(got["hookup_hours"].value, 1)), (1, 6.3))              # the study's 5.7, and 0.6 for the wiring inside, which it forgot
        self.assertEqual(services.read(line()["services"], 80, 1.9, WORLD)["trades"].value, 0)              # a cooler in one piece needs nobody with a licence

    def test_frost_by_hand(self):
        """A 20 mm pipe with 16 mm of water in 50 mm of foam: cooled by 5 degrees, then a fifth of it frozen."""
        water = pi / 4 * .016 ** 2 * 1000
        resistance = log(120 / 20) / (2 * pi * .035) + 1 / (10 * pi * .120)
        self.assertAlmostEqual(services.frost_hours(.020, .050), water * (4186 * 5 + .2 * 334e3) * resistance / 15 / 3600)
        self.assertAlmostEqual(services.frost_hours(.020, 0), .5, delta=.05)            # the study: half an hour bare, 2.7 in foam
        self.assertAlmostEqual(services.frost_hours(.020, .050), 2.7, delta=.06)

    def test_a_pipe_that_empties_itself(self):
        self.assertGreater(services.read(study("services.riser_drains_itself=true")["services"], 80, 1.4, WORLD)["frost"].value, 100)

    def test_a_long_cable(self):
        """20 A over 40 m of 6 mm2 copper, there and back: 2 x 20 x 40 x 0.0225 / 6 = 6 V of 220."""
        self.near(services.voltage_lost(20, 40, 6), 6 / 220, 1e-9)

    def test_a_long_pipe(self):
        """12 litres a minute in 12 mm: 1.77 m/s, a friction of 0.0268, 3.5 kPa a metre."""
        speed = .0002 / (pi / 4 * .012 ** 2)
        self.near(services.pressure_lost(12, 1, .012), .316 / (speed * .012 / 1.1e-6) ** .25 / .012 * speed ** 2 / 2, 1e-9)
        self.near(services.pressure_lost(12, 1, .012), 3.5, .02)

    def test_how_far_each_way_reaches(self):
        """The drain leaves the floor 0.55 m above the ground, needs 0.15 m for its bend and then falls 1 in 80."""
        r = CATALOG["reach"]
        got = services.reaches(20, .55)
        self.near(got["drain"], .4 / r["drain_fall"], 1e-9)
        self.near(services.reaches(20, .55, 1.0)["drain"], 1.4 / r["drain_fall"], 1e-9)     # a sewer a metre down
        self.near(services.voltage_lost(20, got["plug"], r["cable"]), r["volts_lost"], 1e-9)
        self.near(services.pressure_lost(r["tap"], got["hose"], r["pipe"]), r["bar_lost"], 1e-9)

    def test_distance_takes_work_and_money(self):
        near, far = line(), line("services.reach=20")
        for before, after in zip(services.hookup(near["services"]), services.hookup(far["services"])):
            self.assertGreater(sum(after.values()), sum(before.values()))
        way = CATALOG["connect"]["drain"]
        self.near(services.cost_of(way, 10, near["services"])[0], way["person_hours"] + 10 * way["minutes_m"] * 2 / 60, 1e-9)

    def test_a_better_fan_costs_more(self):
        won = lambda share: sum(services.hookup(line(f"services.heat_recovery={share}")["services"])[1].values())
        self.assertEqual(won(.6), won(.75))
        self.assertGreater(won(.85), won(.75))


class Fire(Case):
    def exits(self, *changes):
        d = study(*changes)
        return fire.read(d, Kit(d).cores, 1, 6)["exits"].value

    def test_ways_out(self):
        """A person needs 0.53 m2, 0.51 m of width and 0.61 of height, and a sill no higher than 1.12."""
        self.assertEqual(self.exits(), 7)
        self.assertEqual(self.exits("windows.opens=0.5"), 1)                            # a sliding window opens 0.375 m wide
        self.assertEqual(self.exits("windows.opens=0.5", "windows.width=1.08"), 1)      # 0.49 m wide: a hair too narrow
        self.assertEqual(self.exits("windows.opens=0.6", "windows.width=1.0"), 7)       # 0.54 m wide and 1.15 high: 0.62 m2
        self.assertEqual(self.exits("windows.sill=1.13", "windows.height=1.0"), 1)
        self.assertEqual(self.exits("windows.opens=0"), 1)

    def test_every_core_counts(self):
        cores = line_kit().cores
        said = lambda **c: fire.read(line(), {**cores, **c}, 1, 5)["core"].value
        self.assertFalse(said(wall={**cores["wall"], "core_semi_noncombustible": False}))
        self.assertTrue(said(**{role: {**core, "core_semi_noncombustible": True} for role, core in cores.items()}))

    def test_alarm_in_every_room(self):
        two_rooms = lambda *c: fire.read(study(*c), study_kit().cores, 2, 6)["fire_kit"].value
        self.assertEqual((two_rooms(), two_rooms("fire.alarms=1", "fire.extinguishers=1"), two_rooms("fire.alarms=3", "fire.extinguishers=1")), (3, 1, 0))


class Moves(Case):
    def test_hours_against_the_study(self):
        for steps, up, anchors, down in ((7, 18.9, 5.0, 11.3), (6, 16.8, 4.0, 10.1)):
            got = moves.hours(study_kit(steps=steps), WORLD)
            for value, want in ((got["up"], up), (got["anchors in"], anchors), (got["down"], down), (got["anchors out"], .4 * anchors)):
                self.assertAlmostEqual(value, want, delta=.06)

    def test_hours_of_the_line_kit(self):
        """8 m: 16 floor, 16 roof and 24 wall panels, 11 tubes on the ground, 16 rods, 6 ridge studs, 5 windows and a door, 12 ground screws."""
        kit, m, own = Kit(as_written()), WORLD["minutes"], CATALOG["minutes"]
        self.assertEqual((kit.floor_panels, kit.roof_panels, kit.wall_panels, kit.ties, kit.studs, kit.openings, kit.anchor_count()), (16, 16, 24, 16, 6, 6, 12))
        minutes = (45 + 45 + 6 * 11 + (5 + own["clip"]) * 16 + 6 * 24 + 8 * (2 + 3) + 10 * 16 + own["ridge_cap"] + 6 * own["stud"] + 16 * own["rod"] + 10 * 6 + 60)
        self.near(moves.hours(kit, WORLD)["up"], minutes / 60, 1e-9)
        self.near(moves.hours(kit, WORLD)["anchors in"], 12 * m["screw"] / 60, 1e-9)

    def test_the_heaviest_piece(self):
        """Not only panels are carried. The line kit's door weighs more than any panel, and a window may be too heavy for two."""
        got = moves.read(line_kit(), WORLD)["lift"]
        self.assertEqual((got.value, max(got.detail["kg"], key=got.detail["kg"].get)), (42, "door"))
        self.near(got.detail["kg"]["window"], .80 * 1.35 * 40 / (.85 * 1.25), 1e-9)                    # 40.7
        self.near(moves.read(line_kit("windows.width=0.95", "windows.height=1.6", "windows.sill=0.5"), WORLD)["lift"].value, 1.52 * 40 / 1.0625, 1e-9)       # 57.2
        self.near(moves.read(study_kit(), WORLD)["lift"].detail["kg"]["roof cover, without its battens"], 5.1 * 8.55 * 1.1, 1e-9)        # 48.0

    def test_container(self):
        """Five stacks across it. 68 panels of 20 cm make them 14 high: 2.97 m, and the door is 2.28."""
        thick = ("panel.wall=0.2", "panel.roof=0.2", "panel.floor=0.2")
        self.assertTrue(moves.read(study_kit(), WORLD)["container"].value)
        self.near(moves.container(study_kit(*thick, steps=10), WORLD)["stack against the door's height"], (14 * .205 + .1) / 2.28, 1e-9)
        self.assertFalse(moves.read(study_kit(*thick, steps=10), WORLD)["container"].value)

    def test_extras_take_time(self):
        plain = moves.hours(study_kit(), WORLD)["up"]
        for extra in ("roof.extra_board=0.03", "end_walls.rods_inland=true"):
            self.assertGreater(moves.hours(study_kit(extra), WORLD)["up"], plain)
        self.assertGreater(moves.hours(line_kit("roof.rod_every_inland=1"), WORLD)["up"], moves.hours(line_kit("roof.rod_every_inland=2"), WORLD)["up"])


class Cost(Case):
    def test_month_by_hand(self):
        """36 million won over 20 years at 2 %, 1 % a year of repairs, ten moves at 2.4 million."""
        got = sum(cost.month(36e6, 2.4e6, WORLD).values())
        self.assertAlmostEqual(got, 36e6 * .02 / (1 - 1.02 ** -20) / 12 + 36e4 / 12 + 24e6 / 240)
        free = {**WORLD, "life": {**WORLD["life"], "interest": 0}}
        self.assertAlmostEqual(cost.month(36e6, 0, free)["the price, with interest"], 36e6 / 240)

    def test_price_against_the_study(self):
        """The study left out fan, wiring and cooler; it paid a flat price for each screw and rounded to half a million."""
        for steps, shell, standing in ((3, 16.3, 20.2), (5, 23.4, 27.7), (7, 30.4, 35.7), (10, 40.9, 47.2)):
            kit = study_kit(steps=steps)
            got = cost.standing(kit, WORLD)
            self.assertAlmostEqual(sum(cost.shell(kit, WORLD).values()) * WORLD["prices"]["margin"] / 1e6, shell, delta=.06)
            self.assertAlmostEqual((sum(got.values()) - got["fan, wiring, cooler, pipes to the site's connections"]) / 1e6, standing, delta=.3)
        self.assertAlmostEqual(sum(cost.move(study_kit(), WORLD).values()) / 1e6, 2.41, delta=.02)

    def test_panels_by_the_square_metre(self):
        """16 floor panels of 2.13 m, 16 for the roof along its slope and 24 for the walls; a little more for the triangles over the end walls. A strip of 0.35 m costs half a panel."""
        kit = Kit(as_written())
        a_metre = lambda role, mm: kit.cores[role]["price_m2"] + kit.cores[role]["price_mm"] * mm
        slope = 2.13 * (1 + .08 ** 2) ** .5
        want = 16 * 2.13 * a_metre("floor", 120) + 16 * slope * a_metre("roof", 190) + 24 * 2.3 * a_metre("wall", 130) + 4.26 * .1704 * 1.3 * a_metre("wall", 130)
        self.near(cost.line_panels(kit, WORLD["prices"]), want, 1e-9)
        wider = Kit(as_written("house.width=4.61"))
        rows = [k for k in wider.kinds if k["cut"]]
        self.assertEqual([(k["role"], k["count"], round(k["width"], 2)) for k in rows], [("wall", 2, .35)])

    def test_nothing_is_free(self):
        for extra in ("roof.extra_board=0.03", "windows.shade=0.65", "fire.alarms=1", "fire.extinguishers=1", "end_walls.rods_inland=true", "panel.wall=0.15", "panel.roof=0.15", "panel.floor=0.15",
                      "services.riser_drains_itself=true", "anchors.long.helix=0.3", "anchors.inland.edge=long", "windows.u=0.9", "windows.sun=0.3", "services.heat_recovery=0.85"):
            with self.subTest(extra=extra):
                self.assertGreater(price(study_kit(extra)), price(study_kit()))
        for extra in ("panel.wall=0.15", "panel.roof=0.21", "panel.floor=0.14", "panel.skin=0.0006", "roof.rod_every_inland=1", "end_walls.plates_inland=1", "services.reach=10"):
            with self.subTest(extra=extra):
                self.assertGreater(price(Kit(as_written(extra))), price(Kit(as_written())))

    def test_the_heaps_add_up(self):
        for kit in (study_kit(), line_kit(), line_kit(design="open-kit")):
            heaps = cost.heaps(kit, WORLD)
            self.near(sum(heaps.values()), price(kit), 1e-9)
            self.assertNotIn("Other parts", heaps, "a line of the price that no heap of cost.HEAPS names")

    def test_the_fan_and_the_cooler_apart(self):
        """The owner's price category leaves both out; the total counts them, and the note says what it would be without."""
        got = cost.read(line_kit(), WORLD)["price_m2"]
        without = float(got.note.split()[0])
        apart = sum(CATALOG["connect"][line_kit().design["services"][way]].get("price", 0) for way in ("air", "cooling"))
        self.assertAlmostEqual((got.value - without) * line_kit().inside, apart / 1e6, delta=.02)


class CoastSet(Case):
    """What a site at the sea needs more: brought there, not carried everywhere."""

    def test_counted_by_hand(self):
        """8 m: rods at joints 1, 3, 5, 7 on both sides, studs at the ridge's joints 2, 4, 6, plates across three joints of each end wall, and a second screw at each corner."""
        kit = Kit(as_written())
        got = cost.coast_set(kit, WORLD)
        self.assertEqual(got["pieces"], {"upright rods with their plates": 8, "ridge studs": 3, "plates between the end walls' panels": 6, "more ground screws": 4})
        own, m = CATALOG["finish"], CATALOG["minutes"]
        self.near(got["hours"], (8 * m["rod"] + 3 * m["stud"] + 6 * m["link"] + 4 * WORLD["minutes"]["screw"]) / 60, 1e-9)
        steel = 8 * (kit.rod_kg() + own["plate_kg"]) + 3 * own["stud_plate_kg"] + 6 * own["link_kg"]
        self.near(got["kg"], steel + 3 * own["stud_kg"] + kit.anchor_kg("coast") - kit.anchor_kg("inland"), 1e-9)

    def test_nothing_twice(self):
        """A kit that carries everything everywhere needs less from the coast set."""
        full = cost.coast_set(Kit(as_written("roof.rod_every_inland=1", "end_walls.plates_inland=1")), WORLD)
        self.assertEqual(set(full["pieces"]), {"more ground screws"})
        self.assertLess(full["won"], cost.coast_set(Kit(as_written()), WORLD)["won"])
        self.assertEqual(cost.coast_set(study_kit("end_walls.rods_coast=false"), WORLD)["pieces"], {"more ground screws": 4})


class Permission(Case):
    def test_area_and_headroom(self):
        six, seven = (permission.read(study_kit(steps=n), WORLD) for n in (6, 7))
        self.assertLess(six["area_law"].value, 33)
        self.assertGreater(seven["area_law"].value, 33)
        self.assertAlmostEqual(seven["headroom"].value, 2.26, delta=.005)
        self.assertAlmostEqual(seven["daylight"].value, 6 * .85 * 1.25 / 33.9, delta=.001)

    def test_nobody_has_signed(self):
        self.assertFalse(permission.read(line_kit(), WORLD)["engineer"].value)
        self.assertEqual(permission.read(line_kit("permission.engineer_signed=true"), WORLD)["engineer"].proof, "claimed")         # a setting is no signature


if __name__ == "__main__":
    unittest.main()
