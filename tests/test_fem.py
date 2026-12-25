"""The finite element solver against answers from the textbooks. Each beam or plate here can be checked on paper."""
from math import cos, pi, radians, sin

from home.fem import STEADY, Structure, section
from . import Case

BIG = 1e8                       # kN/m: a support that does not give


def hold(s, node, ways):
    for way in ways:
        s.spring(node, [0, 0, 0], -1, [0, 0, 0], way, BIG, "support")


def net(s, long, wide, nx, ny, skin, axes, about="plate"):
    """A flat plate of nx x ny elements from the origin, lying in the plane of its first two axes."""
    x, y, _ = axes
    g = [[s.node(*[x[k] * long * i / nx + y[k] * wide * j / ny for k in range(3)]) for j in range(ny + 1)] for i in range(nx + 1)]
    for i in range(nx):
        for j in range(ny):
            s.panel([g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]], axes, long / nx, wide / ny, skin, about)
    return g


def pressed(g, nx, ny, total, way):
    """The same push on every square metre, handed to the nodes."""
    loads = {}
    for i in range(nx):
        for j in range(ny):
            for n in (g[i][j], g[i + 1][j], g[i + 1][j + 1], g[i][j + 1]):
                forces = loads.setdefault(n, [0.0] * 6)
                for k in range(3):
                    forces[k] += way[k] * total / nx / ny / 4
    return [[n, f] for n, f in loads.items()]


FLAT = [[1, 0, 0], [0, 1, 0], [0, 0, 1]]


class Panels(Case):
    def strip(self, axes):
        """A roof panel, 2 m between its supports, under 3 kPa."""
        core = section(0.0005, 0.1495, 2000)
        s = Structure()
        g = net(s, 2.0, 1.0, 10, 2, core, axes)
        x, y, z = axes
        for j in range(3):
            hold(s, g[0][j], [z])
            hold(s, g[10][j], [z])
        hold(s, g[0][0], [x, y])
        hold(s, g[10][0], [y])
        s.factor()
        got = s.solve(pressed(g, 10, 2, 6.0, [-v for v in z]))
        return s, g, got, core

    def test_a_panel_bends_as_a_beam_with_a_soft_core(self):
        # bending: 5 q L4 / 384 EI, EI = E t d2 / 2 = 210e6 x 0.0005 x 0.15^2 / 2 = 1181.25 kNm2; shear: q L2 / 8 / (G d2 / core) = 3 x 4 / 8 / 301.0
        s, g, got, core = self.strip(FLAT)
        by_hand = 5 * 3 * 16 / 384 / 1181.25 + 3 * 4 / 8 / (2000 * 0.15 ** 2 / 0.1495)
        self.near(-got["shifts"][g[5][1]][2], by_hand, 0.015)
        self.near(by_hand * 1000, 5.512, 0.001)

    def test_its_skins_and_core_carry_what_they_should(self):
        # in the middle M = q L2 / 8 = 1.5 kNm: 1.5 / (0.0005 x 0.15) = 20 MPa. At 0.1 m from the end V = 3 x 0.9 = 2.7 kN: 2.7 / 0.15 = 18 kPa
        s, g, got, _ = self.strip(FLAT)
        beside_the_middle = s.elements[4 * 2]
        skins, _ = s.skin_stress(beside_the_middle, got["shifts"])
        self.near(max(p for p, _ in skins), 20 * 0.99, 0.03)
        _, core = s.skin_stress(s.elements[0], got["shifts"])
        self.near(core, 18.0, 0.04)

    def test_it_does_not_matter_which_way_a_panel_faces(self):
        a, b = radians(30), radians(50)
        x = [cos(a) * cos(b), sin(a) * cos(b), sin(b)]
        y = [-sin(a), cos(a), 0.0]
        z = [x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0]]
        _, g, flat, _ = self.strip(FLAT)
        _, _, slanted, _ = self.strip([x, y, z])
        n = g[5][1]
        self.near(sum(slanted["shifts"][n][k] * z[k] for k in range(3)), flat["shifts"][n][2], 1e-6)

    def test_a_square_plate_held_all_round(self):
        # Timoshenko: 0.00406 q a4 / D for a thin one
        thin = section(0.0005, 0.02, 1e9)
        s = Structure()
        g = net(s, 1.0, 1.0, 8, 8, thin, FLAT)
        for i in range(9):
            for j in range(9):
                if i in (0, 8) or j in (0, 8):
                    hold(s, g[i][j], [[0, 0, 1]])
        hold(s, g[0][0], [[1, 0, 0], [0, 1, 0]])
        hold(s, g[8][0], [[0, 1, 0]])
        s.factor()
        got = s.solve(pressed(g, 8, 8, 1.0, [0, 0, -1]))
        self.near(-got["shifts"][g[4][4]][2], 0.00406 / thin["bend"], 0.01)

    def test_a_wall_pushed_sideways_in_its_own_plane(self):
        # a wall 1 m wide and 4 m high, held at its foot, pushed at its head: P h3 / 3EI + 1.2 P h / GA, with E t = 210e6 x 0.001
        s = Structure()
        g = net(s, 4.0, 1.0, 16, 4, section(0.0005, 0.1, 2000), FLAT)
        for j in range(5):
            hold(s, g[0][j], [[1, 0, 0], [0, 1, 0], [0, 0, 1]])
            hold(s, g[16][j], [[0, 0, 1]])
        s.factor()
        got = s.solve([[g[16][j], [0, share, 0, 0, 0, 0]] for j, share in enumerate((1.25, 2.5, 2.5, 2.5, 1.25))])
        by_hand = 10 * 64 / 3 / (210e6 * 0.001 / 12) + 1.2 * 10 * 4 / (210e6 / 2.6 * 0.001)
        self.near(got["shifts"][g[16][2]][1], by_hand, 0.03)


