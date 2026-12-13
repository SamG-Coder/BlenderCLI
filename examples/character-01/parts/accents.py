# SPDX-License-Identifier: GPL-2.0-or-later
"""Short surface grooves and a few fine ageing lines. Conform them to evaluated skin."""

import random
from math import pi, sin

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

from .geometry import HC, arr, cs, fiber, lin, mat, sn


def build(faceob, coal):
    bpy.context.view_layer.update()
    eve = faceob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    geom = eve.to_mesh()
    verts_sm = np.empty(len(geom.vertices) * 3, dtype="f")
    geom.vertices.foreach_get("co", verts_sm)
    tris_sm = np.empty(len(geom.loop_triangles) * 3, dtype="i")
    geom.loop_triangles.foreach_get("vertices", tris_sm)
    surface = BVHTree.FromPolygons(
        (verts_sm.reshape(-1, 3) * 1000).tolist(), tris_sm.reshape(-1, 3).tolist(), all_triangles=True
    )
    eve.to_mesh_clear()

    def skinpoint(x, z, offset=0.03):
        p, n, idx, length = surface.ray_cast((x, -176, z), (0, 1, 0))
        return arr(p) + offset * arr(n)

    linecolor = mat("Skin • fine lines", "855139", 0.7, sss=0.06)
    lowcolor = mat("Skin • lid folds", "764730", 0.61, sss=0.09)

    def line_on_face(n, xx, zz, r, m=linecolor):
        t = lin(0, 1, len(xx))
        line = arr(
            [
                skinpoint(x, z + 0.14 * sin(x * 0.51 + z * 0.79) + 0.071 * sin(x * 1.11 - z * 0.36), 0.014)
                for x, z in zip(xx, zz)
            ]
        )
        fiber(n, (line + HC)[None], 0.004 + r * sn(pi * t) ** 0.55, m)

    for w, h in [(23, 32), (33, 39), (27, 47)]:
        xs = lin(-w, w, 94)
        zs = h - 0.0031 * xs * xs + 0.54 * sn(xs * 0.24 + h * 0.3) + 0.24 * sn(xs * 0.46)
        line_on_face("Forehead crease", xs, zs, 0.077)
    for side in [-1, 1]:
        T = lin(0, 1, 47)
        for i in range(3):
            xx = side * (46 + 13 * T - 1.7 * i)
            zz = -2 - 2.12 * i + (1.13 - 2.91 * i) * T + 0.23 * sn(T * 4 + i)
            line_on_face("Temple crease", xx, zz, 0.09 - 0.012 * i)
        line_on_face("Glabella crease", side * (4.1 + 3 * T + T * T * 0.42), 11 + 15 * T, 0.063)
        xx = lin(16, 47, 61)
        line_on_face(
            "Suborbital furrow",
            side * xx,
            -10.87 + 0.009 * (xx - 33) ** 2 + 0.43 * sn(xx * 0.23),
            0.081,
            lowcolor,
        )
        line_on_face(
            "Lower lid line", side * xx, -6.1 - 0.038 * (xx - 33) + 0.005 * (xx - 29) ** 2, 0.106, lowcolor
        )
        line_on_face(
            "Upper lid line", side * xx, 6.17 - 0.019 * (xx - 28) ** 2 - 0.42 * cs(xx * 0.34), 0.164, lowcolor
        )
        line_on_face("Smile crease", side * (17 + 17 * T - 2 * T**2), -42 - 21 * T, 0.083)
    # A few soft hairs bridge the central philtrum split.
    local = random.Random(842)
    moustache = []
    for i in range(133):
        x = local.uniform(-7, 7)
        z = local.uniform(-58, -51.1)
        side = 1 if x > 0 else -1
        q = skinpoint(x, z, 0)
        end = skinpoint(x + side * 1.87, z - local.uniform(3.2, 5.3), 0.5)
        moustache.append(
            [
                q + [0, 0.14, 0],
                0.65 * q + 0.35 * end + [0, -1.2, 0],
                0.24 * q + 0.76 * end + [0, -1.51, 0],
                end,
            ]
        )
    fiber("Fine central moustache", arr(moustache) + HC, [0.082, 0.079, 0.051, 0.008], coal)
