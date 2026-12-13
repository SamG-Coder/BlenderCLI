# SPDX-License-Identifier: GPL-2.0-or-later
"""Persistent surface correspondence for measurements, attachments and detail levels."""

from array import array
from dataclasses import dataclass
from hashlib import sha256

import bpy
import numpy as np

from .audit import tree
from .deform import Batch, snapshot
from .surface import check_name, number

_BINDING = "_bl_shape_binding_v1"


def topology(mesh):
    """Ignore coordinates and changing triangulation diagonals. Include polygon boundaries."""
    counts = (len(mesh.vertices), len(mesh.loops), len(mesh.polygons))
    digest = sha256(np.asarray(counts, dtype="<i8"))
    for seq, attr in ((mesh.loops, "vertex_index"), (mesh.polygons, "loop_total")):
        data = np.empty(len(seq), dtype=np.int32)
        seq.foreach_get(attr, data)
        digest.update(data.astype("<i4", copy=False))
    return digest.hexdigest()


def packed(values, code="d"):
    result = array(code)
    result.frombytes(np.ascontiguousarray(values, dtype=np.int32 if code == "i" else np.float64).tobytes())
    return result


def frames(points):
    a, b, c = points.transpose(1, 0, 2)
    u = b - a
    n = np.cross(u, c - a)
    for vector in (u, n):
        length = np.linalg.norm(vector, axis=1, keepdims=True)
        if np.any(length <= 1.0e-20):
            raise ValueError("Degenerate anchor triangle")
        vector /= length
    return np.stack((u, np.cross(n, u), n), axis=1)


@dataclass
class Anchors:
    indices: np.ndarray
    weights: np.ndarray

    @classmethod
    def project(cls, state, points):
        """Freeze nearest triangles and their barycentric weights at bind time."""
        index = tree(state.xyz, state.tris)
        hits = [index.find_nearest(p) for p in points]
        if any(hit[0] is None for hit in hits):
            raise ValueError("Cannot project to the source mesh")
        tris = state.tris[[hit[2] for hit in hits]]
        a, b, c = state.xyz[tris].transpose(1, 0, 2)
        v = np.array([hit[0] for hit in hits]) - a
        u, w = b - a, c - a
        n = np.cross(u, w)
        area = np.sum(n * n, axis=1)
        if np.any(area <= 1e-40):
            raise ValueError("Cannot project onto a collapsed triangle")
        s = np.sum(n * np.cross(v, w), axis=1) / area
        t = np.sum(n * np.cross(u, v), axis=1) / area
        weights = np.clip(np.column_stack((1 - s - t, s, t)), 0, 1)
        return cls(tris.copy(), weights / weights.sum(axis=1, keepdims=True))

    def evaluate(self, values):
        if self.indices.min() < 0 or self.indices.max() >= len(values):
            raise ValueError("Invalid surface correspondence")
        return np.einsum("ni,ni...->n...", self.weights, values[self.indices])

    def record(self):
        return {"indices": packed(self.indices, "i"), "weights": packed(self.weights)}

    @classmethod
    def read(cls, record):
        indices = np.asarray(record["indices"], dtype=int).reshape(-1, 3)
        weights = np.asarray(record["weights"], dtype=float).reshape(-1, 3)
        if (
            indices.shape != weights.shape
            or not np.isfinite(weights).all()
            or not np.allclose(weights.sum(1), 1)
        ):
            raise ValueError("Corrupt surface binding")
        return cls(indices, weights)


def bind(source, name, *, max_distance=None, replace=False, pins=()):
    """Bind a follower to a source without changing either mesh. Pins are [follower, source]."""
    if bpy.context.mode != "OBJECT":
        raise ValueError("Binding requires Object Mode")
    if source == name or type(replace) is not bool:
        raise ValueError("Bind two distinct meshes and use a boolean replace switch")
    bpy.context.view_layer.update()
    target = snapshot(name, allow_keys=True)
    driver = snapshot(source, False)
    if _BINDING in target.obj and not replace:
        raise ValueError("Already bound. Set replace to rebind")
    cursor = driver.obj
    visited = {name}
    while cursor is not None:
        if cursor.name in visited:
            raise ValueError("Circular mesh binding")
        visited.add(cursor.name)
        cursor = cursor[_BINDING]["source"] if _BINDING in cursor else None
    anchors = Anchors.project(driver, target.xyz)
    seen = set()
    for i, j in pins:
        if (
            type(i) is not int
            or type(j) is not int
            or i in seen
            or not 0 <= i < len(target.xyz)
            or not 0 <= j < len(driver.xyz)
        ):
            raise ValueError("Expected distinct follower indices mapped to valid source vertices")
        seen.add(i)
        # An exact seam correspondence needs neither a tangent nor a normal offset.
        anchors.indices[i, 0] = j
        anchors.weights[i] = [1, 0, 0]
    diff = target.xyz - anchors.evaluate(driver.xyz)
    distance = np.linalg.norm(diff, axis=1).max()
    if max_distance is not None and distance > number(max_distance, "maximum binding distance", zero=True):
        raise ValueError(f"Binding distance {distance:g} exceeds the limit")
    diff[list(seen)] = 0
    offsets = np.zeros_like(diff)
    use = np.any(diff != 0, axis=1)
    offsets[use] = np.einsum("nij,nj->ni", frames(driver.xyz[anchors.indices[use]]), diff[use])
    target.obj[_BINDING] = {
        "source": driver.obj,
        "driver_topology": topology(driver.obj.data),
        "topology": topology(target.obj.data),
        "offsets": packed(offsets),
        **anchors.record(),
    }
    return {
        "name": name,
        "source": source,
        "bound": len(diff),
        "pins": len(seen),
        "max_distance": float(distance),
    }


