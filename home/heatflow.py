"""Steady heat flow through the cross-section of a joint, in two dimensions.

A Section is painted from rectangles in millimetres; later ones cover earlier ones. INSIDE and OUTSIDE are air, and touch
the solids through a surface resistance. No heat passes the section's own edges, so it must reach far enough into the plain
panels on both sides. Method: finite volumes on a grid that is fine beside every material's edge, solved directly.
tests/test_heatflow.py checks it on a reference case of ISO 10211.
"""
from collections import namedtuple
from operator import mul

INSIDE, OUTSIDE = -1, -2
Flow = namedtuple("Flow", "heat coldest temperature")
# heat: W through one metre of the joint for one degree of difference.  coldest: the lowest temperature on an inside
# surface, 0 = outside air, 1 = inside air.  temperature(x, y): the same scale at any point of a solid, in mm.


def _lines(hard, first, largest, growth):
    """Grid lines through every hard line, `first` apart beside it and growing away from it."""
    out = [hard[0]]
    for a, b in zip(hard, hard[1:]):
        left, right, step = [a], [b], first
        while right[-1] - left[-1] > 2.2 * step:
            left.append(left[-1] + step)
            right.append(right[-1] - step)
            step = min(step * growth, largest)
        gap = right[-1] - left[-1]
        parts = max(1, round(gap / step)) if gap > 1e-9 else 0
        between = [left[-1] + gap * i / parts for i in range(1, parts)]
        out += sorted({*left[1:], *between, *right[1:]}) + [b]
    return out


def _solve(rows, right):
    """Solve a symmetric system given by its lower rows: rows[r] = (first column, values up to the diagonal). LDL^T."""
    pivots, factors = [], []
    for r, (lo, v) in enumerate(rows):
        for c in range(lo, r):
            lc, lv = factors[c]
            s = max(lo, lc)
            if s < c:
                v[c - lo] -= sum(map(mul, v[s - lo:c - lo], lv[s - lc:c - lc]))
        d = v[r - lo]
        for c in range(lo, r):
            g = v[c - lo]
            v[c - lo] = g / pivots[c]
            d -= g * v[c - lo]
        pivots.append(d)
        factors.append((lo, v))
    x = right[:]
    for r, (lo, v) in enumerate(factors):
        x[r] -= sum(map(mul, v[:r - lo], x[lo:r]))
    x = [a / d for a, d in zip(x, pivots)]
    for r in range(len(x) - 1, -1, -1):
        lo, v = factors[r]
        for c in range(lo, r):
            x[c] -= v[c - lo] * x[r]
    return x


class Section:
    def __init__(self, x0, x1, y0, y1, base=OUTSIDE):
        self.box = (x0, x1, y0, y1)
        self.rectangles = [(x0, x1, y0, y1, base)]

    def paint(self, x0, x1, y0, y1, conductivity):
        """Conductivity in W/mK, or INSIDE / OUTSIDE."""
        self.rectangles.append((min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), conductivity))
        return self

    def at(self, x, y):
        for x0, x1, y0, y1, k in reversed(self.rectangles):
            if x0 < x < x1 and y0 < y < y1:
                return k
        raise ValueError(f"nothing painted at {x}, {y}")

    def solve(self, inside_resistance, outside_resistance=0.04, first=0.5, largest=40, growth=1.9):
        x0, x1, y0, y1 = self.box
        X = _lines(sorted({v for r in self.rectangles for v in r[:2] if x0 <= v <= x1}), first, largest, growth)
        Y = _lines(sorted({v for r in self.rectangles for v in r[2:4] if y0 <= v <= y1}), first, largest, growth)
        nx, ny = len(X) - 1, len(Y) - 1
        k = [[self.at((X[i] + X[i + 1]) / 2, (Y[j] + Y[j + 1]) / 2) for j in range(ny)] for i in range(nx)]
        dx = [(b - a) / 1e3 for a, b in zip(X, X[1:])]
        dy = [(b - a) / 1e3 for a, b in zip(Y, Y[1:])]
        air = {INSIDE: (1.0, inside_resistance), OUTSIDE: (0.0, outside_resistance)}

        # number the solid cells along the shorter side, so that neighbours keep close numbers
        order = [(i, j) for j in range(ny) for i in range(nx)] if nx <= ny else [(i, j) for i in range(nx) for j in range(ny)]
        number = {c: n for n, c in enumerate(c for c in order if k[c[0]][c[1]] > 0)}

        def faces(i, j):
            """For each neighbour of a solid cell: the cell, the face's area and the resistance from the cell's middle to the face."""
            for p, q, area, half in ((i + 1, j, dy[j], dx[i]), (i - 1, j, dy[j], dx[i]), (i, j + 1, dx[i], dy[j]), (i, j - 1, dx[i], dy[j])):
                if 0 <= p < nx and 0 <= q < ny:
                    yield p, q, area, half / 2 / k[i][j]

        rows, right = [], []
        for (i, j), r in number.items():
            own, heat, links = 0.0, 0.0, {}
            for p, q, area, near in faces(i, j):
                if k[p][q] > 0:
                    far = (dx[p] if q == j else dy[q]) / 2 / k[p][q]
                    g = area / (near + far)
                    if number[p, q] < r:
                        links[number[p, q]] = -g
                else:
                    warmth, resistance = air[k[p][q]]
                    g = area / (near + resistance)
                    heat += g * warmth
                own += g
            lo = min(links, default=r)
            row = [0.0] * (r - lo + 1)
            for c, g in links.items():
                row[c - lo] = g
            row[-1] = own
            rows.append((lo, row))
            right.append(heat)
        T = _solve(rows, right)

        heat, coldest = 0.0, 1.0
        for (i, j), r in number.items():
            for p, q, area, near in faces(i, j):
                if k[p][q] == INSIDE:
                    flux = (1 - T[r]) / (near + inside_resistance)
                    heat += flux * area
                    coldest = min(coldest, 1 - flux * inside_resistance)

        def temperature(x, y):
            """At a point of a solid or on its surface: each touching cell carried to the point, the best conductor counting most."""
            total = weight = 0.0
            for (i, j), r in number.items():
                if X[i] - 1e-6 <= x <= X[i + 1] + 1e-6 and Y[j] - 1e-6 <= y <= Y[j + 1] + 1e-6:
                    t = T[r]
                    for p, q, area, near in faces(i, j):
                        if p == i and (Y[j + 1] if q > j else Y[j]) - 1e-6 <= y <= (Y[j + 1] if q > j else Y[j]) + 1e-6:
                            if k[p][q] > 0:
                                t += (T[number[p, q]] - t) * near / (near + dy[q] / 2 / k[p][q])
                            else:
                                warmth, resistance = air[k[p][q]]
                                t += (warmth - t) * near / (near + resistance)
                    total += k[i][j] * t
                    weight += k[i][j]
            return total / weight

        return Flow(heat, coldest, temperature)
