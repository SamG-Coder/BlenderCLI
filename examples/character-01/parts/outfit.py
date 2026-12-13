# SPDX-License-Identifier: GPL-2.0-or-later
"""Pattern-cut work jacket. Surface coordinates also drive seams and hardware."""

from math import pi

import numpy as np
from bl_shape.geometry import profile
from bl_shape.head import fade
from bl_shape.head import gauss as g

from .geometry import TURN, V, arr, col, cs, edge, ell, grid, lin, mat, sn, unit, xyz


class Trim:
    """Share a single set of materials for seams, panels and hardware."""

    def __init__(self):
        self.petrol = mat("Canvas • petrol", "1b3136", 0.77, grain=0.42, scale=920, tint=0.37, sheen=0.14)
        self.facings = mat(
            "Canvas • dyed facing", "192e33", 0.76, grain=0.37, scale=840, tint=0.33, sheen=0.12
        )
        self.piping = mat("Canvas • abrasion", "536565", 0.73, grain=0.24, scale=860, tint=0.48, sheen=0.21)
        self.cotton = mat("Thread • tea stain", "ae9472", 0.75, grain=0.11, sheen=0.12)
        self.tab = mat("Woven tab • ochre", "ac7843", 0.71, grain=0.24, tint=0.21)
        self.brass = mat("Copper • burnished", "b88253", 0.34, 0.71, grain=0.06, tint=0.26)
        self.stud = mat("Copper • oxide", "815335", 0.4, 0.63, grain=0.08, tint=0.33)

    def panel(self, n, P, m, off=(0, -0.7, 0), thread=None, thickness=1.7, edgemat=None, hem=2):
        ob = grid(n, P, m, False, False, solid=thickness)
        edge(n + " • roll", contours(P, off), edgemat or self.piping, 0.83, True)
        dashed(
            n + " • topstitch",
            contours(P, arr(off) * 2.45, hem),
            thread or self.cotton,
            0.41,
            3.35,
            2.0,
            True,
        )
        return ob

    def snap(self, n, pos, normal, R=6.7):
        normal = unit(arr(normal, dtype=float))
        M = V(normal).to_track_quat("Z", "Y").to_matrix()
        ell(n + " • base", pos + normal * 0.78, [R * 1.08, R * 1.08, 2.35], self.stud, N=24, Q=10, M=M)
        ell(n + " • head", pos + normal * 2.22, [R * 0.88, R * 0.88, 1.96], self.brass, N=24, Q=10, M=M)
        a = lin(0, 2 * pi, 32, endpoint=False)
        edge(
            n + " • embossed rim",
            pos + xyz(cs(a) * R * 0.78, sn(a) * R * 0.78, 3.26) @ arr(M).T,
            self.stud,
            0.44,
            True,
        )


def spow(x, p):
    return np.sign(x) * abs(x) ** p


def waves(a, z):
    return (
        0.58 * sn(0.093 * z + 3 * a) * sn(0.019 * z + 17 * a)
        + 0.25 * sn(0.14 * z - 21 * a)
        + 0.15 * sn(0.27 * z + 7 * a)
        + 0.12 * sn(0.21 * z - 27 * a)
    )


def folds(a, z, rings):
    f = 0
    for i, params in enumerate(rings):
        height, depth, width, skew, centre, reach = params
        d = a - centre
        S = (z - height - skew * sn(d) - 5.1 * sn(3 * a + 2.2 * i) - 1.87 * sn(6 * a + i * 3.7)) / width
        f += (
            depth
            * (g(S) - 0.74 * g((S + 1.33) * 1.18) + 0.17 * g((S + 2.9) * 1.64))
            * np.exp((cs(d) - 1) / reach**2)
        )
    return f


def shell(keys, a, z, power=1, dr=0):
    x, y, w, d = np.moveaxis(profile(keys, z), -1, 0)
    return xyz(x + (w + dr) * spow(sn(a), power), y - (d + dr) * spow(cs(a), power), z)


def lattice(A, B):
    return np.meshgrid(lin(0, 1, A), lin(0, 1, B))


def dashed(n, path, m, r=0.43, length=3.4, gap=2.1, loop=False):
    a = arr(path)
    if loop:
        a = np.vstack((a, a[0]))
    dist = np.r_[0, np.cumsum(np.linalg.norm(np.diff(a, axis=0), axis=1))]
    k = max(1, int(dist[-1] / (length + gap)))
    t = lin(0, dist[-1], k, endpoint=False)
    samples = np.stack([np.interp(np.column_stack((t, t + length)), dist, q) for q in a.T], -1)
    return edge(n, list(samples), m, r)


