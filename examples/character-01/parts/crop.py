# SPDX-License-Identifier: GPL-2.0-or-later
"""Short clipped taper with a directional, swept and broken crown."""

from math import pi

import numpy as np
from bl_shape.head import fade
from bl_shape.head import gauss as g

from .geometry import HC, bez, col, cs, fiber, grid, lin, mat, rng, sn, u, unit


def build(surf, hairline):
    col("04  /  Scalp and swept crop")
    cut = mat("Clipped obsidian brown", "211b18", 0.68, grain=0.39, scale=480, tint=0.42, sheen=0.11)
    lock = mat("Crown • dark chocolate", "251b18", 0.46, sheen=0.13)
    lit = mat("Crown • sunlit tips", "4b3628", 0.49, sheen=0.12)
    dark = mat("Crown • lowlights", "140f0e", 0.54, sheen=0.06)

    def scalp(a, v):
        a = (a + pi) % (2 * pi) - pi
        low = hairline(a)
        z = low + (116 - low) * sn(v * pi / 2)
        pt = surf.evaluate(a, z)
        normal = unit((pt - [0, 5, 33]) / [72**2, 90**2, 83**2])
        roll = fade(1.31, 0.21, abs(a)) * g((v - 0.23) / 0.34)
        depth = 1.6 + fade(0.02, 0.44, v) * 6.2 + roll * 9 + 2.2 * sn(12 * a + 9 * v) * roll
        depth *= fade(0.002, 0.089, v)
        depth -= 2.4 * fade(0.047, 0.003, v)
        pt += normal * depth[..., None]
        return pt, normal

    A = lin(-pi, pi, 176, endpoint=False)[None, :]
    B = lin(0, 0.995, 71)[:, None]
    support, norm = scalp(A, B)
    grid("Scalp • taper undercoat", support + HC, cut, cap=False, solid=1.22)

    # Each real curve has its own length, radius and bent tangent.
    def groom(n, paths, radius, mix=(0.44, 0.42, 0.14)):
        rs = rng.uniform(0.72, 1.21, (len(paths), 1)) * radius
        rs = rs * (1 - lin(0, 1, paths.shape[1]) ** 2.55 * 0.989)
        f = rng.choice(3, len(paths), p=mix)
        for i, m in enumerate([dark, lock, lit]):
            fiber(n + " " + m.name, paths[f == i] + HC, rs[f == i], m)

    total = 41700
    a = rng.uniform(-pi, pi, total)
    v = rng.uniform(0.001, 0.934, total)

    # Evaluate the flow field on a reusable lattice.
    def sample(a, v):
        i = ((a + pi) % (2 * pi)) * 176 / (2 * pi)
        j = np.clip(v * 70 / 0.995, 0, 69.99)
        x, y = i.astype(int) % 176, j.astype(int)
        X = (x + 1) % 176
        t, w = (i % 1)[..., None], (j % 1)[..., None]

        def take(arr):
            return (arr[y, x] * (1 - t) + arr[y, X] * t) * (1 - w) + (
                arr[y + 1, x] * (1 - t) + arr[y + 1, X] * t
            ) * w

        return take(support), take(norm)

    t = lin(0, 1, 7)[None, :]
    fore = fade(1.51, 0.55, abs(a))
    da = (0.142 * np.sign(a) + 0.08 * sn(a * 13) + rng.normal(0, 0.032, total)) * (1 - fore) - fore * 0.17
    dv = (0.13 + fore * 0.22) * rng.uniform(0.62, 1.19, total)
    pa = a[:, None] + da[:, None] * t
    pv = v[:, None] + dv[:, None] * t
    pts, normals = sample(pa, pv)
    d = rng.uniform(1.6, 5.1, (total, 1)) * sn(t * 2.84) - 1.31 + fore[:, None] * 4.4 * sn(t * 2.89)
    pts += d[..., None] * normals + rng.normal(0, 0.29, pts.shape) * t[..., None]
    groom("Taper", pts, 0.096, (0.51, 0.42, 0.07))
    # Art-direct locks from a right side part, falling across forehead then sweeping back.
    clumps = []

    def curl(keys, width, depth, spin=0):
        t = lin(0, 1, 19)[:, None]
        p = bez(keys, t)
        d = unit(np.gradient(p, axis=0))
        widthdir = unit(np.cross(d, [0, -0.86, 0.52]))
        # Parallel transport avoids sudden flips on the crown.
        for j in range(1, len(p)):
            widthdir[j] = unit(np.cross(np.cross(d[j], widthdir[j - 1]), d[j]))
        normal = unit(np.cross(d, widthdir))
        e = sn(t * pi) ** 0.66 + 0.034
        count = max(58, int(width * 19))
        w = rng.uniform(0, 2 * pi, (count, 1)) + spin * t[:, 0]
        rr = rng.uniform(0.38, 1.13, (count, 1))
        u = (rr * cs(w) * width) * e[:, 0]
        v = (rr * sn(w) * depth) * e[:, 0]
        q = p + u[..., None] * widthdir + v[..., None] * normal
        q += rng.normal(0, 1.52, (count, 1, 3)) * t + rng.normal(0, 0.19, q.shape)
        clumps.append(q)

    for i in range(32):
        f = i / 31
        x = -49 + f * 103
        z = 64 - 10 * (2 * f - 1) ** 2 + u(-3, 3)
        y = -79 + 22 * (2 * f - 1) ** 2
        lift = u(26, 43) + 9 * sn(pi * f)
        k = -19 - 21 * sn(pi * f)
        if i > 28:
            k = 13
        curl(
            [
                [x, y + 5, z + 2],
                [x + k * 0.27, y - u(21, 31), z + 3],
                [x + k * 1.35, y - u(13, 28), z + lift + 6],
                [x + k * 0.33, y + u(8, 34), z + lift + 8],
            ],
            u(5, 11),
            u(7, 13),
            u(-1, 1),
        )
    for i in range(58):
        f = i / 57
        x = u(-59, 59)
        y = u(-54, 48)
        z = 106 - 0.0073 * x * x - 0.004 * y * y
        k = 1 if x > 0 else -1
        curl(
            [
                [x, y, z - 8],
                [x + k * 13, y - 21, z + u(18, 34)],
                [x - 16, y + 4, z + u(18, 32)],
                [x - k * 11, y + u(24, 52), z - 2],
            ],
            u(6, 14),
            u(6, 11),
            u(-1, 1),
        )
    for side in (-1, 1):
        for i in range(26):
            z = u(29, 83)
            y = u(-52, 39)
            x = side * (67 - 0.00245 * y * y - 0.21 * max(0, z - 46))
            curl(
                [
                    [x, y, z],
                    [x + side * u(6, 14), y - 11, z + 21],
                    [x + side * 11, y + 31, z + 32],
                    [x - side * 9, y + u(25, 58), z + 23],
                ],
                u(4, 9),
                u(4, 9),
            )
    # Shorter tufts on the surface give the silhouette a broken edge.
    for i in range(26):
        x = u(-47, 37)
        z = 65 + 4 * sn(x * 0.09) + u(-3, 3)
        y = -85 + 13 * (x / 53) ** 2
        curl(
            [
                [x + 12, y + 5, z + 3],
                [x + 1, y - u(19, 31), z - u(5, 11)],
                [x - u(11, 29), y - u(21, 31), z + u(16, 29)],
                [x - u(10, 37), y + 8, z + u(26, 48)],
            ],
            u(1, 5),
            u(2, 6),
            u(-1.7, 2),
        )
    groom("Quiff", np.concatenate(clumps), 0.113, (0.46, 0.44, 0.10))
    # Offset the transition from skin to undercoat with short broken hairs.
    T = rng.uniform(-pi, pi, 7600)
    low = hairline(T) + rng.uniform(-3.7, 4.6, len(T))
    p = surf.evaluate(T, low)
    q, n = sample(T + 0.045 * sn(T), rng.uniform(0.052, 0.142, len(T)))
    m = 0.5 * (p + q) + n * rng.uniform(0.35, 3.33, (len(T), 1))
    hair = np.stack([p - 0.4 * n, p * 0.3 + m * 0.7, m * 0.64 + q * 0.36, q + n * 1.6], axis=1)
    groom("Hairline", hair, 0.071, (0.51, 0.42, 0.07))
