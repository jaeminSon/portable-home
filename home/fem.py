"""Finite elements in space: sandwich panels, steel tubes, and springs for the joints. Some joints can only pull or only press.

A panel is a four-cornered flat element: its two skins carry forces in its plane and bending, its core carries the shear
(membrane with incompatible modes, plate with mixed shear strains: Q6 and MITC4 in the textbooks). A tube is an ordinary
beam. A spring joins two points that may lie beside their nodes, on rigid arms.
Everything is linear except the joints. The house is solved once with all of them closed; then forces that undo the ones
which should have opened are found on a small matrix, until nothing changes.

Units: m, kN, kPa. A node has six freedoms: three shifts and three turns about x, y, z. tests/test_fem.py holds the known answers.
"""
from math import sqrt

from .numbers import add_scaled, dot

CORNERS = [[-1, -1], [1, -1], [1, 1], [-1, 1]]                  # of an element, in its own two directions
GAUSS = 0.5773502691896258
STEADY = 1e-2                                                   # kNm a radian at every node: a tube on pins would spin freely on its own axis


def cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]


# ---- one panel element

def section(skin, core, shear, young=210e6, poisson=0.3):
    """Stiffness of a metre of panel: two skins (m of steel each), a core (m) with this shear modulus (kPa)."""
    d = core + skin
    plane = young / (1 - poisson ** 2)
    return {"skin": skin, "d": d, "poisson": poisson, "stretch": 2 * skin * plane, "bend": skin * d ** 2 / 2 * plane, "shear": shear * d ** 2 / core}


def rows_at(a, b, xi, eta):
    """Strains at a point of an a x b element, as rows over its 24 freedoms: stretch in x, y and slant (with 4 hidden modes), bending in x, y and twist, shear in x and y, and drilling."""
    stretch, bend, shear, drill = [[0.0] * 28 for _ in range(3)], [[0.0] * 24 for _ in range(3)], [[0.0] * 24 for _ in range(2)], [0.0] * 24
    for i in range(4):
        p, q = CORNERS[i]
        dx, dy, at = p * (1 + eta * q) / 2 / a, q * (1 + xi * p) / 2 / b, 6 * i
        stretch[0][at], stretch[1][at + 1], stretch[2][at], stretch[2][at + 1] = dx, dy, dy, dx
        bend[0][at + 4], bend[1][at + 3], bend[2][at + 4], bend[2][at + 3] = dx, -dy, dy, -dx
        drill[at], drill[at + 1], drill[at + 5] = dy / 2, -dx / 2, (1 + xi * p) * (1 + eta * q) / 4
        shear[0][at + 2], shear[0][at + 4] = p * (1 + eta * q) / 2 / a, (1 + eta * q) / 4            # tied along the two edges in x
        shear[1][at + 2], shear[1][at + 3] = q * (1 + xi * p) / 2 / b, -(1 + xi * p) / 4             # and in y
    stretch[0][24], stretch[1][27], stretch[2][25], stretch[2][26] = -4 * xi / a, -4 * eta / b, -4 * eta / b, -4 * xi / a
    return stretch, bend, shear, drill


def gather(K, rows, D, weight):
    """K += weight x rows' x D x rows"""
    n = len(rows[0])
    for i in range(len(rows)):
        for j in range(len(rows)):
            if D[i][j] != 0:
                factor, one, other = weight * D[i][j], rows[i], rows[j]
                for r in range(n):
                    if one[r] != 0:
                        by, line = factor * one[r], K[r]
                        for c in range(n):
                            line[c] += by * other[c]


def panel_stiffness(a, b, s):
    """24 x 24, in the element's own axes."""
    K, B = [[0.0] * 28 for _ in range(28)], [[0.0] * 24 for _ in range(24)]
    v = s["poisson"]
    plane = [[1, v, 0], [v, 1, 0], [0, 0, (1 - v) / 2]]
    stretch_D, bend_D = [[s["stretch"] * x for x in row] for row in plane], [[s["bend"] * x for x in row] for row in plane]
    soft = [[0.02 * s["stretch"] * (1 - v) / 2]]                # ties a node's turn about the panel's normal to the panel, softly
    for xi in (-GAUSS, GAUSS):
        for eta in (-GAUSS, GAUSS):
            stretch, bend, shear, drill = rows_at(a, b, xi, eta)
            gather(K, stretch, stretch_D, a * b / 4)
            gather(B, bend, bend_D, a * b / 4)
            gather(B, shear, [[s["shear"], 0], [0, s["shear"]]], a * b / 4)
            gather(B, [drill], soft, a * b / 4)
    for hidden in range(27, 23, -1):                            # the hidden modes are solved away
        pivot = K[hidden]
        for r in range(hidden):
            by = K[r][hidden] / pivot[hidden]
            for c in range(hidden):
                K[r][c] -= by * pivot[c]
    return [[K[r][c] + B[r][c] for c in range(24)] for r in range(24)]