def contours(s, offset=(0, 0, 0), a=0):
    i = a
    j = -1 - a
    return np.concatenate([s[i, i:j], s[i:j, j], s[j, j:i:-1], s[j:i:-1, i]]) + arr(offset)


def ribtee(a, z):
    prof = [
        [976, 0, -2, 154, 106],
        [1030, 0, -4, 163, 115],
        [1092, 0, -5, 151, 104],
        [1220, 0, -5, 164, 111],
        [1335, 0, -8, 192, 124],
        [1390, 0, -6, 197, 118],
        [1450, 0, -6, 176, 109],
        [1483, 0, -6, 142, 96],
        [1519, 0, -10, 75, 77],
        [1531, 0, -11, 53, 64],
    ]
    f = folds(
        a,
        z,
        [
            (1001, 8, 9, -15, 0.15, 0.76),
            (1030, 6, 7, 17, -0.22, 0.71),
            (1055, 4, 9, 30, -0.62, 0.59),
            (1132, 3, 21, 43, 0.16, 1.1),
            (1309, 3, 18, -8, 0, 0.67),
        ],
    )
    f += waves(a, z) * 1.44 + sn(a * 215) * 0.31
    return shell(prof, a, z, 0.9, f)


blocks = [
    [951, 0, 0, 185, 130],
    [992, 0, -1, 186, 131],
    [1024, 0, -2, 190, 139],
    [1084, 0, -4, 181, 136],
    [1144, 0, -1, 179, 131],
    [1233, 0, 0, 198, 135],
    [1305, 0, 0, 210, 149],
    [1384, 0, -2, 216, 150],
    [1437, 0, -3, 215, 136],
    [1468, 0, -3, 192, 119],
    [1499, 0, -3, 133, 100],
    [1520, 0, -2, 78, 83],
    [1548, 0, -9, 76, 79],
]


def facingX(z, s):
    return 40 + 2.44 * s + 1.72 * sn(z * 0.043 + s) + 17 * fade(1371, 1488, z) + 3.9 * fade(1012, 951, z)


def jacket(a, z, offset=0):
    heave = fade(992, 1023, z) * fade(1514, 1434, z)
    dr = (
        2.21 * waves(a, z) + 1.91 * sn(12 * a + sn(z * 0.024)) + 1.11 * sn(22 * a + 1.1 * sn(z * 0.051))
    ) * heave
    dr += (
        folds(
            a,
            z,
            [
                (1021, 6, 8, 15, 0.49, 0.68),
                (1033, 8, 12, -27, -1.24, 0.44),
                (1049, 6, 16, 64, 0.91, 0.43),
                (1068, 5, 9, 33, -0.76, 0.63),
                (1094, 3.8, 10, 26, 1.15, 0.77),
                (1145, 3.91, 17, -71, -1.01, 0.71),
                (1192, 5.42, 11, 42, 0.44, 0.59),
                (1226, 5.33, 12, -38, -0.76, 0.58),
                (1264, 6.10, 24, -46, 1.49, 0.56),
                (1290, 6.31, 22, 47, -1.38, 0.55),
                (1364, 4.2, 16, 78, 1.29, 0.44),
                (1393, 3.2, 26, -76, -1.27, 0.53),
                (1061, 7, 11, -32, 2.9, 0.66),
                (1086, 8, 19, 35, -2.69, 0.81),
                (1119, 5, 12, -35, 3.06, 0.65),
                (1264, 4.41, 20, -49, -2.52, 0.45),
                (1335, 5, 22, 56, 2.59, 0.64),
            ],
        )
        * heave
    )
    dr += offset + 1.57 * fade(1050, 996, z)
    P = shell(blocks, a, z, 0.875, dr)
    P[..., 2] += 2.22 * cs(4 * a + 0.6) + 1.31 * sn(5 * a) - 4 * cs(a)
    return P


def openangle(z, s):
    hw = profile(blocks, z)[..., 2]
    return np.arcsin(np.clip((facingX(z, s) / hw) ** (1 / 0.875), 0, 1))


def opening(s, z, offset=0, da=0):
    return jacket(s * (openangle(z, s) + da), z, offset)


