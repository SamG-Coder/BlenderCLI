# SPDX-License-Identifier: GPL-2.0-or-later
"""Lasts, quarter panels, toe seams, eyelets, lacing, stacked welts and lug soles."""

from math import pi

import numpy as np
from bl_shape.geometry import profile, quads
from bl_shape.head import fade
from bl_shape.head import gauss as g
from mathutils import Matrix

from .geometry import (
    TURN,
    V,
    arr,
    col,
    cs,
    edge,
    ell,
    grid,
    lin,
    mat,
    mesh,
    sn,
    unit,
    xyz,
)
from .outfit import contours, dashed, lattice, spow


def build(trim):
    col("10  /  Leather boots", TURN)
    leather = mat("Full grain • cognac", "6e442f", 0.48, grain=0.27, scale=803, tint=0.53, coat=0.13)
    toe = mat("Waxed leather", "5d3927", 0.43, grain=0.227, scale=910, tint=0.51, coat=0.17)
    quarter = mat("Quarter • pull-up leather", "674028", 0.5, grain=0.283, scale=903, tint=0.48)
    leatheredge = mat("Cut leather", "976544", 0.53, grain=0.142, tint=0.29)
    welt = mat("Leather welt", "664630", 0.61, grain=0.16, tint=0.31)
    rubber = mat("Rubber outsole", "2b2422", 0.74, grain=0.264, scale=692, tint=0.36)
    lug = mat("Heel and lugs", "211f1d", 0.8, grain=0.283, scale=781, tint=0.29)
    lace = mat("Laces • waxed cord", "33231b", 0.69, grain=0.29, scale=1344, tint=0.36)
    lt = mat("Boot stitching", "b68e66", 0.73)
    # Each row gives fore-aft position, width, top of vamp and lateral drift.
    last = [
        [-208, 1.6, 47.1, 1],
        [-206, 18, 58, 1],
        [-199, 39, 69, 1],
        [-188, 48, 74, 1],
        [-168, 56, 79, 1],
        [-143, 60, 81, 1],
        [-123, 60.5, 81.7, 1.74],
        [-109, 59.5, 83, 2.1],
        [-99, 58, 86, 2.6],
        [-87, 56, 92, 2.7],
        [-74, 53, 99, 2.8],
        [-63, 50, 109, 2.5],
        [-52, 48, 124, 1.9],
        [-45, 45, 147, 1.4],
        [-41, 44, 157, 1.3],
        [-37, 43, 167, 1.2],
        [-25, 43, 168, 1.1],
        [-10, 42, 168, 1],
        [11, 43, 168, 1],
        [35, 43, 168, 1],
        [48, 42, 167, 1],
        [52, 42, 159, 1],
        [56, 41, 134, 1],
        [60, 40.9, 124, 1],
        [63, 38, 102, 1],
        [68, 30, 87, 1],
        [71, 20, 58, 1],
        [72, 1, 42, 1],
    ]

    def bot(y):
        return 31 + 9 * fade(-149, -208, y) + 3 * fade(-77, -40, y)

    def bootquarter(y, a, pad=0):
        w, top, d = np.moveaxis(profile(last, y), -1, 0)
        b = bot(y) - 0.63
        # Slightly compressed leather at the crease where the foot bends.
        creases = (
            g((y + 116 + 4 * sn(a)) / 3.2)
            + 0.68 * g((y + 107 + 4 * sn(a)) / 2.9)
            + 0.46 * g((y + 128 - 6 * sn(a)) / 4.8)
        ) * fade(-0.24, 0.62, cs(a))
        top = top - 2.61 * creases
        h = 0.5 * (top - b)
        return xyz(d + (w + pad) * spow(sn(a), 0.755), y, b + h + (h + pad) * spow(cs(a), 0.55))

    def orient(s, p):
        M = arr(Matrix.Rotation((0.21 if s == 1 else -0.196), 3, "Z"))
        return arr(p) @ M.T + arr([132 * s - (24 if s < 0 else 1.5), -1 + 26 * s, 0])

    def shoe(s):
        def P(p):
            return orient(s, p)

        def Q(y, a, extra=0):
            return P(bootquarter(y, a, extra))

        def cyl(n, p, m, bevel):
            o = mesh(
                n,
                p,
                [
                    list(range(7, 3, -1)),
                    list(range(4)),
                    [1, 0, 4, 5],
                    [2, 1, 5, 6],
                    [3, 2, 6, 7],
                    [0, 3, 7, 4],
                ],
                m,
                smooth=False,
            )
            b = o.modifiers.new("Rounded tread", "BEVEL")
            b.width = bevel * 0.001
            b.segments = 2

        # Longitudinal surface orientation is +Y for the front caps and -Y for the back.
        A = lin(-pi, pi, 92, endpoint=False)[None, :]
        Y = lin(-208, 72, 181)[:, None]
        grid("Boot upper " + str(s), Q(Y, A), leather)
        a, t = lattice(71, 24)
        a = (a - 0.5) * 3.67
        y = -207.98 + t * (69.33 + 6.1 * cs(a))
        front = Q(y, a, 1.47)
        grid("Cap toe " + str(s), front, toe, False, False, solid=1.48)
        edge("Toe cap seam", front[-1], leatheredge, 1.14)
        for i in [-2, -3]:
            dashed("Cap stitching", Q(y[i], a[i], 2.26), lt, 0.44)
        # Pattern-cut heel counter and paired facings, following the actual boot surface.
        for side in [-1, 1]:
            t, v = lattice(47, 31)
            angle = side * (0.29 + 1.83 * v - 0.05 * sn(pi * t))
            yy = -99 + 143 * t + v * (23 + 5 * cs(v * 5)) * (1 - t)
            quarterP = Q(yy, angle, 2.03)
            grid("Boot quarter", quarterP, quarter, False, False, solid=2.19)
            edge("Quarter binding", contours(quarterP), leatheredge, 0.96, True)
            dashed("Quarter seam", contours(Q(yy, angle, 3.41), a=1), lt, 0.43, 2.8, 1.54, True)
            t, v = lattice(26, 30)
            angle = side * (1.18 + 1.19 * v)
            yy = 10 + 51 * t + 12 * (1 - t) * cs(v * pi)
            h = Q(yy, angle, 3.94)
            grid("Counter", h, toe, False, False, solid=1.74)
            edge("Counter roll", contours(h), welt, 1.31, True)
            dashed("Heel seam", contours(Q(yy, angle, 4.99), a=1), lt, 0.44, 3, 1.61, True)
        # A tapered tongue, six pairs of individual rolled brass eyelets and double laces.
        a, t = lattice(31, 51)
        yy = -104 + 74 * t
        theta = 0.95 * (a - 0.5)
        tongue = Q(yy, theta, 3.22)
        grid("Boot tongue", tongue, toe, False, False, solid=2.41)
        edge("Tongue binding", contours(tongue), welt, 1.04, True)
        eyes = {}
        for side in [-1, 1]:
            for k, fy in enumerate([-91, -78, -66, -55, -49, -44]):
                ang = side * (0.41 + 0.016 * k)
                point = Q(fy, ang, 6.58)
                a1 = unit(Q(fy, ang + 0.004, 6.58) - Q(fy, ang - 0.004, 6.58))
                b1 = unit(Q(fy + 0.18, ang, 6.58) - Q(fy - 0.18, ang, 6.58))
                n = unit(np.cross(a1, b1))
                b1 = unit(np.cross(n, a1))
                eyes[side, k] = point + n
                aa = lin(-pi, pi, 22, endpoint=False)[:, None]
                edge("Rolled eyelet", point + 4.36 * (a1 * sn(aa) + b1 * cs(aa)), trim.brass, 1.01, True)
                ell("Eyelet bore", point - n * 0.51, [3.56, 3.56, 0.74], lace, 16, 7, n_to_mat(n))
        for k in range(6):
            for side in [-1, 1] if k else [1]:
                A = eyes[side, max(0, k - 1)]
                B = eyes[-side, k]
                t = lin(0, 1, 15)[:, None]
                cord = (1 - t) * A + t * B + sn(t * pi) * arr([0, -(3.1 + k), 7.9 + side * 1.36])
                edge("Round lace", cord, lace, 1.91)

        # Sole shape, stitched storm welt and separate tread blocks.
        def midsole(y, a, dr, z):
            w, h, d = np.moveaxis(profile(last, y), -1, 0)
            return P(xyz(d + (w + dr) * sn(a), y, z + bot(y) - 31))

        a = lin(0, pi, 96)
        y = -68 - 140 * cs(a)
        w, h, d = np.moveaxis(profile(last, y), -1, 0)
        y0 = np.r_[y, y[-2:0:-1]]
        sides = np.r_[np.ones_like(y), -np.ones_like(y[-2:0:-1])]
        w = np.r_[w, w[-2:0:-1]]
        d = np.r_[d, d[-2:0:-1]]

        def sole(dr, z):
            x = (w + dr * fade(0, 37, w)) * sides + d
            y = y0 + dr * (fade(43, 72, y0) - fade(-174, -208, y0))
            return P(xyz(x, y, z + bot(y0) - 31))

        def sole_mesh(n, p, m):
            # A quad strip across the sole follows the arch, preserving its concavity.
            ids = np.arange(p.size // 3).reshape(p.shape[:2])
            count = p.shape[1]
            faces = quads(ids, True).tolist()
            for h in range(count // 2):
                row = list(dict.fromkeys([h, h + 1, (-h - 1) % count, (-h) % count]))
                faces.append(ids[0, row[::-1]].tolist())
                faces.append(ids[-1, row].tolist())
            return mesh(n, p, faces, m)

        stack = np.stack(
            [
                sole(dr, z)
                for dr, z in [(4.7, 12), (6.41, 13.1), (6.58, 16.2), (6.42, 24.2), (5.67, 27.4), (5.74, 29.6)]
            ]
        )
        sole_mesh("Rubber sole " + str(s), stack, rubber)
        stack = np.stack(
            [sole(dr, z) for dr, z in [(5.82, 27), (6.31, 28.6), (6.31, 32.2), (5.36, 34.1), (2, 35)]]
        )
        sole_mesh("Leather welt " + str(s), stack, welt)
        edge("Welt rand", sole(6.31, 29), leatheredge, 0.72, True)
        dashed("Goodyear stitch", sole(5.09, 34.2), lt, 0.51, 3, 1.42, True)
        # Inset chevrons with broad support at the heel and an open arch.
        for i, cy in enumerate([-196, -178, -160, -142, -124, -106, -88, -70, -52, 7, 25, 43, 60]):
            for side in [-1, 1]:

                def rc(v):
                    y = cy + v
                    w = profile(last, y)[0]
                    return side * (w + 4.55), y

                x0, y0_ = rc(-7.14)
                x1, y1 = rc(7.14)
                outline = [(x0, y0_), (x1, y1), (side * 2.21, y1 + 3.5), (side * 2.21, y0_ + 3.5)]
                if side == 1:
                    outline = outline[::-1]
                base = 1.31 * fade(-167, -201, cy)
                top = 19 + bot(cy) - 31
                xyz0 = P(arr([[x, y, z] for z in [base, top] for x, y in outline]))
                cyl("Lug " + str(i + 1) + " " + str(side), xyz0, lug, 1.33)

    def n_to_mat(n):
        return V(n).to_track_quat("Z", "Y").to_matrix()

    for s in [-1, 1]:
        shoe(s)