def turned(K, axes):
    """A stiffness in space: `axes` are the element's own x, y, z as rows."""
    n = len(K)
    half = [[sum(K[r][3 * (c // 3) + k] * axes[k][c % 3] for k in range(3)) for c in range(n)] for r in range(n)]
    return [[sum(half[3 * (r // 3) + k][c] * axes[k][r % 3] for k in range(3)) for c in range(n)] for r in range(n)]


def beam_stiffness(long, s):
    """12 x 12, along its own x: s has young (kPa), area (m2), inertia and twist (m4)."""
    K = [[0.0] * 12 for _ in range(12)]
    EI, pull, twist = s["young"] * s["inertia"], s["young"] * s["area"] / long, s["young"] / 2.6 * s["twist"] / long
    for at, k in ((0, pull), (3, twist)):
        K[at][at], K[at + 6][at + 6], K[at][at + 6], K[at + 6][at] = k, k, -k, -k
    for shift, turn, sign in ((1, 5, 1), (2, 4, -1)):
        freedoms = [shift, turn, shift + 6, turn + 6]
        six = sign * 6 * EI / long ** 2
        k = [[12 * EI / long ** 3, six, -12 * EI / long ** 3, six], [six, 4 * EI / long, -six, 2 * EI / long],
             [-12 * EI / long ** 3, -six, 12 * EI / long ** 3, -six], [six, 2 * EI / long, -six, 4 * EI / long]]
        for r in range(4):
            for c in range(4):
                K[freedoms[r]][freedoms[c]] = k[r][c]
    return K


# ---- a whole structure

class Structure:
    def __init__(self):
        self.nodes, self.elements, self.springs = [], [], []
        self.shapes = {}                                        # stiffnesses already worked out, by size and direction

    def node(self, x, y, z):
        self.nodes.append([x, y, z])
        return len(self.nodes) - 1

    def panel(self, corners, axes, a, b, s, about):
        """A flat element: its four nodes, its own x, y and normal, its size, its section."""
        name = f"{a:.5f} {b:.5f} {s['skin']:.6f} {s['bend']:.3f} {s['shear']:.3f} " + " ".join(f"{v:.6f}" for axis in axes for v in axis)
        if name not in self.shapes:
            self.shapes[name] = turned(panel_stiffness(a, b, s), axes)
        self.elements.append({"kind": "panel", "at": corners, "K": self.shapes[name], "axes": axes, "a": a, "b": b, "s": s, "about": about})

    def beam(self, i, j, s, about, off=None):
        """A tube from node i to node j. off: it runs beside them, on rigid arms of this vector."""
        p, q = self.nodes[i], self.nodes[j]
        along = [q[k] - p[k] for k in range(3)]
        long = sqrt(sum(v * v for v in along))
        x = [v / long for v in along]
        y = cross([0, 0, 1], x) if abs(x[2]) < 0.9 else cross([1, 0, 0], x)
        size = sqrt(sum(v * v for v in y))
        y = [v / size for v in y]
        axes = [x, y, cross(x, y)]
        K = turned(beam_stiffness(long, s), axes)
        if off:                                                 # a turn t of the node shifts the beam's end by t x off
            x, y, z = off
            arm = [[0, z, -y], [-z, 0, x], [y, -x, 0]]
            for line in K:
                for start in (0, 6):
                    more = [sum(line[start + r] * arm[r][c] for r in range(3)) for c in range(3)]
                    for c in range(3):
                        line[start + 3 + c] += more[c]
            for start in (0, 6):
                for c in range(3):
                    add_scaled(K[start + 3 + c], 0, [sum(K[start + r][n] * arm[r][c] for r in range(3)) for n in range(12)], 1.0)
        self.elements.append({"kind": "beam", "at": [i, j], "K": K, "axes": axes, "a": long, "s": s, "about": about, "off": off})

    def spring(self, i, arm, j, other_arm, way, k, about, only="", tight=0.0):
        """Joins the point `arm` from node i with the point `other_arm` from node j (-1: the ground), along the direction `way`.

        Its pull is positive when the points move apart along `way`. only "pull": a rod; "press": a contact. tight: a rod's force before anything else pushes.
        """
        turn, other = cross(arm, way), cross(other_arm, way)
        freedoms, row = [6 * i + k for k in range(6)], [*[-v for v in way], *[-v for v in turn]]
        if j >= 0:
            freedoms.extend([6 * j + k for k in range(6)])
            row.extend(way)
            row.extend(other)
        keep = [n for n in range(len(row)) if abs(row[n]) > 1e-12]
        self.springs.append({"freedoms": [freedoms[n] for n in keep], "row": [row[n] for n in keep], "nodes": [i, j], "k": k, "about": about, "only": only, "tight": tight})
        return len(self.springs) - 1

    # ---- solving
    def number(self):
        """An order of the nodes that keeps neighbours close (Cuthill and McKee, turned round): the matrix stays narrow."""
        n = len(self.nodes)
        near = [{} for _ in range(n)]
        for group in [*[e["at"] for e in self.elements], *[[v for v in s["nodes"] if v >= 0] for s in self.springs]]:
            for i in group:
                for j in group:
                    if i != j:
                        near[i][f"n{j}"] = j
        near = [sorted(there.values(), key=lambda j: len(near[j])) for there in near]
        seen, order = [False] * n, []
        while len(order) < n:
            start = min([i for i in range(n) if not seen[i]], key=lambda i: len(near[i]))
            for _ in range(3):                                  # walk to the far end: a better place to begin
                reached, mark = [start], [False] * n
                mark[start] = True
                for i in reached:
                    for j in near[i]:
                        if not mark[j]:
                            mark[j] = True
                            reached.append(j)
                start = reached[-1]
            seen[start] = True
            row = [start]
            for i in row:
                for j in near[i]:
                    if not seen[j]:
                        seen[j] = True
                        row.append(j)
            order.extend(row)
        place = [0] * n
        for p in range(n):
            place[order[p]] = n - 1 - p
        return place

    def assemble(self):
        """The stiffness matrix by columns, each from its first number to the diagonal."""
        place = self.number()
        self.place, size = place, 6 * len(self.nodes)
        spots = [[6 * place[n] + k for n in e["at"] for k in range(6)] for e in self.elements]
        for s in self.springs:
            s["spots"] = [6 * place[f // 6] + f % 6 for f in s["freedoms"]]
        top = list(range(size))
        for spot in [*spots, *[s["spots"] for s in self.springs]]:
            low = min(spot)
            for v in spot:
                top[v] = min(top[v], low)
        self.top, self.columns = top, [[0.0] * (j - top[j] + 1) for j in range(size)]
        for e, spot in zip(self.elements, spots):
            K, m = e["K"], len(spot)
            for c in range(m):
                j = spot[c]
                column, first = self.columns[j], top[j]
                for r in range(m):
                    if spot[r] <= j:
                        column[spot[r] - first] += K[r][c]
        for n in range(len(self.nodes)):
            for k in (3, 4, 5):
                self.columns[6 * n + k][-1] += STEADY
        for s in self.springs:
            spot, row = s["spots"], s["row"]
            for c in range(len(spot)):
                j = spot[c]
                for r in range(len(spot)):
                    if spot[r] <= j:
                        self.columns[j][spot[r] - top[j]] += s["k"] * row[r] * row[c]

    def factor(self):
        """Splits the matrix into L D L', in place. A pivot that is not positive means that something is loose."""
        self.assemble()
        top, columns = self.top, self.columns
        turned_round = []
        for j in range(len(columns)):
            column, t = columns[j], top[j]
            for i in range(t + 1, j):
                start = max(top[i], t)
                if start < i:
                    column[i - t] -= dot(columns[i], start - top[i], column, start - t, i - start)
            pivot = column[j - t]
            for i in range(t, j):
                was = column[i - t]
                by = was * turned_round[i]
                pivot -= was * by
                column[i - t] = by
            if pivot <= 0:
                raise ValueError(f"the structure is loose: node {self.place.index(j // 6)}, freedom {j % 6}")
            column[j - t] = pivot
            turned_round.append(1 / pivot)
        self.turned_round = [sqrt(v) for v in turned_round]
        for number in range(len(self.springs)):
            self.springs[number]["number"] = number
        self.moody = [s for s in self.springs if s["only"]]     # the joints that can open
        for s in self.moody:
            s["first"], s["half"] = min(s["spots"]), self.forward(s["spots"], s["row"])

    def forward(self, spots, values):
        """Half of a solution: two of them, multiplied, give the shift of one load's point under the other."""
        first, y = min(spots), [0.0] * len(self.columns)
        for spot, value in zip(spots, values):
            y[spot] += value
        for j in range(first + 1, len(y)):
            t = max(self.top[j], first)
            if t < j:
                y[j] -= dot(self.columns[j], t - self.top[j], y, t, j - t)
        for j in range(first, len(y)):
            y[j] *= self.turned_round[j]
        return y

    def backward(self, half):
        x = [half[j] * self.turned_round[j] for j in range(len(half))]
        for j in range(len(x) - 1, 0, -1):
            t = self.top[j]
            if t < j and x[j] != 0:
                add_scaled(x, t, self.columns[j][:-1], -x[j])
        return x

    def solve(self, loads):
        """Shifts of every node under `loads`, a list of [node, six forces], and the pull of every spring."""
        n, spots, values = len(self.columns), [], []
        for node, forces in loads:
            for k in range(6):
                if forces[k] != 0:
                    spots.append(6 * self.place[node] + k)
                    values.append(forces[k])
        for s in self.springs:                                  # tight rods pull their two ends together
            if s["tight"] != 0:
                spots.extend(s["spots"])
                values.extend([-s["tight"] * v for v in s["row"]])
        half = self.forward(spots, values)
        moody = self.moody
        shift = [dot(s["half"], 0, half, 0, n) for s in moody]                          # how far each joint opens when all are closed
        side = [1 if s["only"] == "pull" else -1 for s in moody]
        forces, opened, before, rounds = [0.0] * len(moody), [*shift], [], 0             # what undoes the pull of each joint, and how far it opens by now
        while True:
            pulls = [s["tight"] + s["k"] * v for s, v in zip(moody, opened)]
            open_ones = [i for i in range(len(moody)) if side[i] * pulls[i] < -1e-8]
            if rounds > 0 and open_ones == before:
                break
            rounds += 1
            if rounds > 100:
                raise ValueError("the joints do not settle")
            # Where the house would come to rest if just these joints stayed open. On the way there others open or close, so go only as far as the energy falls.
            step, way = [-v for v in forces], [0.0] * len(moody)
            for i, force in zip(open_ones, self.undo(open_ones, shift)):
                step[i] += force
            for i in range(len(moody)):
                if step[i] != 0:
                    add_scaled(way, 0, self.influence(i), step[i])
            far = 1.0
            if self.slope(1.0, side, forces, step, opened, way) > 1e-12:
                low, far = 0.0, 1.0
                for _ in range(40):
                    middle = (low + far) / 2
                    if self.slope(middle, side, forces, step, opened, way) > 0:
                        far = middle
                    else:
                        low = middle
            add_scaled(forces, 0, step, far)
            add_scaled(opened, 0, way, far)
            before = open_ones if far == 1.0 else [-1]
        for i in range(len(moody)):
            if forces[i] != 0:
                add_scaled(half, 0, moody[i]["half"], forces[i])
        x = self.backward(half)
        shifts = [[x[6 * self.place[i] + k] for k in range(6)] for i in range(len(self.nodes))]
        pulls = [s["tight"] + s["k"] * sum(r * x[spot] for r, spot in zip(s["row"], s["spots"])) for s in self.springs]
        for i in open_ones:
            pulls[moody[i]["number"]] = 0.0
        return {"shifts": shifts, "pulls": pulls, "open": len(open_ones), "rounds": rounds}

    def slope(self, far, side, forces, step, opened, way):
        """How fast the energy changes a part `far` of the way along a step: below zero, going on still pays."""
        out = 0.0
        for i in range(len(side)):
            s = self.moody[i]
            pull = s["tight"] + s["k"] * (opened[i] + far * way[i])
            out += (forces[i] + far * step[i] - (pull if side[i] * pull < 0 else 0.0)) * way[i]
        return out

    def influence(self, j):
        """How far every joint that can open does so when a unit force spreads joint j. Worked out once; between two joints it is the same both ways."""
        s, n = self.moody[j], len(self.columns)
        if "influence" not in s:
            out = []
            for other in self.moody:
                if "influence" in other:
                    out.append(other["influence"][j])
                else:
                    start = max(s["first"], other["first"])
                    out.append(dot(other["half"], start, s["half"], start, n - start))
            s["influence"] = out
        return s["influence"]

    def undo(self, open_ones, shift):
        """The forces that cancel the pull of the joints that are open: an open joint's own spring has to carry nothing."""
        m, moody, L, y = len(open_ones), self.moody, [], []
        for r in range(m):                                      # Cholesky; the matrix is symmetric, and positive as long as something else holds every part
            i, line, row = open_ones[r], self.influence(open_ones[r]), []
            for c in range(r):
                row.append((-line[open_ones[c]] - dot(row, 0, L[c], 0, c)) / L[c][c])
            left = 1 / moody[i]["k"] - line[i] - dot(row, 0, row, 0, r)
            if left <= 1e-14:
                raise ValueError(f"nothing holds this any more: {moody[i]['about']}")
            row.append(sqrt(left))
            L.append(row)
            y.append((shift[i] + moody[i]["tight"] / moody[i]["k"] - dot(row, 0, y, 0, r)) / row[r])
        for r in range(m - 1, -1, -1):
            y[r] /= L[r][r]
            if r > 0:
                add_scaled(y, 0, L[r][:-1], -y[r])
        return y

    # ---- what the answer means
    def own(self, e, shifts):
        """The shifts of an element's nodes, or of a beam's ends beside them, in its own axes."""
        out = []
        for n in e["at"]:
            shift, turn = shifts[n][:3], shifts[n][3:]
            if e["kind"] == "beam" and e["off"]:
                shift = [a + b for a, b in zip(shift, cross(turn, e["off"]))]
            for vector in (shift, turn):
                for axis in e["axes"]:
                    out.append(sum(axis[k] * vector[k] for k in range(3)))
        return out

    def panel_forces(self, e, shifts):
        """In the middle of an element, a metre wide: pull and slant [x, y, xy] kN, bending [x, y, xy] kNm, shear [x, y] kN."""
        u, s = self.own(e, shifts), e["s"]
        stretch, bend, shear, _ = rows_at(e["a"], e["b"], 0.0, 0.0)
        strain = [[sum(row[n] * u[n] for n in range(24)) for row in rows] for rows in (stretch, bend, shear)]
        v = s["poisson"]
        plane = lambda D, x: [D * (x[0] + v * x[1]), D * (v * x[0] + x[1]), D * (1 - v) / 2 * x[2]]
        return plane(s["stretch"], strain[0]), plane(s["bend"], strain[1]), [s["shear"] * x for x in strain[2]]

    def skin_stress(self, e, shifts):
        """MPa in the two skins: for each the strongest pressure (positive) and von Mises; and kPa of shear in the core."""
        pull, moment, shear = self.panel_forces(e, shifts)
        s, out = e["s"], []
        for side in (1, -1):
            x, y, xy = [(pull[k] / (2 * s["skin"]) + side * moment[k] / (s["skin"] * s["d"])) / 1e3 for k in range(3)]
            middle, radius = (x + y) / 2, sqrt(((x - y) / 2) ** 2 + xy ** 2)
            out.append([max(0.0, radius - middle), sqrt(x * x - x * y + y * y + 3 * xy * xy)])
        return out, sqrt(shear[0] ** 2 + shear[1] ** 2) / s["d"]

    def beam_forces(self, e, shifts):
        """A tube's pull (kN), its shear in both directions (kN), and the bending moment at both ends (kNm), both directions together."""
        u = self.own(e, shifts)
        f = [sum(k * v for k, v in zip(row, u)) for row in beam_stiffness(e["a"], e["s"])]
        return {"pull": f[6], "shears": [f[7], f[8]], "moments": [sqrt(f[4] ** 2 + f[5] ** 2), sqrt(f[10] ** 2 + f[11] ** 2)]}
