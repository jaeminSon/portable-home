import unittest

from home.heatflow import INSIDE, Section


class HeatFlow(unittest.TestCase):
    def test_plain_wall(self):
        """Without any joint the answer is one division."""
        s = Section(0, 300, -20, 120).paint(0, 300, 100, 120, INSIDE).paint(0, 300, 0, 100, 0.022)
        flow = s.solve(0.13)
        by_hand = 1 / (0.04 + 0.1 / 0.022 + 0.13)
        self.assertAlmostEqual(flow.heat, 0.3 * by_hand, places=6)
        self.assertAlmostEqual(flow.coldest, 1 - 0.13 * by_hand, places=6)

    def test_iso_10211_case_2(self):
        """The standard's metal section behind insulation, 0 °C outside and 20 inside: 9.5 W/m and nine temperatures."""
        s = Section(0, 500, -20, 67.5).paint(0, 500, 47.5, 67.5, INSIDE).paint(0, 500, 0, 47.5, 0.029)
        s.paint(0, 1.5, 12.5, 46, 230).paint(0, 15, 11, 12.5, 230).paint(0, 15, 6, 11, 0.12).paint(0, 500, 46, 47.5, 230).paint(0, 500, 0, 6, 1.15)
        flow = s.solve(0.11, 0.06)
        self.assertAlmostEqual(20 * flow.heat, 9.5, delta=0.1)
        for x, y, want in ((0, 0, 7.1), (500, 0, 0.8), (0, 6, 7.9), (15, 6, 6.3), (500, 6, 0.8), (0, 11, 16.4), (15, 11, 16.3), (0, 47.5, 16.8), (500, 47.5, 18.3)):
            with self.subTest(x=x, y=y):
                self.assertAlmostEqual(20 * flow.temperature(x, y), want, delta=0.1)