def jxz(x, z, d=3):
    hw = profile(blocks, z)[..., 2]
    return jacket(np.arcsin(spow(np.clip(x / hw, -0.999, 0.999), 1 / 0.875)), z, d)


def build(trim):
    petrol, facings, piping = trim.petrol, trim.facings, trim.piping
    cotton, brass = trim.cotton, trim.brass
    col("05  /  Ribbed undershirt", TURN)
    tee = mat("Cotton • unbleached", "d3bfa5", 0.79, grain=0.28, scale=1294, tint=0.16, sheen=0.19)
    rib = mat("Cotton • rib", "c7b498", 0.72, grain=0.38, scale=920, tint=0.23, sheen=0.23)
    zipbase = mat("Binding • dark", "211f1c", 0.69, grain=0.2)
    slit = mat("Seam • cast shadow", "10171a", 0.75)
    a = lin(-pi, pi, 546, endpoint=False)[None, :]
    t = lin(0, 1, 150)[:, None]
    top = 1517 - 26 * cs(a)
    T = ribtee(a, 981 + (top - 981) * t)
    f = fade(0.855, 1, t)
    T = T * (1 - f[..., None]) + xyz(58 * sn(a), -11 - 68 * cs(a), 981 + (top - 981) * t) * f[..., None]
    grid("Jersey • rib knit", T, tee, cap=False, solid=1.92)
    R = T[-7:].copy()
    R[..., 0] += sn(a) * 2.13
    R[..., 1] -= cs(a) * 2.13
    grid("Crew neck rib", R, rib, cap=False, solid=2.2)
    for n, i in [("Neck tape", 0), ("Neck binding", -1)]:
        edge(n, R[i], tee, 1.24, True)
    edge("Jersey hem", T[0], rib, 2.5, True)
    col("06  /  Petrol jacket • shell", TURN)
    # A continuous open centre-front jacket with a high rear stand.
    a, t = lattice(176, 146)
    z = 951 + (1484 - 951) * t + 58 * t**5 * sn(pi * a) ** 0.81
    A = openangle(z, 1)
    a = A + (2 * pi - A - openangle(z, -1)) * a
    J = jacket(a, z)
    grid("Jacket • cut fronts and back", J, petrol, False, False, solid=3.18)
    edge("Neckline • rolled edge", J[-1], facings, 2.34)
    # Waistband has top and bottom rows of worn stitching.
    W = J[:12].copy()
    W[..., :2] *= 1.022
    grid("Waistband", W, facings, False, False, solid=2.6)
    for i in (0, -1):
        edge("Waistband • binding", W[i], piping, 1.04)
        hem = W[1 if i == 0 else -2].copy()
        hem[:, :2] *= 1.008
        dashed("Waistband • seam", hem, cotton)
    # Double roll collar: inner stand, return and fold over the yoke.
    t, v = lattice(135, 19)
    theta = 0.704 + (2 * pi - 1.408) * t
    f = abs(theta - pi) / pi
    tip = fade(0.49, 0.782, f)
    q = fade(0.43, 0.775, f)
    P0 = xyz(82 * sn(theta), -12 - 83 * cs(theta), 1550 - 54 * q)
    P1 = xyz(97 * sn(theta), -18 - 114 * cs(theta), 1568 - 50 * q)
    P2 = xyz(129 * sn(theta), -12 - 136 * cs(theta), 1529 - 37 * q)
    P3 = xyz(
        139 * sn(theta) + np.sign(sn(theta)) * 29 * tip,
        -9 - 143 * cs(theta) - 25 * tip,
        1499 - 23 * tip + 10 * cs(4 * theta),
    )
    P3[..., 2] -= 9 * tip
    v = v[..., None]
    C = (1 - v) ** 3 * P0 + 3 * v * (1 - v) ** 2 * P1 + 3 * v * v * (1 - v) * P2 + v**3 * P3
    C[..., 2] += 1.34 * sn(theta * 13) * v[..., 0]
    grid("Collar • folded leaves", C, facings, False, False, solid=4.1)
    edge("Collar • rolled perimeter", contours(C), piping, 1.92, True)
    dashed("Collar • fell seam", contours(C, [0, -1.55, 1.94], 1), cotton, 0.49, 3.72, 2.13, True)
    stand = np.stack([P0[0] - [0, 0, 29], P0[0] - [0, 0, 16], P0[0]])
    grid("Collar • stand", stand, petrol, False, False, solid=3.6)
    for s in (-1, 1):
        # Curved yoke, pocket and opening panels.
        a, b = lattice(37, 40)
        x = s * (72 + 112 * a)
        top = 1387 + 3 * sn(a * pi)
        z = top - (125 - 12 * fade(0.82, 1, a) - 10 * fade(0.15, 0, a)) * b
        pad = 5 + 5.2 * sn(a * pi) * sn(b * pi) + 1.83 * sn(a * 5 * pi) * sn(b * pi)
        P = jxz(x, z, pad)
        trim.panel("Chest pocket " + str(s), P, petrol)
        a, b = lattice(43, 17)
        x = s * (68 + 120 * a)
        z = 1394 + 3 * sn(a * pi) - (30 + 16 * (1 - abs(2 * a - 1))) * b
        flap = jxz(x, z, 9.74 + 4.7 * b + 1.42 * sn(a * pi))
        trim.panel("Pointed flap " + str(s), flap, facings, thickness=2.68)
        trim.snap("Chest snap " + str(s), flap[11, 21], [s * 0.54, -1, 0], 7.58)
        Y = lin(0.26, 1.56, 98)
        H = 1421 + 4.76 * sn(4.7 * Y) - 13 * g((Y - 0.564) / 0.086) + 5.7 * g((Y - 0.934) / 0.23)
        yoke = jacket(s * Y, H, 3)
        edge("Yoke • front " + str(s), yoke, piping, 1.23)
        for d in [-4, 4]:
            dashed("Yoke • double lock stitch", jacket(s * Y, H + d, 2.87), cotton, 0.38)
        a, b = lattice(9, 37)
        x = s * (116 + 39 * b + 20 * a)
        z = 1188 - 127 * b - 6 * a
        lower = jxz(x, z, 6 + 2 * sn(pi * a))
        trim.panel("Hand pocket welt " + str(s), lower, facings, thickness=2.13, hem=1)
        edge(
            "Hand pocket slit " + str(s), jxz(s * (114 + 39 * b[:, 0]), 1188 - 127 * b[:, 0], 4.15), slit, 2.0
        )
        py = lin(996, 1209, 64)
        px = 80 + 45 * fade(1123, 1212, py) + 50 * fade(1193, 1220, py)
        edge("Pocket surround", jxz(px * s, py, 2.41), facings, 0.93)
        dashed("Pocket tape", jxz((px + 3) * s, py, 2.96), cotton, 0.41)
        A = lin(0, 1, 66)
        z = 993 + A * 449
        sideangle = s * (1.22 + 0.046 * sn(A * 6.9))
        edge("Side seam", jacket(sideangle, z, 2.5), facings, 1.42)
        dashed("Side seam stitching", jacket(sideangle + s * 0.019, z, 2.83), cotton, 0.41)
        # Zipper tape, brass teeth and upper fastening.
        t, z = lattice(9, 164)
        z = 951 + 533 * z
        Z = opening(s, z, 3.7, t * 0.111)
        grid("Front placket " + str(s), Z, facings, False, False, solid=2.31)
        edge("Placket seam", Z[:, -1], piping, 0.93)
        dashed("Placket thread", Z[:, -2] + [0, -1.38, 0], cotton, 0.48)
        Z0 = Z[:, 0].copy()
        edge("Zip binding " + str(s), Z0, zipbase, 3.81)
        pieces = []
        for point in opening(s, lin(959, 1479, 121) + 1.86 * s, 7.2):
            pieces.append([point + [s * 2.85, 0, 0], point + [-s * 3.36, 0, 0]])
        edge("Individual brass teeth " + str(s), pieces, brass, 1.27)
        trim.snap("Hem snap " + str(s), opening(s, np.array(975), 4.8, 0.152), [s * 0.25, -1, 0], 6.5)
        if s < 0:
            pos = opening(s, np.array(969), 10.1)
            ell("Slider", pos, [6.72, 4.19, 9.64], brass)
            edge(
                "Pull tab",
                arr([[-3, 0, 1], [-4, -3, -18], [4, -3, -18], [3, 0, 1]]) + pos + [0, -4, 0],
                brass,
                1.55,
                True,
            )
    A = lin(1.42, 2 * pi - 1.42, 96)
    for d in (0, 4):
        edge(
            "Back yoke",
            jacket(A, 1413 + d + 12 * cs(A * 2), 2.74),
            piping if d == 0 else cotton,
            1.24 if d == 0 else 0.45,
        )
