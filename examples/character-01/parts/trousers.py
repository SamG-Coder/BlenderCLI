# SPDX-License-Identifier: GPL-2.0-or-later
"""Utility trousers. Join a pair of closed leg loops to a shared fly and seat."""

from math import pi

import numpy as np
from bl_shape.geometry import quads
from bl_shape.head import fade
from bl_shape.head import gauss as g

from .geometry import TURN, arr, col, cs, edge, grid, lin, mat, mesh, sn, xyz
from .outfit import contours, dashed, folds, lattice, shell, waves


def build(trim):
    col("09  /  Trousers", TURN)
    twill = mat("Utility twill • charcoal", "312e30", 0.78, grain=0.37, scale=1120, tint=0.38, sheen=0.14)
    bag = mat("Twill • pocket", "2e2a2c", 0.77, grain=0.34, scale=890, tint=0.48, sheen=0.14)
    pedge = mat("Twill • rolled edge", "494341", 0.82, grain=0.32, scale=710, tint=0.46, sheen=0.15)
    ply = mat("Thread • trousers", "706051", 0.72, grain=0.21)
    legkeys = [
        [119, 132, 1, 59, 79],
        [149, 132, 0, 59, 79],
        [175, 131, 0, 60, 75],
        [200, 131, 1, 57, 68],
        [236, 130, 5, 58, 66],
        [284, 129, 8, 59, 66],
        [341, 124, 11, 63, 73],
        [401, 119, 6, 65, 74],
        [471, 114, -5, 65, 69],
        [521, 110, -12, 67, 74],
        [565, 108, -9, 68, 79],
        [628, 102, -2, 76, 86],
        [705, 96, 0, 84, 95],
        [773, 91, 2, 88, 104],
        [810, 89, 2, 89, 112],
    ]

    def leg(s, a, z, ex=0):
        dis = folds(
            a + 0.07 * s,
            z + s * (7 * sn(0.019 * z + a * 1.1) + 6),
            [
                (150, 4, 7, 15, 0.11, 0.93),
                (173, 8, 9, -23, 1.15, 1.24),
                (202, 10, 11, 19, 0.16, 1.31),
                (232, 7, 12, -22, -0.61, 1.17),
                (260, 6, 12, 13, 0.19, 0.94),
                (291, 5, 11, -24, -0.65, 0.86),
                (348, 5, 11, 58, 0.55, 0.73),
                (421, 5, 11, 33, 1.21, 0.91),
                (447, 8, 12, -33, 0.68, 1.15),
                (477, 10, 12, 25, -0.77, 0.91),
                (501, 6, 14, 13, 0.16, 0.86),
                (559, 5, 15, 18, 1.05, 0.75),
                (589, 4, 14, 42, 0.19, 1.02),
                (648, 4, 18, -39, -0.84, 0.76),
                (689, 4, 18, 35, -0.45, 0.75),
                (737, 4, 14, 29, 0.22, 0.66),
                (764, 7, 11, -39, -0.6, 0.75),
                (790, 6, 15, -24, 0.36, 0.81),
                (182, 7, 11, 24, 2.95, 0.84),
                (208, 9, 11, -12, 2.64, 0.79),
                (253, 6, 19, 43, 2.93, 0.91),
                (383, 6, 22, 38, 2.51, 0.7),
                (438, 9, 13, -28, 2.81, 1.1),
                (472, 9, 12, 6, 3.01, 0.88),
                (490, 5, 9, -31, 3.21, 0.74),
                (528, 6, 12, -6, 3.11, 0.81),
                (589, 5, 12, 39, 2.61, 0.78),
                (671, 6, 22, 35, 2.88, 0.8),
                (764, 5, 15, 24, 3.19, 0.78),
            ],
        )
        dis += 2.1 * waves(a, z) + 1.87 * sn(7 * a + 1.9 * sn(z * 0.015)) + 1.14 * cs(17 * a + z * 0.007)
        dis *= fade(137, 177, z) * fade(814, 787, z)
        dis *= 1 - 0.94 * fade(709, 799, z) * fade(-0.27, -1, sn(a))
        P = shell(legkeys, a, z, 0.928 - 0.11 * fade(220, 134, z), 16 * np.tanh(dis / 17.2) + ex)
        P[..., 0] *= s
        # Cloth falls around the top quarter of each shoe.
        angle = (0.21 if s == 1 else -0.196) * fade(220, 153, z)
        x0 = P[..., 0] - 132 * s
        y0 = P[..., 1]
        P[..., 0] = 132 * s + x0 * cs(angle) - y0 * sn(angle) - (24 if s < 0 else 1.5) * fade(769, 164, z)
        P[..., 1] = x0 * sn(angle) + y0 * cs(angle)
        P[..., 1] += s * (13 + 13 * fade(600, 119, z))
        P[..., 2] += fade(220, 119, z) * (-8 * sn(a) + 5.9 * cs(a) + 2 * sn(4 * a)) + 1.2 * sn(a * 4) * fade(
            800, 705, z
        )
        P[..., 1] -= s * 13 * fade(690, 810, z)
        return P

    def seat(s, a, z, d=0):
        # a always travels from centre front to back.
        f = fade(810, 914, z) ** 0.62
        p = leg(s, 2 * a - pi / 2, np.array(z) * 0 + 810)
        opt = [
            [810, 0, 3, 177, 117],
            [857, 0, 5, 180, 122],
            [930, 0, 7, 179, 128],
            [976, 0, 1, 173, 118],
            [1024, 0, 0, 164, 112],
        ]
        P = shell(opt, a, z, 0.845, 0)
        P[..., 0] *= s
        flow = folds(
            a,
            z,
            [
                (845, 6, 12, -66, 0.26, 0.63),
                (883, 4, 15, 22, 0.64, 0.81),
                (907, 4, 15, -48, 0.82, 0.54),
                (942, 6, 13, 39, 1.18, 0.57),
                (833, 6, 15, -32, 2.93, 0.61),
                (865, 4, 17, 47, 2.89, 0.73),
                (898, 4, 15, -57, 3.09, 0.53),
            ],
        )
        w = fade(0, 0.33, sn(a))
        delta = (flow + waves(a, z) * 2.32) * f * w + d
        # Inseams converge at the saddle. Fanning opens into the hip.
        V = xyz(s * sn(a), -cs(a), np.zeros_like(a))
        Q = P * f[..., None] + p * (1 - f[..., None]) + V * delta[..., None]
        Q[..., 2] = z
        return Q

    A = lin(-pi / 2, 1.5 * pi, 113)[None, :]
    H = lin(119, 810, 203)[:, None]
    upper = lin(810, 1024, 71)[:, None]
    A2 = lin(0, pi, 113)[None, :]
    body = []
    polys = []
    last = None
    for s in [-1, 1]:
        V0 = leg(s, A, H)
        V1 = seat(s, A2, upper)
        P = np.concatenate([V0, V1[1:]], axis=0)
        ids = np.arange(P.shape[0] * P.shape[1]).reshape(P.shape[:2]) + len(body)
        ids[: len(H), -1] = ids[: len(H), 0]
        if last is not None:
            ids[len(H) - 1 :, 0] = last[len(H) - 1 :, 0]
            ids[len(H) - 1 :, -1] = last[len(H) - 1 :, -1]
        last = ids
        polys.extend(quads(ids)[:, ::s].tolist())
        body.extend(P.reshape(-1, 3).tolist())
        # Side seams descend from the waistband, into the pocket bellow and past the knee panels.
        Z = lin(120, 808, 228)
        SA = 1.56 + 0.11 * sn(Z * 0.012)
        for dx in [-0.047, 0.047]:
            dashed("Felled outseam", leg(s, SA + dx, Z, 1.38), ply, 0.39)
        edge("Felled side seam", leg(s, SA, Z, 1.22), pedge, 1.03)
        edge("Inside seam", leg(s, -pi / 2, Z, 1.03), bag, 1.12)
        for n, h, k in [("Knee top", 607, 29), ("Knee bottom", 503, 16), ("Shin", 402, 13)]:
            aa = lin(-1.5, 1.52, 87)
            height = h + k * (1 - cs(aa)) + 6 * sn(aa * 1.34 + s)
            edge(n, leg(s, aa, height, 1.27), pedge, 1.13)
            for offset in [-3.9, 3.9]:
                dashed(n + " • thread", leg(s, aa, height + offset, 1.14), ply, 0.39)
        edge("Leg hem", V0[0, :-1], pedge, 1.44, True)
        dashed("Hem tape", leg(s, A, 129, 1.42)[0], ply, 0.53, 3.22, 2, True)
        for n, a0 in [("Side", 1.55), ("Entry", 1.31)]:
            height = lin(827, 1008, 50)
            a0 = a0 - 0.47 * fade(843, 1007, height) if n == "Entry" else a0 - 0.21 * fade(825, 941, height)
            edge(n + " seam", seat(s, a0, height, 2.2), pedge, 1.18)
            dashed(n + " • stitch", seat(s, a0 + 0.031, height, 2.31), ply, 0.42)
        # Oversized thigh pocket with folded side gussets, inverted central pleat and two snaps.
        a, b = lattice(53, 57)
        A3 = 0.328 + 1.47 * a
        Z = 629 + 165 * b + 3 * sn(a * 4) - 6 * sn(a * pi) * (1 - b)
        volume = 5.5 + 8.4 * fade(0.0, 0.129, a) * fade(1, 0.877, a) * fade(0, 0.1, b)
        volume += 2.74 * sn(a * 6 * pi) * sn(pi * b) + 3.85 * g((a - 0.49) / 0.09)
        pocket = leg(s, A3, Z, volume)
        grid("Cargo gusset " + str(s), pocket, bag, False, False, solid=3.34)
        base = leg(s, A3, Z, 1)
        skirt = np.stack([contours(base), contours(pocket)])
        grid("Cargo bellow " + str(s), skirt, bag, cap=False, solid=1)
        edge("Pocket • roll", contours(pocket), pedge, 1.25, True)
        for i in [3, -4, 22, 29]:
            dashed("Pocket edge stitch", leg(s, A3[:, i], Z[:, i], volume[:, i] + 1.74), ply, 0.41)
        for i in [3, -4]:
            dashed("Cargo seam", leg(s, A3[i], Z[i], volume[i] + 1.89), ply, 0.43)
        t, v = lattice(53, 17)
        A4 = 0.283 + 1.581 * t
        Z4 = 802 - 49 * v - 6.51 * sn(t * pi) - 3.31 * sn(2 * pi * t)
        flap = leg(s, A4, Z4, 14 + 8 * v + 5 * sn(pi * t))
        grid("Cargo flap " + str(s), flap, bag, False, False, solid=3.71)
        edge("Flap edge", contours(flap), pedge, 1.33, True)
        dashed(
            "Flap • lock stitch",
            contours(leg(s, A4, Z4, 16 + 8 * v + 5 * sn(pi * t)), a=2),
            ply,
            0.47,
            3.5,
            1.9,
            True,
        )
        for i in [6, 46]:
            angle = A4[10, i]
            trim.snap("Cargo press stud", flap[10, i], [s * sn(angle), -cs(angle), 0], 6.2)
        # Rear patch pockets.
        a, b = lattice(36, 33)
        A5 = 2.09 + 0.836 * a
        Z5 = 839 + 106 * b + 8 * abs(2 * a - 1) - 7.1 * a
        pocket = seat(s, A5, Z5, 4.39 + 4.7 * sn(pi * b) * sn(pi * a))
        trim.panel("Back pocket " + str(s), pocket, bag, (0.5 * s, 1.51, 0), ply, 1.91, pedge)
    ids = arr(polys)
    ix, imap = np.unique(ids.ravel(), return_inverse=True)
    mesh("Trousers • both legs and seat", arr(body)[ix], imap.reshape(-1, 4), twill, sub=1)
    for dx in [0, 0.048, 0.147]:
        z = lin(819, 986, 49)
        ang = dx * fade(824, 876, z)
        edge("Fly seam", seat(1, ang, z, 2.21), pedge, 1.24 if dx < 0.1 else 0.89)
        if dx > 0.1:
            dashed("Fly thread", seat(1, ang + 0.018, z, 2.01), ply, 0.51)
    edge("Rear seam", seat(-1, np.pi, lin(820, 990, 43), 2.19), pedge, 1.27)
