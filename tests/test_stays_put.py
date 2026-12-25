import unittest
from math import hypot, pi, sqrt

from home import stays_put as P
from home.catalog import CATALOG
from home.kit import Kit
from home.stays_put import Strength, clay_for_pull, gust_pressure, highest, read
from tests import GOAL, Case, as_written, line_kit, study_kit

WORLD = GOAL.world()
OWN = CATALOG["finish"]
G = 9.81


def strength(*changes):
    return Strength(study_kit(*changes), WORLD)


def lined(*changes):
    """The line kit at the sizes of its hand-worked cases."""
    return Strength(Kit(as_written(*changes)), WORLD)


class AgainstTheStudy(Case):
    """Shares of strength of the first kit, from the study's own program. Finite elements later found some places worse than its even spreading:
    those factors have names, and stand here beside the study's numbers."""

    def test_wind(self):
        names = {"Wall panel at a corner: skin": 1, "Wall panel at a corner: foam": 1, "Panel strips beside a window: skin": 1.05, "Tie rod M10": 1, "Corner anchors, pulled": P.UNEVEN_ROD}
        for gust, site, broken, want in ((45, "inland", False, (.36, .24, .34, .25, .63)), (45, "inland", True, (.47, .32, .45, .33, .71)),
                                         (60, "coast", False, (.63, .44, .60, .46, .39)), (60, "coast", True, (.84, .58, .79, .61, .43))):
            got = strength().wind(gust, site, broken)
            for (name, more), share in zip(names.items(), want):
                with self.subTest(gust=gust, broken=broken, part=name):
                    self.assertAlmostEqual(got[name], share * more, delta=.007)

    def test_snow_and_people(self):
        """The study let the foam carry snow as long as it likes; it holds 0.4 of its strength for weeks."""
        got = {**strength().snow(3.0), **strength().floor(2.0)}
        for name, share in (("Roof panel: skin", .73), ("Roof panel, against a tested one", .96), ("Middle beam", .70), ("Middle post", .19 * P.OVER_POSTS), ("Floor panel: skin", .60),
                            ("Middle base tube", .55), ("Roof panel: foam, for weeks", .52 / .4)):
            with self.subTest(part=name):
                self.assertAlmostEqual(got[name], share, delta=.01)