def propagate(batch, followers):
    """Evaluate the requested dependency graph on staged coordinates, independent of input order."""
    pending = set(followers)
    if pending.intersection(batch):
        raise ValueError("Cannot drive a mesh both directly and through a binding")
    while pending:
        for name in followers:
            if name not in pending:
                continue
            obj = bpy.context.scene.objects[name]
            if _BINDING not in obj or not (src := obj[_BINDING].get("source")):
                raise ValueError(f"No live surface binding on {name}")
            if src.name in pending:
                continue
            row = obj[_BINDING]
            state = snapshot(name, allow_keys=True)
            source = batch.reference(src.name)
            if topology(src.data) != row["driver_topology"] or topology(obj.data) != row["topology"]:
                raise ValueError(f"Topology changed. Rebind {name}")
            anchors = Anchors.read(row)
            offsets = np.asarray(row["offsets"], dtype=float).reshape(state.xyz.shape)
            state.xyz = anchors.evaluate(source.xyz)
            use = np.any(offsets != 0, axis=1)
            basis = frames(source.xyz[anchors.indices[use]])
            state.xyz[use] += np.einsum("ni,nij->nj", offsets[use], basis)
            state.stage()
            batch[name] = state
            pending.remove(name)
            break
        else:
            raise ValueError("Circular surface dependency")


def transfer(followers, *, strict=True, **edit):
    if not isinstance(followers, (tuple, list)) or not followers:
        raise ValueError("Expected one or more bound objects")
    return Batch([], allow_empty=True).commit(strict, followers=followers, **edit)


def boundary(mesh):
    counts = np.zeros(len(mesh.edges), dtype=np.int32)
    indices = np.empty(len(mesh.loops), dtype=np.int32)
    mesh.loops.foreach_get("edge_index", indices)
    np.add.at(counts, indices, 1)
    edges = np.empty((len(counts), 2), dtype=np.int32)
    mesh.edges.foreach_get("vertices", edges.ravel())
    return edges[counts == 1]


def lod(source, name, ratio, *, lock_boundary=True):
    """Reduce the base mesh with native quadric collapse. Lock original open seams exactly."""
    if bpy.context.mode != "OBJECT":
        raise ValueError("Reduction requires Object Mode")
    check_name(name)
    if number(ratio, "ratio") >= 1 or type(lock_boundary) is not bool:
        raise ValueError("Use 0 < ratio < 1 and a boolean lock_boundary")
    bpy.context.view_layer.update()
    state = snapshot(source, False)
    obj = state.obj
    edges = boundary(obj.data) if lock_boundary else np.empty((0, 2), int)
    locked = np.unique(edges)
    work = bpy.data.objects.new("Reduction", obj.data.copy())
    if work.name == name:
        work.name = "Temporary reduction"
    result = None
    try:
        bpy.context.scene.collection.objects.link(work)
        work.matrix_world = obj.matrix_world
        if work.data.shape_keys:
            work.shape_key_clear()
        mod = work.modifiers.new("Quadric collapse", "DECIMATE")
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
        if len(locked):
            interior = np.ones(len(state.xyz), bool)
            interior[locked] = False
            group = work.vertex_groups.new(name="Unconstrained")
            group.add(np.flatnonzero(interior).tolist(), 1.0, "REPLACE")
            mod.vertex_group = group.name
            mod.vertex_group_factor = 1.0
        deps = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(
            work.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps
        )
        result = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(result)
        result.matrix_world = obj.matrix_world
        if len(locked):
            result.vertex_groups.remove(result.vertex_groups[group.name])
        bpy.context.view_layer.update()
        count = len(mesh.loop_triangles)
        if count >= len(state.tris):
            raise ValueError("No available collapses with these locks")
        pins = []
        if lock_boundary:
            lookup = {tuple(obj.data.vertices[i].co): int(i) for i in locked}
            if len(lookup) != len(locked):
                raise ValueError("Coincident boundary vertices require explicit seam correspondence")
            reduced = boundary(mesh)
            for i in np.unique(reduced):
                key = tuple(mesh.vertices[i].co)
                if key not in lookup:
                    raise ValueError("Reduction changed a protected boundary")
                pins.append([int(i), lookup.pop(key)])
            if lookup:
                raise ValueError("Reduction removed a protected boundary")
            correspondence = dict(pins)
            original_edges = {tuple(sorted(edge)) for edge in edges}
            mapped_edges = {tuple(sorted((correspondence[i], correspondence[j]))) for i, j in reduced}
            if mapped_edges != original_edges:
                raise ValueError("Reduction rewired a protected boundary")
        info = bind(source, name, pins=pins)
        return info | {
            "triangles": count,
            "original_triangles": len(state.tris),
            "achieved_ratio": count / len(state.tris),
        }
    except Exception:
        if result is not None:
            bpy.data.meshes.remove(result.data, do_unlink=True)
        raise
    finally:
        bpy.data.meshes.remove(work.data, do_unlink=True)
