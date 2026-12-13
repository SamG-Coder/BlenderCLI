# SPDX-License-Identifier: GPL-2.0-or-later
"""Calibrated views with normalized, top-left image coordinates. No camera assumptions in the solver."""

import numpy as np


class Projection:
    def __init__(self, matrix):
        self.matrix = np.asarray(matrix, dtype=float)
        if (
            self.matrix.shape != (3, 4)
            or not np.isfinite(self.matrix).all()
            or np.linalg.matrix_rank(self.matrix) < 3
        ):
            raise ValueError("Expected a finite, full-rank 3 by 4 projection matrix")

    @classmethod
    def from_view(cls, view, aspect=None):
        if ("camera" in view) == ("matrix" in view):
            raise ValueError("Specify a Blender camera or a 3 by 4 projection matrix")
        if "matrix" in view:
            return cls(view["matrix"])
        import bpy

        scene = bpy.context.scene
        graph = bpy.context.evaluated_depsgraph_get()
        obj = scene.objects[view["camera"]].evaluated_get(graph)
        if obj.type != "CAMERA" or obj.data.type not in ("ORTHO", "PERSP"):
            raise ValueError("Expected a perspective or orthographic camera")
        r = scene.render
        if aspect is None:
            aspect = r.resolution_x * r.pixel_aspect_x / (r.resolution_y * r.pixel_aspect_y)
        clip = np.asarray(obj.calc_matrix_camera(graph, x=round(10000 * aspect), y=10000))
        view_matrix = np.asarray(obj.matrix_world.normalized().inverted())
        to_image = np.array([[0.5, 0, 0, 0.5], [0, -0.5, 0, 0.5], [0, 0, 0, 1]])
        return cls(to_image @ clip @ view_matrix)

    def project(self, xyz, *, derivative=False):
        m = self.matrix
        q = np.asarray(xyz) @ m[:, :3].T + m[:, 3]
        w = q[:, 2, None]
        if np.any(w <= 1.0e-10):
            raise ValueError("Projected geometry is at or behind the camera")
        uv = q[:, :2] / w
        if not derivative:
            return uv
        jac = (m[None, :2, :3] - uv[:, :, None] * m[2, :3]) / w[:, :, None]
        return uv, jac


def check_views(cameras, center):
    axes = np.vstack([c.project(center[None], derivative=True)[1][0] for c in cameras])
    s = np.linalg.svd(axes, compute_uv=False)
    if len(cameras) < 2 or len(s) < 3 or s[-1] < 0.0001 * s[0]:
        raise ValueError("Use at least two independently oriented calibrated views")