class ByHand(Case):
    def test_gust_pressure(self):
        self.assertAlmostEqual(gust_pressure(45), 1.240, places=3)          # kPa: half of 1.225 kg/m3 times 45 squared

    def test_screw_in_clay(self):
        """Friction on 1.1 m of a 76 mm shaft, and nine times the clay's strength on a 150 mm helix."""
        screw = {"shaft": .076, "wall": .0036, "helix": .150, "length": 2.0, "pull_test": 15}
        area = pi * .076 * 1.1 + 9 * pi / 4 * (.150 ** 2 - .076 ** 2)
        self.assertAlmostEqual(clay_for_pull(screw, 15), 15 / area)
        self.assertAlmostEqual(clay_for_pull(screw, 15), 39.4, delta=.1)
        self.assertAlmostEqual(clay_for_pull({**screw, "helices": 2}, 15), 15 / (area + 9 * pi / 4 * (.150 ** 2 - .076 ** 2)))

    def test_snow_on_a_middle_anchor(self):
        """Each carries 2.3 x 2.3 m of roof and of floor: 1.2 dead + 1.6 snow, and 1.2 dead + 0.5 people."""
        panel = 44.26 / (1.15 * 2.30) * G / 1e3
        roof, floor = 1.2 * (panel + .03) + 1.6 * 3.0, 1.2 * (panel + .10 + .42) + .5 * 2.0
        push = (roof + floor) * 2.3 ** 2 + 1.2 * .1 * 2.3 + .3
        self.assertAlmostEqual(strength().anchor_pushes(3.0)["middle"], push, delta=.02)
        clay = push / (pi * .089 * 1.6 + 9 * pi / 4 * .200 ** 2)
        self.assertAlmostEqual(read(study_kit(), WORLD)["soft_ground"].value, clay, delta=.05)

    def test_a_bolt_through_two_skins(self):
        """AISI S100: 0.46 mm of steel tears at a 10 mm bolt when C x d x t x Fu is reached, C = 4 - 0.1 d/t = 1.83."""
        self.near(P.bolt_in_skins(.46), 2 * (4 - .1 * 10 / .46) * 10 * .46 * 330 * .6 / 1e3, 1e-9)
        self.near(P.bolt_in_skins(.46), 3.33, .005)

    def test_snow_on_the_roof(self):
        """A strip 1 m wide on 2.09 m: the foam carries half the load at each end over its whole depth, and half its strength is left after weeks."""
        s = lined()
        dead = s.k.panel_kg("roof") / s.k.slope * G / 1e3 + .03
        load = 1.2 * dead + 1.6 * 3.0
        got = s.snow(3.0)
        self.near(got["Roof panel: foam, for weeks"], load * 2.09 / 2 / .1895 / (70 / 1.25 * .5), .002)          # 70 kPa in the test, 1.25 for safety
        self.near(got["Roof panel: skin"], load * 2.09 ** 2 / 8 / (.46 * .1895) / s.foam["roof"]["skin"], .002)
        self.near(got["Middle beam"], (load * 2.13 + 1.2 * .1) * 2.667 ** 2 / 8 / 37.5 * 1e3 / (325 / 1.1), .002)

    def test_folded_steel_under_a_wall(self):
        """The 1.5 mm web of the floor's steel edge, 120 mm tall, is a plate that buckles between its two flanges: pi2 E / 12 (1 - v2) x (t/h)2. The load under a wall
        comes from above; under the roof it comes in over the whole depth, and then the same web carries 18.6 instead of 9.87 in place of pi2 (a plate column under an even load
        along its height, pinned at both ends)."""
        s = lined()
        web = 9.8696 * 205e3 / 10.92 * (1.5 / 120) ** 2 * 1.5 / 1.1                       # N/mm = kN/m
        self.near(s.web(.120), web, .001)
        self.near(P.GROWS, 9.8696 / 18.6, .001)
        load = (1.2 * s.roof_load + 1.6 * 3) * 2.13 / 2
        self.near(s.snow(3.0)["Steel edge of the floor, under a wall"], (load + 1.2 * s.panel_load * 2.3 + 3) / web, .002)
        self.near(s.snow(3.0)["Steel edge of the roof, on a wall"], (.5306 * load + 3) / (web * (120 / 190) ** 2), .002)

    def test_the_last_ground_screw(self):
        """At the end of the house half a bay of roof, wall and floor edge comes down on one screw through 0.52 m of the wall's outer skin."""
        s = lined()
        load = (1.2 * s.roof_load + 1.6 * 3) * 2.13 / 2 + 1.2 * s.panel_load * 2.3
        self.near(s.snow(3.0)["Long wall over the last ground screw"], (load * 2.667 / 2 + 3) / (.46 * 520 * s.foam["wall"]["skin"] / 1e3), .002)

    def test_a_roof_held_by_ties_puts_all_its_snow_on_the_long_walls(self):
        posts, ties = lined(), Strength(line_kit(design="open-kit"), WORLD)
        self.assertGreater(ties.snow(3.0)["Long wall over the last ground screw"], 1.5 * posts.snow(3.0)["Long wall over the last ground screw"])
        self.assertIn("Steel edge of the floor, under a wall", ties.snow(3.0))

    def test_two_slopes_that_lean_on_each_other(self):
        """They push outward with w B2 / 2h a metre, which the ties take, one every metre."""
        s = Strength(line_kit(design="open-kit"), WORLD)
        k = s.k
        load = 1.2 * s.roof_load + 1.6 * 3
        self.near(s.snow(3.0)["Ties across the eaves, pulled"], load * k.B ** 2 / 2 / (k.fall * k.B) * k.A / (k.tie["area"] * 32.5 / 1.1), .001)


