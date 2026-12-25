import unittest

from home import score as S
from tests import Case, line, line_kit, study_kit

# From the study's own program: steps, m2 inside, m2 by law, panels, windows, posts, anchors inland and coast, tubes, kg, m3 packed, m of joint
STUDY = ((3, 13.9, 14.9, 26, 2, 3, 9, 13, 8, 1853, 10.3, 89), (4, 18.9, 20.0, 32, 3, 3, 9, 13, 8, 2292, 12.6, 110),
         (5, 23.9, 25.2, 38, 4, 4, 12, 16, 12, 2761, 15.0, 130), (6, 28.9, 30.3, 44, 5, 4, 12, 16, 12, 3201, 17.3, 151),
         (7, 33.9, 35.5, 50, 6, 5, 15, 19, 16, 3670, 19.6, 172), (8, 38.9, 40.6, 56, 7, 5, 15, 19, 16, 4110, 21.9, 192),
         (9, 43.9, 45.8, 62, 8, 6, 18, 22, 20, 4579, 24.3, 213), (10, 48.9, 50.9, 68, 9, 6, 18, 22, 20, 5018, 26.6, 234))


class Pressed(Case):
    """The first kit: panels pressed in a mould."""

    def test_against_the_study(self):
        for steps, inside, law, panels, windows, posts, inland, coast, tubes, kg, m3, joint in STUDY:
            with self.subTest(steps=steps):
                k = study_kit(steps=steps)
                self.assertEqual((k.panels, k.windows, k.posts, k.anchor_count("inland"), k.anchor_count("coast"), k.tubes), (panels, windows, posts, inland, coast, tubes))
                for got, want, near in ((k.inside, inside, .06), (k.area_law, law, .06), (k.kg(), kg, 2), (k.volume_packed(), m3, .06), (sum(k.joints.values()), joint, 1)):
                    self.assertAlmostEqual(got, want, delta=near)

    def test_one_panel_by_hand(self):
        got = study_kit().panel_materials("wall", 2.30, 0.125, 1.15)
        skins = (1.15 * 2.30 + 1.03 * 2.18) * (0.0005 * 7850 + 0.04)        # the inside skin stops 60 mm short all round
        foam = 1.07 * 2.22 * 0.124 * 52
        rails = (1.15 * 2.30 - 1.07 * 2.22) * 0.124 * 200 + 6.9 * 0.060 * 1.3
        for name, want in (("skins", skins), ("foam", foam), ("rails", rails), ("locks", 1.5)):
            self.assertAlmostEqual(got[name], want, places=6)
        self.assertAlmostEqual(study_kit().panel_kg(), 44.3, delta=.05)
        self.assertAlmostEqual(study_kit().window_panel_kg(), 48.7, delta=.05)

    def test_nothing_is_free(self):
        """Every extra weighs something."""
        plain = study_kit().kg()
        for extra in ("roof.extra_board=0.03", "windows.shade=0.65", "fire.alarms=1", "fire.extinguishers=1", "end_walls.rods_inland=true", "panel.wall=0.15", "panel.roof=0.15", "panel.floor=0.15",
                      "services.riser_drains_itself=true"):
            with self.subTest(extra=extra):
                self.assertGreater(study_kit(extra).kg(), plain)

    def test_a_ground_screw_by_hand(self):
        """A 2.0 m tube of 76 x 3.6 mm, a 150 mm helix of 6 mm plate and a head of 3.4 kg; five of the fifteen are the long kind."""
        short = (3.14159 * (.076 - .0036) * .0036 * 2.0 + 3.14159 / 4 * (.150 ** 2 - .076 ** 2) * .006) * 7850 + 3.4
        long = (3.14159 * (.089 - .0040) * .0040 * 2.5 + 3.14159 / 4 * (.200 ** 2 - .089 ** 2) * .006) * 7850 + 3.4
        self.assertAlmostEqual(study_kit().anchor_kg(), 10 * short + 5 * long, places=2)
        self.assertGreater(study_kit("anchors.long.helix=0.4").anchor_kg(), study_kit().anchor_kg() + 5 * 5)

    def test_refuses(self):
        for change in ("house.length=2", "windows.count=11", "panel.core_conductivity=0.007", "windows.u=0.2", "anchors.long.helix=0.8", "roof.rod_every_inland=3", "windows.width=1.12"):
            with self.subTest(change=change), self.assertRaises(ValueError):
                study_kit(change)


