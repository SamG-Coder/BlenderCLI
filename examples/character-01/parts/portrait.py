# SPDX-License-Identifier: GPL-2.0-or-later
"""A single connected facial surface, custom sculpt, pigmentation and grooming."""

import json
from math import pi, sin

import numpy as np
from bl_shape.geometry import fair
from bl_shape.head import Surface, contact, fade, recipe
from bl_shape.head import gauss as g
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

from . import accents, crop
from .geometry import (
    HC,
    V,
    arr,
    col,
    cs,
    edge,
    ell,
    fiber,
    grid,
    lin,
    mat,
    mesh,
    paint,
    rgba,
    rng,
    sn,
    u,
    unit,
    xyz,
)


def build():
    col("01  /  Face and neck")
    skin = mat(
        "Olive skin • pigmentation", "b47857", 0.515, grain=0.21, scale=869, tint=0.158, attr=True, sss=0.24
    )
    root = mat("Espresso roots", "1d1613", 0.56, sheen=0.08)
    brown = mat("Chestnut fibres", "291e19", 0.48, sheen=0.11)
    coal = mat("Beard • umber", "211915", 0.57, sheen=0.08)
    caramel = mat("Beard • ochre", "50362b", 0.52, sheen=0.07)
    shadow = mat("Mucosal shadow", "361a17", 0.68)
    rim = mat("Wet lid", "623527", 0.32, coat=0.21)
    p = recipe(
        shape={
            "skull_width": -0.21,
            "jaw_width": 0.49,
            "chin_depth": 0.48,
            "cheek_volume": 0.59,
            "brow": 0.86,
            "nose_projection": 0.51,
            "bridge_width": 0.29,
            "mouth_width": 0.92,
            "lip_volume": 0.19,
            "eye_spacing": -0.13,
            "eye_opening": -0.87,
            "ear_flare": 0.92,
            "asymmetry": 0.38,
        }
    )
    surf = Surface(p)
    verts, faces, regions = surf.build()
    verts *= 1000
    x, y, z = verts.T
    a = abs(x)

    def sculpt(xx, zz, w, h):
        return g((a - xx) / w) * g((z - zz) / h)

    front = fade(-22, -61, y)
    # Plane changes in the temple, glabella, infraorbital region and under the lower lip.
    dy = 2.6 * sculpt(54, -54, 14, 19) - 2.7 * sculpt(37, -23, 16, 11) - 1.65 * sculpt(5, 19, 8, 20)
    dy += 0.97 * sculpt(5 + 0.14 * (z - 20), 20, 1.8, 12) - 1.28 * sculpt(12, 17, 4.5, 12)
    dy += 0.92 * sculpt(21 - 0.49 * (z + 48), -56, 2.65, 14) - 1.18 * sculpt(27 - 0.48 * (z + 48), -55, 5, 15)
    dy += 0.8 * sculpt(23, -10.2 - 0.012 * (a - 28) ** 2, 19, 1.7)
    dy += 0.62 * sculpt(51, -4 - 0.32 * (a - 48), 9, 1.35) + 0.33 * sculpt(52, -2 - 0.15 * (a - 49), 8, 1)
    dy += 0.84 * sculpt(0, -78, 16, 3.8) - 1.65 * sculpt(17, -96, 18, 14)
    # Turn down the tip, sharpen the alar groove, and slightly offset the bridge.
    dy += 1.63 * sculpt(18, -43, 2.2, 5.7) - 2.63 * sculpt(1, -32, 8, 16)
    dy += 3.1 * sculpt(10.5, -46.7 + 0.16 * (a - 10), 4.2, 1.48)
    for i, (h, w) in enumerate([(31, 21), (39, 31), (46, 27), (54, 18)]):
        dy += 0.71 * sculpt(0, h - 0.002 * x * x + 0.44 * sn(x * 0.24 + i) + 0.22 * sn(x * 0.52), w, 1.37)
    # Keep the orbital socket and the globe on the same centre.
    orb = fade(12.45, 17.55, np.hypot((a - surf.eye_x) * 0.87, z))
    dy *= orb
    y += front * dy
    x += front * orb * (1.1 * sculpt(0, -37, 18, 20) - 0.58 * sculpt(0, 5, 13, 15))
    z += (
        front
        * orb
        * (-1.2 * sculpt(0, -41, 8, 8) - 0.44 * sculpt(30, -66, 12, 7) + 0.48 * sculpt(0, -68, 18, 12))
    )
    z -= 3.8 * fade(-84, -114, z) * fade(-20, -75, y)
    w = fade(66, 76, abs(x)) * fade(-69, -23, y)
    z -= 6 * w
    x += np.sign(x) * (y - 8) * 0.18 * w
    f = fade(-114, -182, z)
    x *= 1 + 0.18 * f + 0.062 * g((z + 125) / 38)
    y[:] = y * (1 + 0.27 * f) + 8 * f - 4.7 * sculpt(2, -143, 14, 13) * fade(-6, -35, y)
    z -= 42 * f**3
    # Fair the lower neck where the throat joins the clavicles.
    verts = fair(verts, faces, 0.65 * fade(-127, -163, z) * fade(-213, -181, z), passes=14)
    x, y, z = verts.T
    a = abs(x)
    front = fade(-22, -61, y)

    def beardmask(x, y, z):
        a = abs(x)
        # Following the beard from sideburn to the chin.
        line = -81 + 40 * fade(16, 60, a) + 10 * fade(52, 67, a)
        jaw = fade(line + 9, line - 7, z) * fade(20, 39, a)
        side = fade(56, 65, a) * fade(14, -11, z) * fade(-18, -31, y)
        goatee = fade(-78, -89, z) * fade(38, 21, a)
        soul = fade(15, 6, a) * fade(-69, -79, z) * fade(-88, -81, z)
        mo = (
            fade(-47 - 0.26 * a, -51 - 0.21 * a, z)
            * fade(-64 - 0.26 * a, -61 - 0.19 * a, z)
            * fade(38, 30, a)
        )
        mo *= 0.86 + 0.14 * fade(1, 5, a)
        chin = fade(-80, -108, z)
        fill = np.maximum.reduce([jaw, side, goatee, soul, mo, chin])
        bottom = -122 + 28 * fade(-97, -25, y) + 10 * fade(19, 60, a)
        return np.clip(
            fill * fade(0, -28, y) * fade(bottom - 1, bottom + 9, z) * fade(-11, -51, y - 0.20 * a), 0, 1
        )

    mask = beardmask(x, y, z)

    def linrgb(hex):
        return np.array(rgba(hex)[:3])

    C = np.tile(linrgb("9a684d"), (len(x), 1))

    def wash(c, w):
        w = np.clip(w, 0, 1)[:, None]
        C[:] = C * (1 - w) + linrgb(c) * w

    wash("a75b47", front * (0.36 * sculpt(45, -31, 20, 15) + 0.56 * sculpt(0, -41, 22, 11)))
    wash(
        "65402d",
        front * (sculpt(32, 2, 22, 16) * 0.82 + 0.58 * sculpt(11, 7, 9, 15) + 0.42 * sculpt(49, -57, 15, 24)),
    )
    wash("935136", fade(65, 84, a) * g((z + 23) / 25))
    wash("6b3f2e", front * sculpt(32, -7.2 - 0.006 * (a - 29) ** 2, 17, 1.7) * 0.61)
    wash("6f4435", front * sculpt(34, 6.9 - 0.021 * (a - 28) ** 2, 15, 1.61) * 0.79)
    wash("582f23", front * sculpt(33, 2.68 - 0.009 * (a - 31) ** 2, 14, 1.42) * 0.82)
    wash("6d4131", front * sculpt(50, -4 - 0.364 * (a - 51), 10, 1.1) * 0.65)
    wash("6a4434", front * sculpt(52, -2 + 0.117 * (a - 50), 8, 0.86) * 0.62)
    for i, (h, w) in enumerate([(30, 23), (39, 31), (45, 27), (53, 18)]):
        wash(
            "734531",
            front
            * sculpt(0, h - 0.002 * x * x + 0.44 * sn(x * 0.24 + i) + 0.22 * sn(x * 0.52), w, 1.36)
            * 0.46,
        )
    wash("5a3529", (sculpt(23, -10 - 0.008 * (a - 31) ** 2, 17, 1.44) + sculpt(7, 20, 2, 8)) * 0.42 * front)
    dz = z - contact(x, p) + 0.45 * sculpt(30, -66, 12, 7) - 0.49 * sculpt(0, -68, 18, 12)
    lip = (5.6 + g((a - 7) / 4) * 1.94) * fade(33, 11, a)
    wash("945044", front * fade(31, 27, a) * fade(lip + 1, lip - 1, dz) * fade(-lip - 2, -lip + 0.1, dz))
    wash("bf7562", front * sculpt(4, -70, 17, 2.7) * 0.73)
    wash("351311", front * fade(32, 29, a) * g(dz / 1.18))
    wash("2b120d", front * sculpt(10.5, -46.6 + 0.16 * (a - 10), 5, 1.96))
    wash("362922", 0.68 * mask)
    wash("452d22", front * sculpt(30, 10 + 0.052 * a - 0.004 * (a - 29) ** 2, 26, 4.1) * 0.88)
    wash("c47259", front * sculpt(19, -1.8, 3, 3))

    # Sculpt and pigment the hairline beneath the groom.
    def hairline(theta):
        return np.interp(
            abs(theta),
            [0, 0.31, 0.55, 0.76, 0.88, 1.04, 1.13, 1.19, 1.35, 1.63, 1.96, 2.21, 2.5, pi],
            [62, 66, 64, 56, 50, 40, 17, -10, 9, 12, 0, -29, -48, -51],
        ) + 2.1 * sn(8 * theta)

    theta = np.arctan2(x / 72, (3 - y) / 97)
    wash("392b25", fade(hairline(theta) - 1, hairline(theta) + 5, z) * fade(81, 70, a))
    ob = mesh("Head • cranial and facial planes", verts + HC, faces, skin, sub=1, center=HC)
    ob["base_parameters"] = json.dumps(p)
    for label, idx in regions.items():
        ob.vertex_groups.new(name=label).add(idx, 1, "REPLACE")
    paint(ob, C)
    bvh = BVHTree.FromPolygons(verts.tolist(), faces.tolist())

    def facial(x, z):
        pt, normal, idx, dist = bvh.ray_cast((x, -165, z), (0, 1, 0))
        return pt, normal

    # Paired globes with luminous sclera, radial hazel stroma, limbal ring and clear central reflections.
    col("02  /  Eyes and lid margins")
    sclera = mat("Sclera • ivory", "d5bcaa", 0.28, attr=True, coat=0.11)
    iris = mat("Hazel iris • radial crypts", "604734", 0.24, attr=True, coat=0.27)
    lash = mat("Eyelashes", "251b16", 0.48)
    for side in (-1, 1):
        sv, sf = surf.globe(side)
        sv *= 1000
        cx = side * surf.eye_x
        eye = mesh("Sclera " + str(side), sv + HC, sf, sclera, center=HC + [cx, -surf.eye_d, 0])
        sx, sy, sz = sv.T
        redden = fade(5, 13, abs(sx - cx))[:, None]
        paint(
            eye,
            (linrgb("8a7969") * (1 - redden) + linrgb("76463c") * redden)
            * (1 - 0.59 * fade(-2.7, 3.2, sz)[:, None]),
        )
        a0 = lin(0, 2 * pi, 224, endpoint=False)[None, :]
        rho = lin(0.023, 6.19, 52)[:, None]
        xx = rho * cs(a0) - side * 0.47
        zz = rho * sn(a0) - 0.67
        yy = (
            -surf.eye_d
            - 11.9 * np.sqrt(1 - (xx / 14.6) ** 2 - (zz / 12.35) ** 2)
            - 0.064
            - 0.13 * (1 - rho**2 / 36)
        )
        iv = xyz(xx + cx, yy, zz)
        io = grid("Cornea and iris " + str(side), iv + HC, iris, cap=False, flip=True)
        spoke = (
            0.36 * sn(a0 * 97 + 0.88 * sn(rho * 2.3))
            + rng.uniform(-0.49, 0.49, (1, 224))
            + 0.22 * sn(a0 * 40 + rho * 2)
        )
        stroma = (0.85 + 0.52 * spoke + g((rho - 2.87 - 0.19 * sn(14 * a0)) / 0.61) * 0.69)[..., None]
        ic = linrgb("49341d") * stroma
        k = (fade(2.52, 2.82, rho) * fade(5.96, 5.05, rho))[..., None]
        paint(io, ic * k + linrgb("100b09") * (1 - k))
        # Tangent eyelashes placed on the exact lid rim.
        num = (len(regions["Orbit." + ("L" if side > 0 else "R")])) // 43
        ring = verts[np.array(regions["Orbit." + ("L" if side > 0 else "R")]).reshape(43, num)[15]]
        edge("Water line " + str(side), ring + HC, rim, 0.234, True)
        pts = []
        for i in range(len(ring)):
            j = (i + 1) % len(ring)
            for t in [0, 0.38, 0.72]:
                base = ring[i] * (1 - t) + ring[j] * t
                if base[2] < -1.3 or (base[0] - cx) * side < -10:
                    continue
                L = u(2.65, 4.35)
                pts.append(
                    [
                        base,
                        base + [side * 0.4, -0.95, 0.23],
                        base + [side * 1.23, -2.1, 0.51],
                        base + [side * u(1, 2.12), -L, 0.96 + u(0, 1.7)],
                    ]
                )
        fiber("Upper lashes " + str(side), arr(pts) + HC, [0.103, 0.091, 0.066, 0.009], lash)
        low = ring[ring[:, 2] < -2.3]
        lashpts = []
        for b0, b1 in zip(low[:-1], low[1:]):
            if np.linalg.norm(b1 - b0) > 6:
                continue
            for frac in (0.15, 0.65):
                q = b0 + frac * (b1 - b0)
                lashpts.append(
                    [
                        q,
                        q + [side * 0.21, -0.91, -0.15],
                        q + [side * 0.72, -1.4, -0.72],
                        q + [side * 0.87, -u(1.9, 2.7), -u(1.3, 2.03)],
                    ]
                )
        if lashpts:
            fiber("Lower lashes " + str(side), arr(lashpts) + HC, [0.06, 0.046, 0.034, 0.004], lash)
        # Nostril openings sit within the depressed alar furrows.
        q, _ = facial(side * 10.5 + 1, -47)
        if q:
            ell(
                "Naris " + str(side),
                arr(q) + HC,
                [4.3, 0.79, 1.39],
                shadow,
                M=Matrix.Rotation(0.15 * side, 3, "Y"),
            )
    col("03  /  Facial groom")
    for side in (-1, 1):
        brows = []
        for i in range(740):
            f = u(0, 1)
            ax = 6.9 + 48 * f
            bz = 9.67 + 2.83 * sin(pi * f) - 3.17 * f**3 + u(-1, 1) * (3.26 - 1.72 * f) + 0.42 * side
            q, nrm = facial(ax * side, bz)
            if q is None:
                continue
            d = V((side * (2.6 + 2.32 * f), 0, 2.69 - 4.86 * f + u(-1.24, 0.87)))
            d -= nrm * d.dot(nrm)
            brows.append(
                [q - nrm * 0.17, q + nrm * 0.88 + d * 0.29, q + nrm * 1.19 + d * 0.72, q + nrm * 0.49 + d]
            )
        fiber("Brow " + str(side), arr(brows) + HC, [0.094, 0.085, 0.067, 0.008], root)

    # Distribute stubble on the surface by triangle area. Follow tangents over chin and jaw.
    def sample_surface(count):
        tri = faces[:, [0, 1, 2]]
        fn = verts[tri]
        n = np.cross(fn[:, 1] - fn[:, 0], fn[:, 2] - fn[:, 0])
        area = np.linalg.norm(n, axis=1)
        a = rng.choice(len(fn), count, p=area / area.sum())
        b = rng.random((count, 1))
        c = rng.random((count, 1))
        pts = (
            fn[a, 0] * (1 - b) * (1 - c)
            + fn[a, 1] * b * (1 - c)
            + fn[a, 2] * b * c
            + verts[faces[a, 3]] * (1 - b) * c
        )
        return pts, unit(n[a])

    pts, nrm = sample_surface(279000)
    s = beardmask(*pts.T)
    ix = (rng.random(len(pts)) < s) & (pts[:, 1] < -15)
    pts = pts[ix]
    nrm = nrm[ix]
    s = s[ix]
    xx, yy, zz = pts.T
    mo = fade(-67, -56, zz) * fade(43, 28, abs(xx))
    growth = xyz((0.98 * mo - 0.14) * np.sign(xx), -0.3 - 0.22 * mo, -1 + 0.48 * mo) + rng.normal(
        0, 0.22, pts.shape
    )
    growth = unit(growth - (growth * nrm).sum(1)[:, None] * nrm)
    length = (rng.uniform(3.1, 5.44, len(s)) * (0.59 + 0.37 * s) + mo * 0.92)[:, None]
    tip = growth * length + nrm * length * rng.uniform(0.18, 0.57, (len(s), 1))
    strands = (
        np.stack(
            (
                pts - 0.38 * nrm,
                pts + 0.33 * tip + 0.51 * nrm,
                pts + 0.68 * tip + 0.89 * nrm,
                pts + tip + 0.69 * nrm,
            ),
            1,
        )
        + HC
    )
    r = rng.uniform(0.058, 0.111, (len(s), 1)) * [1, 0.93, 0.68, 0.025]
    k = rng.random(len(s))
    for flt, shade in [(k < 0.8, coal), ((k >= 0.8) & (k < 0.955), brown), (k >= 0.955, caramel)]:
        fiber("Trimmed beard • " + shade.name, strands[flt], r[flt], shade)
    accents.build(ob, coal)
    crop.build(surf, hairline)