class Storm(Case):
    def test_the_push_on_an_end_wall(self):
        """45 m/s: 1.3 x 1.24 kPa on half the wall, the roof's edge and half its rise, over 8 m, shared by two end walls. Their four panels tip one by one, one is lost to the door."""
        s = lined()
        push = 1.3 * 1.2403 * (1.15 + .008 + .19 + .0852) * 4 * 1.3
        self.near(push, 12.0, .01)
        got = s.wind(45, "inland", True)
        lift = ((1.2 + .65) * 1.3 * 1.2403 - .9 * s.roof_load) / 2
        pull = push * 2.3 / 3
        self.near(got["Tubes under the end walls"], (pull + lift) * .20 / (20.1e-3 * 325 / 1.1), .003)
        self.near(got["End wall panel's foot, pressed at a corner"], (pull + 1.5) / (.46 * 270 * s.foam["wall"]["skin"] / 1e3), .003)

    def test_a_rod_at_every_second_joint(self):
        """Two metres of the eaves then hang on one rod, a panel on two pins instead of four, and its steel edge stands out like a balcony."""
        every, second = lined("roof.rod_every_inland=1").wind(45, "inland", True), lined().wind(45, "inland", True)
        for name, times in (("Tie rod M10 strong", 2), ("Ridge studs", 2), ("Pins at the roof panels' corners", 2 * 1.05), ("Rivets at the walls' heads and feet", 1.6),
                            ("Steel edge of the roof, between two rods", 4), ("Steel edge of the roof, pulled by its pins", 1.05), ("Tubes under the end walls", 1), ("Corner anchors, pulled", 1)):
            with self.subTest(part=name):
                self.near(second[name], every[name] * times, 1e-6)
        lift = every["Tie rod M10 strong"] * 33.4                                          # kN on a metre
        self.near(second["End walls, held square by their rods"] - every["End walls, held square by their rods"], 1.1 * lift / 2 / 33.4, 1e-6)      # the corner rods hold a whole metre
        self.assertEqual(lined("roof.rod_every_inland=1").wind(60, "coast", True), lined().wind(60, "coast", True))         # the coast has its own set

    def test_the_strips_beside_the_door(self):
        """0.15 m are left of the panel, 75 mm on each side. They bend under the whole panel's wind, and the glass-fibre frame bends with them; the pull of a rod comes down on one."""
        s = lined()
        span, d = 2.27, .1295
        skins = .15 * (.46 + 1.0) * 1e-3                                                    # m2 of steel on one face: the skin and the second one
        steel = 210e6 * skins * d ** 2 / 2
        fibre = 2 * 23e6 * (.005 * .13 ** 3 / 12 + 2 * .04 * .005 * .065 ** 2)
        q = 1.05 * (.8 + .65) * 1.3 * 1.2403
        bent = q * span ** 2 / 8 * steel / (steel + fibre) / (skins * d) / 1e3 / s.foam["wall"]["skin"]
        pull = 1.3 * 1.2403 * (1.15 + .008 + .19 + .0852) * 4 * 1.3 * 2.3 / 3
        pressed = .27 * pull / (.15 * 1.46 * s.foam["wall"]["skin"])
        self.near(s.wind(45, "inland", True)["Panel strips beside the door: skin"], bent + pressed, .003)

    def test_the_middle_beams_end_beside_the_door(self):
        s = lined()
        end = ((1.2 * s.roof_load + 1.6 * 3) * 2.13 + .12) * 2.667 / 2
        self.near(s.snow(3.0)["Strip beside the door, under the middle beam's end"], 1.25 * end / 2 / (.15 * 1.46 * s.foam["wall"]["skin"]), .002)
        self.assertNotIn("Strip beside the door, under the middle beam's end", lined("frame.end_posts=true").snow(3.0))         # with a post there it carries nothing

    def test_ground_screws_share_by_stiffness(self):
        """Eight of 76 x 3.6 mm and four of 89 x 4.0: the thick ones are twice as stiff and take twice the push."""
        s = lined()
        thin, thick = .076 ** 4 - .0688 ** 4, .089 ** 4 - .081 ** 4
        self.near(thick / thin, 1.79, .01)
        whole = 8 * thin + 4 * thick
        want = max(s.anchor_bending(50 * thin / whole, s.k.anchor("inland", "edge")), s.anchor_bending(50 * thick / whole, s.k.anchor("inland", "middle")))
        self.near(s.anchors_bent(50, "inland"), want, 1e-9)
        self.near(s.anchors_bent(50, "coast"), s.anchor_bending(50 / s.k.anchor_count("coast"), s.k.anchor("coast", "edge")), 1e-9)          # all alike: an even share

    def test_a_ground_screw_pushed_at_its_head(self):
        """Broms: the clay holds it with nine times its strength over the depth that is needed, below a depth of one and a half shafts."""
        s, a = lined(), {"shaft": .076, "wall": .0036, "helix": .150, "length": 2.0, "pull_test": 15}
        clay = clay_for_pull(a, 15)
        moment = 3 * (.4 + 1.5 * .076 + .5 * 3 / (9 * clay * .076))
        self.near(s.anchor_bending(3, a), moment / (pi / 32 * (.076 ** 4 - .0688 ** 4) / .076 * 235e3 / 1.1), 1e-9)

    def test_plates_make_neighbours_tip_together(self):
        with_plates, without = lined("end_walls.plates_inland=1").wind(45, "inland", True), lined().wind(45, "inland", True)
        self.assertIn("Pins between the end walls' panels", with_plates)
        self.assertNotIn("Pins between the end walls' panels", without)
        self.assertLess(with_plates["End wall panel's foot, pressed at a corner"], without["End wall panel's foot, pressed at a corner"])

    def test_without_its_screws(self):
        """It slides when the wind's push is 0.4 of what still rests on the ground, and lifts off when the suction on the roof is its weight."""
        s = lined()
        k, loose = s.k, s.loose()
        weight, tall = k.kg() * G / 1e3, .12 + .19 + k.height_side + .0852
        q = lambda gust: gust_pressure(gust)
        self.near(1.3 * q(loose["slides"]) * 8 * tall, .4 * (weight - .9 * q(loose["slides"]) * 8 * 4.26), 1e-6)
        self.near(.9 * q(loose["lifts off"]) * 8 * 4.26, weight, 1e-6)
        self.near(1.3 * q(loose["tips over"]) * 8 * tall * (.4 + tall / 2) + .9 * q(loose["tips over"]) * 8 * 4.26 * 2.13, weight * 2.13, 1e-6)

    def test_water_runs_off_a_bent_roof(self):
        """A steady load bends a sandwich strip by 5 w L4 / 384 EI and w L2 / 8 GA; under weeks of snow the foam creeps to 3.4 times its first bend."""
        s = lined()
        bends, slides = 210e6 * .46e-3 * .1895 ** 2 / 2, 2000 * .1895
        load, span = s.roof_load + 3, 2.09
        crept = (load + s.roof_load * 3 + 3 * s.foam["roof"]["creep"]) / slides
        self.near(s.sag(3), (5 * load * span ** 4 / 384 / bends + crept * span ** 2 / 8) * 1e3, 1e-6)
        self.near(s.fall_left(3), .08 - load * span ** 3 / 24 / bends - crept * span / 2, 1e-6)