class Tubes(Case):
    TUBE = {"young": 205e6, "area": 12.13e-4, "inertia": 187e-8, "twist": 300e-8, "modulus": 37.5}

    def test_a_beam_between_two_posts(self):
        # P L3 / 48 EI = 10 x 27 / 48 / 383.35 = 14.67 mm; M = P L / 4 = 7.5 kNm
        s = Structure()
        n = [s.node(x, 0, 0) for x in (0, 1.5, 3)]
        s.beam(n[0], n[1], self.TUBE, "beam")
        s.beam(n[1], n[2], self.TUBE, "beam")
        hold(s, n[0], [[1, 0, 0], [0, 1, 0], [0, 0, 1]])
        hold(s, n[2], [[0, 1, 0], [0, 0, 1]])
        s.factor()
        got = s.solve([[n[1], [0, -10, 0, 0, 0, 0]]])
        self.near(-got["shifts"][n[1]][1], 10 * 27 / 48 / (205e6 * 187e-8), 1e-3)
        forces = s.beam_forces(s.elements[0], got["shifts"])
        self.near(max(forces["moments"]), 7.5, 1e-3)
        self.near(abs(forces["shears"][0]) + abs(forces["shears"][1]), 5.0, 1e-3)

    def test_a_tube_beside_its_nodes_is_pulled_and_bent(self):
        # pulled at a point 0.1 m beside its axis, a cantilever's end moves by P L / EA and turns by P 0.1 L / EI
        s = Structure()
        a, b = s.node(0, 0, 0), s.node(2, 0, 0)
        s.beam(a, b, self.TUBE, "beam", [0.0, 0.1, 0.0])
        for arm, way in (([0, 0, 0], [1, 0, 0]), ([0, 0, 0], [0, 1, 0]), ([0, 0, 0], [0, 0, 1]), ([0, 1, 0], [1, 0, 0]), ([1, 0, 0], [0, 0, 1]), ([0, 1, 0], [0, 0, 1])):
            s.spring(a, arm, -1, arm, way, BIG, "support")
        s.factor()
        got = s.solve([[b, [10, 0, 0, 0, 0, 0]]])
        turn = 10 * 0.1 * 2 / (205e6 * 187e-8)
        self.near(got["shifts"][b][5], turn, 1e-3)
        self.near(got["shifts"][b][0], 10 * 2 / (205e6 * 12.13e-4) + 0.1 * turn, 1e-3)
        self.near(s.beam_forces(s.elements[0], got["shifts"])["pull"], 10, 1e-3)


class Joints(Case):
    def beam_on(self, only, tight=0.0):
        """A stiff bar on two supports 1 m apart, the left one of which can only press or only pull; it may tip."""
        s = Structure()
        n = [s.node(x, 0, 0) for x in (0, 1, 2)]
        for i in (0, 1):
            s.beam(n[i], n[i + 1], {"young": 205e6, "area": 0.01, "inertia": 1e-3, "twist": 1e-3, "modulus": 1000}, "bar")
        hold(s, n[1], [[1, 0, 0], [0, 1, 0], [0, 0, 1]])
        left = s.spring(n[0], [0, 0, 0], -1, [0, 0, 0], [0, -1, 0], 1000, "left", only, tight)      # its pull is positive when the bar rises from the ground
        s.spring(n[0], [0, 0, 0], -1, [0, 0, 0], [0, 1, 0], 1, "a weak spring that keeps the bar from spinning")
        s.factor()
        return s, n, left

    def test_a_contact_presses_but_does_not_pull(self):
        s, n, left = self.beam_on("press")
        down, up = s.solve([[n[0], [0, -5, 0, 0, 0, 0]]]), s.solve([[n[2], [0, -5, 0, 0, 0, 0]]])
        self.near(down["pulls"][left], -5 * 1000 / 1001, 1e-3)
        self.assertEqual((up["pulls"][left], up["open"]), (0.0, 1))
        self.near(up["shifts"][n[0]][1], 5 / (1 + 3 * STEADY), 1e-3)    # only the weak spring is left, and the little that steadies each node

    def test_a_rod_pulls_but_does_not_press(self):
        s, n, left = self.beam_on("pull")
        self.assertEqual(s.solve([[n[0], [0, -5, 0, 0, 0, 0]]])["pulls"][left], 0.0)
        self.near(s.solve([[n[2], [0, -5, 0, 0, 0, 0]]])["pulls"][left], 5 * 1000 / 1001, 1e-3)

    def test_a_tight_rod_goes_slack_later(self):
        # tightened to 3 kN against a support that gives as much as the rod: 2 kN more push than that and it is slack
        s, n, left = self.beam_on("pull", tight=3.0)
        self.near(s.solve([[n[2], [0, -5, 0, 0, 0, 0]]])["pulls"][left], 5.0, 0.01)
        self.assertEqual(s.solve([[n[0], [0, -5, 0, 0, 0, 0]]])["pulls"][left], 0.0)

    def test_something_loose_is_reported(self):
        s = Structure()
        s.node(0, 0, 0)
        with self.assertRaises(ValueError):
            s.factor()
