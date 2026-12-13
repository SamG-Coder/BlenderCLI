# SPDX-License-Identifier: GPL-2.0-or-later
"""Garment sleeves, articulated folds and pressed cuffs."""

from math import pi

import numpy as np
from bl_shape.geometry import profile, quads
from bl_shape.head import fade

from .geometry import TURN, arr, col, cs, edge, grid, lin, mesh, sn
from .outfit import blocks, dashed, folds, jacket, lattice, shell, spow, waves


def build(trim):
    petrol, facings, piping = trim.petrol, trim.facings, trim.piping
    cotton, stud, tab = trim.cotton, trim.stud, trim.tab
    col("07  /  Sleeves", TURN)
    armkeys = [
        [907, 266, -50, 40, 47],
        [947, 269, -43, 44, 48],
        [967, 269, -37, 43, 46],
        [988, 269, -31, 47, 50],
        [1007, 268, -25, 45, 47],
        [1048, 267, -18, 51, 53],
        [1096, 261, -4, 54, 58],
        [1123, 257, 8, 55, 61],
        [1156, 254, 16, 57, 63],
        [1176, 250, 17, 55, 62],
        [1199, 249, 18, 55, 64],
        [1240, 242, 13, 62, 70],
        [1281, 234, 7, 64, 75],
        [1342, 221, 0, 66, 79],
        [1395, 209, -3, 68, 83],
        [1431, 200, -4, 60, 73],
        [1453, 195, -4, 49, 64],
        [1470, 185, -4, 41, 52],
        [1481, 178, -4, 26, 35],
        [1488, 168, -4, 9, 11],
        [1489, 163, -4, 2, 3],
    ]
    creases = [
        (968, 4, 6, 11, 0.19, 0.86),
        (988, 6, 9, -18, 1.16, 1.16),
        (1030, 5, 12, 13, 0.99, 0.68),
        (1056, 6, 8, -16, 0.42, 0.81),
        (1086, 6, 10, 22, 0.24, 0.74),
        (1105, 6, 7, -14, 1.25, 0.91),
        (1127, 8, 9, 24, -0.62, 0.85),
        (1145, 11, 8, 6, 0.52, 0.9),
        (1167, 10, 10, -20, 0.36, 1.11),
        (1189, 8, 10, -29, 0.17, 0.93),
        (1209, 7, 12, -14, -0.15, 0.81),
        (1231, 9, 13, -27, -0.27, 0.87),
        (1284, 6, 13, -47, 1.36, 0.73),
        (1320, 4, 18, 61, 0.1, 0.66),
        (1381, 4, 11, 28, 1.58, 0.61),
        (998, 4, 12, -19, 3.11, 0.85),
        (1038, 6, 11, -16, 2.67, 0.58),
        (1096, 7, 19, 18, 2.82, 0.71),
        (1163, 4, 24, -8, 3.01, 0.84),
        (1228, 5, 12, 22, 2.26, 0.76),
        (1252, 5, 12, 31, 2.57, 0.79),
        (1312, 6, 19, -30, 2.82, 0.68),
    ]

    def sleeve(s, a, z, offset=0):
        zoff = 4.5 * s
        rough = fade(949, 974, z) * fade(1481, 1412, z)
        ph = a + 0.24 * s + 0.03 * sn(z * 0.04)
        displace = folds(ph, z + zoff + 6 * s * sn(z * 0.031 + a), creases)
        displace += (
            1.9 * waves(a, z) + 1.33 * sn(a * 11 + 1.93 * sn(z * 0.016)) + 1.55 * sn(a * 6 + z * 0.017)
        )
        S = shell(armkeys, a, z, 0.94, rough * 14 * np.tanh(displace / 15.71) + offset)
        S[..., 0] *= s
        S[..., 2] += (-5.3 * sn(a) + 2.5 * cs(a)) * fade(1070, 940, z) + 0.71 * sn(3 * a + s) * rough
        S[..., 2] += 7 * s * fade(1132, 926, z)
        return S

    for s in [-1, 1]:
        a = lin(-pi, pi, 88, endpoint=False)[None, :]
        z = lin(909, 1489, 187)[:, None]
        SL = sleeve(s, a, z)
        ind = np.arange(SL.size // 3).reshape(SL.shape[:2])
        loop_faces = quads(ind, True).tolist() + [ind[-1].tolist()]
        mesh("Sleeve " + str(s), SL, loop_faces, petrol, flip=s < 0)
        CU = sleeve(s, a, lin(906, 952, 15)[:, None], 3.4)
        grid("Cuff " + str(s), CU, facings, cap=False, solid=3, flip=s < 0)
        for i in (0, -1):
            edge("Cuff • binding", CU[i], piping, 1.28, True)
        for i in (1, -2):
            dashed(
                "Cuff • tape",
                sleeve(s, a, np.array(910 if i == 1 else 948), 5.16)[0],
                cotton,
                0.43,
                3.43,
                2.21,
                True,
            )
        a, b = lattice(15, 11)
        tabP = sleeve(s, 0.84 + a * 1.27, 917 + b * 26, 6.31)
        trim.panel("Button strap " + str(s), tabP, facings, (1.3 * s, -0.31, 0), hem=1)
        trim.snap("Cuff stud " + str(s), tabP[5, 5], [s, -0.22, 0])
        z = lin(953, 1434, 163)
        for ang in [1.67, -1.54]:
            A = ang + 0.18 * sn(z * 0.009)
            edge("Sleeve seam", sleeve(s, A, z, 1.41), facings, 1.15)
            dashed("Sleeve • topstitch", sleeve(s, A + 0.061, z, 1.58), cotton, 0.44)
        if s == -1:
            a, b = lattice(24, 9)
            label = sleeve(s, 0.51 + a * 0.72, 1329 + b * 14 - 7 * a, 3.25)
            trim.panel("Ochre sleeve badge", label, tab, (-0.8, -0.6, 0), cotton, 1.26, stud, 1)

    # Track the intersection line of the sleeve head and the bodice. Slightly raised
    # piping follows the seam through both the front and back yokes.
    def sleeve_head(s):
        def distance(P):
            X, Y, Z = np.moveaxis(P, -1, 0)
            h = Z
            for _ in range(3):
                _, cy, w, d = np.moveaxis(profile(blocks, h), -1, 0)
                a = np.arctan2(spow(X / w, 1 / 0.875), spow((cy - Y) / d, 1 / 0.875))
                h = Z - 2.22 * cs(4 * a + 0.6) - 1.31 * sn(5 * a) + 4 * cs(a)
            V = jacket(a, h, 1.59)
            return sn(a) * (X - V[..., 0]) + cs(a) * (V[..., 1] - Y)

        H = lin(1241, 1487, 112)
        lines = []
        for side in [1, -1]:

            def sample(a, h):
                return sleeve(s, a if side == 1 else np.pi - a, h)

            lower = H * 0 - pi / 2
            upper = H * 0 + pi / 2
            use = (distance(sample(lower, H)) < 0) & (distance(sample(upper, H)) > 0)
            for _ in range(12):
                centre = 0.5 * (lower + upper)
                pos = distance(sample(centre, H)) > 0
                lower = np.where(pos, lower, centre)
                upper = np.where(pos, centre, upper)
            A = 0.5 * (lower + upper)
            seam = sample(A, H)[use]
            if len(seam) > 5:
                seam += arr([0.59 * s, -0.84 * side, 0.42])
                edge("Armscye • folded seam", seam, piping, 1.41, smooth=1)
                topstitch = sleeve(s, A + 0.058 if side == 1 else pi - A - 0.058, H, 1.37)
                dashed("Armscye • lock stitch", topstitch[use], cotton, 0.47)
                lines.append(seam)
        if len(lines) == 2:
            seam = np.stack([lines[0][-1], lines[1][-1]])
            edge("Armscye • top", seam, piping, 1.31)

    for sign in [-1, 1]:
        sleeve_head(sign)