class Readings(Case):
    def test_a_reading_is_where_the_first_part_gives(self):
        s, out = strength(), read(study_kit(), WORLD)
        self.assertAlmostEqual(max(s.snow(out["snow"].value).values()), 1, places=6)
        self.assertAlmostEqual(max(s.wind(out["gust_inland"].value, "inland", True).values()), 1, places=6)
        self.assertAlmostEqual(highest(lambda x: {"half": x / 2}, 20), 2, places=6)

    def test_more_material_is_stronger(self):
        base = read(study_kit(), WORLD)
        self.assertGreater(read(study_kit("panel.floor=0.15"), WORLD)["floor_load"].value, base["floor_load"].value)
        self.assertLess(read(study_kit("panel.skin=0.0004"), WORLD)["floor_load"].value, base["floor_load"].value)
        kit = lambda *c: read(Kit(as_written(*c)), WORLD)
        base = kit()
        for change, target in (("panel.wall=0.15", "gust_inland"), ("panel.roof=0.21", "snow"), ("roof.rod_every_inland=1", "gust_inland")):
            with self.subTest(change=change):
                self.assertGreater(kit(change)[target].value, base[target].value)
        thin, thick = lined().wind(60, "coast", True), lined("panel.skin=0.0006").wind(60, "coast", True)
        for name in thin:
            if "skin" in name or "door" in name:
                self.assertLess(thick[name], thin[name], name)

    def test_every_check_has_a_name_that_says_where(self):
        """The same names tell the page which parts to colour, so none may be lost."""
        from home import shape
        known = {**shape.STORM, **shape.SNOWED}
        for design in ("line-kit", "open-kit", "brick-kit"):
            s = Strength(line_kit(design=design), WORLD)
            for name in [*s.wind(45, "inland", True), *s.wind(60, "coast", True), *s.snow(3.0)]:
                with self.subTest(design=design, check=name):
                    self.assertTrue(name in known or name.startswith(("Tie rod", "Diagonal rods")), name)


if __name__ == "__main__":
    unittest.main()