class FromTheLine(Case):
    """Kits of panels bought from a continuous line."""

    def test_one_panel_by_hand(self):
        """1 m of a wall 2.3 m tall and 131 mm thick: two skins of 0.5 mm with paint, foam between them, a seal round it, a cap and an angle at each end."""
        k = line_kit()
        got = k.panel_materials("wall", 2.30, 0.131, 1.0)
        core = k.cores["wall"]["core_density"]
        self.assertAlmostEqual(got["line_panel"], 2.30 * (2 * (k.skin * 7850 + 0.04) + (0.131 - 2 * k.skin) * core))
        self.assertAlmostEqual(got["gaskets"], 6.6 * 0.06)
        self.assertAlmostEqual(got["angles"], 2 * 1.4)

    def test_rows_of_panels(self):
        """Whole panels from one end, a narrower one at the other. What nobody can cut is shared by the last two."""
        k = line_kit()
        self.assertEqual(k.row(4.0), [0, 1, 2, 3, 4])
        self.near(k.row(4.4)[-1] - k.row(4.4)[-2], 0.4, 1e-9)
        ends = k.row(4.1)
        self.assertEqual((len(ends), ends[-1]), (6, 4.1))
        self.near(ends[-1] - ends[-2], 0.55, 1e-6)
        self.near(ends[-2] - ends[-3], 0.55, 1e-6)

    def test_openings_stay_out_of_corners(self):
        for width in (3.9, 4.26, 4.8):
            for p in line_kit(f"house.width={width}").layout():
                self.assertFalse(p["opening"] and p["corner"], width)

    def test_as_many_panels_as_places(self):
        for change in ("house.length=7", "house.length=8.5", "house.width=3.9", "house.width=4.8", "panel.wall=0.18"):
            k = line_kit(change)
            with self.subTest(change=change):
                self.assertEqual(len(k.layout()), k.wall_panels)
                self.near(sum(kind["count"] * kind["width"] for kind in k.kinds if kind["role"] == "wall"), 2 * sum(k.wall_rows), 1e-9)
                self.near(sum(kind["count"] * kind["width"] for kind in k.kinds if kind["role"] == "floor"), 2 * k.L, 1e-9)

    def test_rods_and_studs_take_turns(self):
        """With a rod at every second joint only, a stud stands at the joints between; the ends have both."""
        for length in (7, 8):
            k = line_kit(f"house.length={length}", "roof.rod_every_inland=2", "roof.rod_every_coast=1")
            rods, studs = k.rod_joints("inland"), k.stud_joints("inland")
            self.assertEqual(sorted({*rods, *studs}), list(range(length + 1)))
            self.assertEqual({*rods} & {*studs}, {0, length})
            self.assertEqual((k.rod_joints("coast"), k.stud_joints("coast")), (list(range(length + 1)),) * 2)
        self.assertEqual(line_kit(design="open-kit").rod_joints("inland"), list(range(9)))                       # a roof held by ties needs them all

    def test_the_room_keeps_its_width(self):
        """Thicker walls grow outwards: the end walls keep their whole panels."""
        thin, thick = line_kit(), line_kit("panel.wall=0.18")
        self.near(thick.W - 2 * thick.T, thin.W - 2 * thin.T, 1e-9)
        self.near(thick.W - thin.W, 2 * (0.18 - thin.T), 1e-9)

    def test_what_is_fitted_is_not_handled(self):
        k = line_kit()
        self.assertEqual(k.pieces(), sum(p.count for p in k.parts() if not p.fitted) + k.anchor_count())
        self.assertIn("Corner plates in the panels", [p.name for p in k.parts() if p.fitted])
        self.assertLess(k.pieces(), study_kit().pieces())

    def test_nothing_is_free(self):
        plain = line_kit().kg()
        for path, value in (("panel.wall", .02), ("panel.roof", .02), ("panel.floor", .02), ("panel.skin", .0001), ("windows.shade", .3)):
            design = line()
            now = design[path.split(".")[0]][path.split(".")[1]]
            with self.subTest(setting=path):
                self.assertGreater(line_kit(f"{path}={now + value:g}").kg(), plain)
        self.assertGreater(line_kit("roof.rod_every_inland=1").kg(), line_kit("roof.rod_every_inland=2").kg())

    def test_every_design_can_be_built(self):
        for name in S.names():
            if S.load(name)["kind"] == "kit":
                self.assertGreater(line_kit(design=name).panels, 20)


if __name__ == "__main__":
    unittest.main()
