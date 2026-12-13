# SPDX-License-Identifier: GPL-2.0-or-later
"""Stage deformation in world coordinates, then commit the entire batch or none of it."""

from dataclasses import dataclass, field

import bpy
import numpy as np

from .audit import coordinates
from .geometry import LandmarkField
from .surface import validate_mesh


@dataclass
class MeshState:
    obj: bpy.types.Object
    before: np.ndarray
    xyz: np.ndarray
    matrix: np.ndarray
    inverse: np.ndarray
    tris: np.ndarray
    fixed: np.ndarray
    local: np.ndarray | None = field(default=None, init=False)

    def stage(self):
        """Quantize like Blender before measuring the final wall or image error."""
        # Only transform displacement. An absolute world -> local round trip
        # can move untouched vertices at a rotated or translated panel rim.
        original = np.empty(self.before.shape, dtype="f")
        self.obj.data.vertices.foreach_get("co", original.ravel())
        delta = (self.xyz - self.before) @ self.inverse[:3, :3].T
        self.local = np.ascontiguousarray(original + delta, dtype="f")
        if not np.isfinite(self.local).all():
            raise ValueError(f"Non-finite coordinates for {self.obj.name}")
        self.xyz = self.local @ self.matrix[:3, :3].T + self.matrix[:3, 3]


def snapshot(name, editable=True):
    obj = bpy.context.scene.objects[name]
    if obj.type != "MESH":
        raise ValueError(f"{name} must be a mesh")
    mesh = obj.data
    if editable and (mesh.shape_keys or mesh.users > 1 or not mesh.is_editable):
        raise ValueError(f"{name} requires an editable single-user mesh without shape keys")
    matrix = np.array(obj.matrix_world, dtype=np.float64)
    inverse = np.linalg.inv(matrix)
    before = coordinates(mesh, matrix)
    tri = np.empty(3 * len(mesh.loop_triangles), dtype="i")
    mesh.loop_triangles.foreach_get("vertices", tri)
    tris = tri.reshape(-1, 3)
    if np.linalg.det(matrix[:3, :3]) < 0:
        tris = tris[:, ::-1].copy()
    return MeshState(
        obj=obj,
        before=before,
        xyz=before.copy(),
        matrix=matrix,
        inverse=inverse,
        tris=tris,
        fixed=np.zeros(len(before), bool),
    )


class Batch(dict):
    def __init__(self, objects):
        if bpy.context.mode != "OBJECT":
            raise ValueError("Fitting requires Object Mode")
        if not isinstance(objects, list) or not objects or len(set(objects)) != len(objects):
            raise ValueError("Expected distinct mesh names")
        bpy.context.view_layer.update()
        super().__init__((name, snapshot(name)) for name in objects)
        self.readonly = {}

    def reference(self, name):
        if name in self:
            return self[name]
        if name not in self.readonly:
            self.readonly[name] = snapshot(name, False)
        return self.readonly[name]

    def apply(self, field):
        minimum = field.check_centers()
        for state in self.values():
            minimum = min(minimum, field.min_determinant(state.before))
            state.xyz = field(state.before)
            state.stage()
        if not np.isfinite(minimum) or minimum <= 0.01:
            raise ValueError("Field folds or collapses at a sample. Increase radius or reduce displacement.")
        return float(minimum)

    def protect(self, centers, radius):
        for state in self.values():
            for center in centers:
                state.fixed |= np.linalg.norm(state.before - center, axis=1) < max(radius * 1.0e-7, 1.0e-10)

    def layers(self, rules):
        from .layers import constrain

        if not isinstance(rules, (list, tuple)) or not all(isinstance(r, dict) for r in rules):
            raise TypeError("thickness must be a list of layer constraints")
        # Order chains from inside to outside. A later projection must never
        # invalidate the base of an earlier one.
        pending = list(rules)
        keys = [rule.get("shell") or rule.get("surface") for rule in pending]
        if len(keys) != len(set(keys)):
            raise ValueError("Only one rule per moving surface")
        reports = []
        while pending:
            i = next((i for i, v in enumerate(pending) if v.get("base") not in keys or not v.get("base")), None)
            if i is None:
                raise ValueError("Circular thickness dependencies")
            keys.pop(i)
            reports.append(constrain(self, **pending.pop(i)))
        return reports

    def commit(self, strict, *, preview=False):
        if type(strict) is not bool:
            raise ValueError("strict must be boolean")
        planned = []
        total, peak = 0, 0.0
        for state in self.values():
            obj = state.obj
            if state.local is None:
                state.stage()
            coords = state.local.ravel()
            original = np.empty_like(coords)
            obj.data.vertices.foreach_get("co", original)
            if strict:
                temp = obj.data.copy()
                try:
                    temp.vertices.foreach_set("co", coords)
                    validate_mesh(temp)
                finally:
                    bpy.data.meshes.remove(temp)
            planned.append((obj.data, coords, original))
            peak = max(peak, float(np.linalg.norm(state.xyz - state.before, axis=1).max()))
            total += len(state.local)
        result = {"objects": list(self), "vertices": total, "max_move": peak}
        if preview:
            return result
        try:
            for mesh, coords, _ in planned:
                mesh.vertices.foreach_set("co", coords)
                mesh.update()
        except Exception:
            for mesh, _, original in planned:
                mesh.vertices.foreach_set("co", original)
                mesh.update()
            raise
        return result


def fit(objects, source, target, radius, pins=(), mirror=False, *, thickness=(), strict=False):
    batch = Batch(objects)
    field = LandmarkField(source, target, radius, pins, mirror)
    minimum = batch.apply(field)
    if thickness:
        batch.protect(field.centers, radius)
    layers = batch.layers(thickness)
    return batch.commit(strict or bool(layers)) | {
        "minimum_sampled_determinant": minimum,
        "landmark_error": float(abs(field(source) - target).max()),
        "thickness": layers,
    }


def thickness(objects, rules):
    batch = Batch(objects)
    layers = batch.layers(rules)
    if not layers:
        raise ValueError("No thickness constraints")
    return batch.commit(True) | {"thickness": layers}
