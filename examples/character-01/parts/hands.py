# SPDX-License-Identifier: GPL-2.0-or-later
"""Relaxed hands. Local axes run towards the index finger, dorsum and wrist."""

from math import cos, pi, sin

import bpy
import numpy as np
from bl_shape.head import fade
from mathutils import Matrix
from mathutils.bvhtree import BVHTree

from .geometry import TURN, arr, col, cs, edge, ell, grid, lathe, lin, mat, sn, unit
from .outfit import lattice, shell


def build():
    col("08  /  Hands", TURN)
    nail = mat("Nails • satin", "bc8974", 0.39, grain=0.07, scale=1720, sss=0.21, coat=0.08)
    line = mat("Phalanx crease", "895234", 0.59, sss=0.18)
    knuckle = mat("Skin • hand", "9e6345", 0.59, grain=0.151, scale=1100, tint=0.26, sss=0.31)

    def hand(s):
        # A little more of the back of the right hand is visible.
        ang = 0.59 if s < 0 else 0.58
        U = arr([-s * sin(ang), -cos(ang), 0])
        Vv = arr([s * cos(ang), -sin(ang), 0])
        Z = arr([0.0, 0.0, 1.0])
        origin = arr([266 * s, -50, 903 + 7 * s])
        M = np.column_stack([U, Vv, Z])

        def conv(P):
            P = arr(P)
            W = P @ M.T + origin
            W[..., 1] += 15 * fade(0, 55, P[..., 2]) - 8 * fade(0, -45, P[..., 2])
            W[..., 0] += s * (7.8 if s < 0 else 3.9) * fade(0, -88, P[..., 2])
            return W

        bodies = []
        a = lin(-pi, pi, 64, endpoint=False)[None, :]
        pprof = [
            [-94, 1, -0.5, 21, 6],
            [-89, 3, -1, 32, 12],
            [-80, 1, -0.5, 40, 16.1],
            [-71, 0, 0.4, 42, 17],
            [-57, 0, -0.1, 41, 18.7],
            [-42, 1, -1, 42.7, 21],
            [-29, 1, -0.6, 40.1, 21.5],
            [-13, 1, 0.2, 34, 21.8],
            [0, 0, 0, 32, 24],
            [12, 0, 0, 31.5, 24.6],
            [34, 0, 1, 34, 27],
            [54, 0, 3, 34, 25],
        ]
        z = lin(-94, 55, 86)[:, None]
        palm = shell(pprof, a, z, 0.79, 0)
        palm[..., 2] += 6.8 * fade(-50, -86, z) * fade(1, -37, palm[..., 0])
        bodies.append(grid("Palm", conv(palm), knuckle, flip=s < 0))
        nails = []
        creases = []
        for i, (x, z0, L, w) in enumerate(
            [(30, -76, 88, 9.84), (9.7, -81, 93, 10.13), (-10.5, -79, 86, 9.41), (-29.6, -70, 72, 8.11)]
        ):
            f = i / 3
            w *= 0.91
            x *= 1.054
            L *= 1.082
            curl = 21 + 14 * f + 3 * s

            def pos(t):
                return [
                    x + (2 - 4 * f) * t + 2.1 * sin(t * pi),
                    0.6 - curl * (t**2.21) + 3.56 * sin(t * pi),
                    z0 - L * (t - 0.135 * t**3),
                ]

            values = [
                [0, 0.98],
                [0.084, 1.12],
                [0.15, 1.079],
                [0.29, 0.971],
                [0.369, 0.934],
                [0.439, 1],
                [0.492, 1.016],
                [0.56, 0.927],
                [0.664, 0.84],
                [0.72, 0.90],
                [0.77, 0.86],
                [0.83, 0.815],
                [0.902, 0.82],
                [0.951, 0.697],
                [0.993, 0.46],
                [1.019, 0.19],
                [1.026, 0.06],
            ]
            path = [[*pos(t), r * w, r * w * 1.05] for t, r in values]

            def shaft(path, n):
                coords = [[*conv(row[:3]), *row[3:]] for row in path]
                return lathe(n, coords, knuckle, 32, 45, U)

            bodies.append(shaft(path, "Finger"))
            p = arr(pos(0))
            bodies.append(ell("Metacarpal", conv(p + [0, 6, 2]), [10.7, 13.32, 14.2], knuckle, M=M))
            target = [x * 0.61, 18.9, -19]
            T = [[x, 15, -74, 4], [x * 0.9, 16.8, -62, 3.53], [x * 0.81, 17.03, -44, 2.56], [*target, 1.1]]
            bodies.append(shaft(T, "Extensor"))
            p0 = arr(pos(0.792))
            p1 = arr(pos(0.976))
            tang = M @ unit(p1 - p0)
            outward = unit(np.cross(U, tang) * s)
            if np.dot(outward, Vv) < 0:
                outward *= -1
            nails.append(
                (conv(0.51 * p0 + 0.49 * p1) + outward * (w * 0.846), U, outward, tang, w, L * 0.155)
            )
            for t in [0.438, 0.464, 0.71]:
                axis = M @ unit(arr(pos(t + 0.01)) - arr(pos(t - 0.01)))
                d = unit(np.cross(axis, U))
                if np.dot(d, Vv) < 0:
                    d *= -1
                arc = lin(-0.69, 0.69, 13)[:, None]
                creases.append(conv(pos(t)) + w * (1.038 if t < 0.5 else 0.89) * (sn(arc) * U + cs(arc) * d))
        # Opposed thumb, proximal mound and two phalanges.
        thumbkeys = [
            [20, -5, -33, 17, 19],
            [29, -10, -41, 18, 17],
            [40, -14, -53, 15, 15.2],
            [45, -19, -65, 13.3, 14.5],
            [47, -26, -81, 11.52, 12.15],
            [52, -33, -90, 11.78, 11.43],
            [52, -40, -101, 10.48, 10.25],
            [52, -46, -114, 10.71, 10.3],
            [51, -49, -120, 8.15, 7.88],
            [50, -51, -123, 3, 4],
            [49, -51, -124, 0.75, 0.78],
        ]
        coord = [[*conv(row[:3]), *row[3:]] for row in thumbkeys]
        bodies.append(lathe("Thumb", coord, knuckle, 36, 58, U))
        A = conv([52, -40, -102])
        B = conv([51, -49, -120])
        T = unit(B - A)
        N = unit(U - T * np.dot(T, U))
        nails.append(((A + B) * 0.5 + N * 9.43, unit(np.cross(T, N)), N, T, 11.42, 16.22))
        # Voxel union blends the thenar mound, finger webs and tendons into one editable skin.
        bpy.ops.object.select_all(action="DESELECT")
        for meshpart in bodies:
            meshpart.select_set(True)
        active = bpy.context.view_layer.objects.active = bodies[0]
        bpy.ops.object.join()
        active.name = "Hand • " + ("left" if s > 0 else "right")
        active.data.name = active.name + " surface"
        active.data.remesh_voxel_size = 0.00094
        active.data.use_remesh_preserve_volume = True
        bpy.ops.object.voxel_remesh()
        active.data.polygons.foreach_set("use_smooth", np.ones(len(active.data.polygons), dtype=bool))
        md = active.modifiers.new("Skin relaxation", "SMOOTH")
        md.factor = 0.71
        md.iterations = 6
        # Intersect the nail beds with the smoothed knuckles to keep them flush.
        bpy.context.view_layer.update()
        ev = active.evaluated_get(bpy.context.evaluated_depsgraph_get())
        D = ev.to_mesh()
        coords = np.empty(len(D.vertices) * 3, dtype="f")
        D.vertices.foreach_get("co", coords)
        coords = (
            coords.reshape(-1, 3) * 1000 + np.array(Matrix.Rotation(-TURN, 3, "Z") @ active.location) * 1000
        )
        tris = np.empty(len(D.loop_triangles) * 3, dtype="i")
        D.loop_triangles.foreach_get("vertices", tris)
        surface = BVHTree.FromPolygons(coords.tolist(), tris.reshape(-1, 3).tolist(), all_triangles=True)
        ev.to_mesh_clear()
        for i, (point, W, N, T, w, h) in enumerate(nails):
            T = unit(T)
            W = unit(W)
            # A rounded nail plate curves both across the bed and over the tip.
            x, y = lattice(19, 23)
            x = 2 * x - 1
            y = 2 * y - 1
            x, y = x * (1 - 0.14 * abs(y) ** 6), y * (1 - 0.21 * abs(x) ** 6)
            plate = point + W * (x * w * 0.676)[..., None] + T * (y * h * 0.506)[..., None]
            for j in range(len(plate)):
                for k in range(len(plate[0])):
                    base, normal, idx, length = surface.ray_cast(plate[j, k] + 8 * N, -N, 19)
                    if base:
                        plate[j, k] = arr(base) + N * (0.41 - 0.23 * x[j, k] ** 2)
            grid("Nail " + str(i + 1) + " " + str(s), plate, nail, False, False, solid=0.35)
        edge("Finger creases " + str(s), creases, line, 0.14)
        bpy.ops.object.select_all(action="DESELECT")

    for sign in [-1, 1]:
        hand(sign)
