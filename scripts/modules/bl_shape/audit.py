# SPDX-License-Identifier: GPL-2.0-or-later
"""World-space diagnostics on evaluated geometry, without modifying source data."""

from collections import Counter
from contextlib import contextmanager

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree


def coordinates(mesh, world):
    values = np.empty(3 * len(mesh.vertices), dtype="f")
    mesh.vertices.foreach_get("co", values)
    transform = np.array(world)
    xyz = values.reshape(-1, 3) @ transform[:3, :3].T + transform[:3, 3]
    if not len(xyz) or not np.isfinite(xyz).all():
        raise ValueError("Expected nonempty, finite coordinates")
    return xyz


@contextmanager
def evaluated(name):
    obj = bpy.context.scene.objects[name]
    if obj.type != "MESH":
        raise ValueError("Expected mesh object")
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = ev.to_mesh()
    try:
        xyz = coordinates(mesh, ev.matrix_world)
        tris = np.empty(3 * len(mesh.loop_triangles), dtype="i")
        mesh.loop_triangles.foreach_get("vertices", tris)
        if not len(tris):
            raise ValueError("Mesh has no faces")
        yield mesh, xyz, tris.reshape(-1, 3)
    finally:
        ev.to_mesh_clear()


def groups(edges):
    """Number of vertices per connected component."""
    adjacency = {}
    for a, b in edges:
        adjacency.setdefault(a, []).append(b)
        adjacency.setdefault(b, []).append(a)
    sizes = []
    while adjacency:
        fringe = [next(iter(adjacency))]
        n = 0
        while fringe:
            neighbors = adjacency.pop(fringe.pop(), None)
            if neighbors:
                n += 1
                fringe.extend(neighbors)
        sizes.append(n)
    return sorted(sizes, reverse=True)


def tree(xyz, tris):
    return BVHTree.FromPolygons(xyz.tolist(), tris.tolist(), all_triangles=True)


def measure(name, intersections=False):
    """Report connectivity, sampling, orientation and optionally triangle overlaps."""
    with evaluated(name) as (m, xyz, tris):
        loops = np.empty(len(m.loops), dtype="i")
        m.loops.foreach_get("vertex_index", loops)
        starts = np.empty(len(m.polygons), dtype="i")
        m.polygons.foreach_get("loop_start", starts)
        degree = np.diff(np.r_[starts, len(loops)])
        nxt = np.roll(loops, -1)
        nxt[starts + degree - 1] = loops[starts]
        pairs = np.column_stack([loops, nxt])
        edges, idx, counts = np.unique(np.sort(pairs, axis=1), axis=0, return_inverse=True, return_counts=True)
        winding = np.bincount(idx.ravel(), np.sign(nxt - loops))
        lengths = np.linalg.norm(xyz[edges[:, 0]] - xyz[edges[:, 1]], axis=1)
        a, b, c = xyz[tris].transpose(1, 0, 2)
        normals = np.cross(b - a, c - a)
        areas = 0.5 * np.linalg.norm(normals, axis=1)
        size = np.ptp(xyz, axis=0)
        invalid = np.flatnonzero(areas <= max(size) ** 2 * 1.0e-12)
        boundary = edges[counts == 1]
        rings = groups(boundary.tolist())
        parts = groups(edges.tolist())
        clashes = np.flatnonzero((counts == 2) & (winding != 0))
        info = {
            "name": name,
            "vertices": len(xyz),
            "faces": len(m.polygons),
            "quads": int(np.count_nonzero(degree == 4)),
            "edges": len(m.edges),
            "face_sizes": dict(Counter(degree.tolist())),
            "size": size.tolist(),
            "components": len(parts),
            "largest_components": parts[:8],
            "unused_vertices": len(xyz) - sum(parts),
            "wire_edges": len(m.edges) - len(edges),
            "boundary_edges": len(boundary),
            "boundary_components": len(rings),
            "largest_boundaries": rings[:8],
            "overfull_edges": int(np.count_nonzero(counts > 2)),
            "inconsistent_edges": len(clashes),
            "degenerate_triangles": len(invalid),
            "degenerate_examples": invalid[:6].tolist(),
            "area": float(areas.sum()),
            "edge_p05_p50_p95": np.quantile(lengths, [0.05, 0.5, 0.95]).tolist(),
        }
        if not len(boundary) and max(counts) == 2 and not len(clashes):
            info["signed_volume"] = float(np.sum((a - xyz.mean(axis=0)) * normals) / 6)
        if intersections:
            index = tree(xyz, tris)
            pairs = [
                (i, j) for i, j in index.overlap(index) if i < j and not set(tris[i]).intersection(tris[j])
            ]
            info.update(overlap_pairs=len(pairs), overlap_examples=pairs[:6])
            if pairs:
                info["first_overlap_center"] = xyz[tris[pairs[0][0]]].mean(axis=0).tolist()
        return info


def gap(source, target):
    """Vertex-to-surface samples and BVH triangle pairs. All distances in world units."""
    with evaluated(source) as (_, a, ta), evaluated(target) as (_, b, tb):
        other = tree(b, tb)
        distance = np.array([other.find_nearest(p)[3] for p in a])
        i = int(np.argmin(distance))
        pairs = tree(a, ta).overlap(other)
        return {
            "source": source,
            "target": target,
            "samples": len(distance),
            "closest_vertex": i,
            "closest_point": a[i].tolist(),
            "min_median_max": np.quantile(distance, [0, 0.5, 1]).tolist(),
            "overlap_pairs": len(pairs),
            "overlap_examples": pairs[:6],
        }


def section(name, at, axis="Z"):
    """Measure plane cuts directly on the evaluated triangles in world space."""
    if axis not in ("X", "Y", "Z") or not isinstance(at, list) or not 1 <= len(at) <= 512:
        raise ValueError("Use axis X, Y or Z and 1..512 plane coordinates")
    i = "XYZ".index(axis)
    axes = [(i + 1) % 3, (i + 2) % 3]
    cuts = []
    with evaluated(name) as (_, xyz, tris):
        along = xyz[tris, i]
        low, high = along.min(axis=1), along.max(axis=1)
        for height in at:
            if type(height) not in (float, int) or not np.isfinite(height):
                raise ValueError("Use finite numeric plane coordinates")
            # Half-open intervals avoid counting both sides of a coplanar edge.
            hit = tris[(low <= height) & (high > height)]
            if not len(hit):
                cuts.append({"at": height, "spans": None, "length": 0.0, "segments": 0})
                continue
            p = xyz[hit]
            d = p[:, :, i] - height
            mask = (d > 0) != np.roll(d > 0, -1, axis=1)
            a, b = p[mask], np.roll(p, -1, axis=1)[mask]
            delta = b - a
            ends = a + delta * ((height - a[:, i]) / delta[:, i])[:, None]
            segments = ends.reshape(-1, 2, 3)
            lengths = np.linalg.norm(segments[:, 1] - segments[:, 0], axis=1)
            # Tangencies at a vertex can collapse both ends to one point.
            live = lengths > 1.0e-12
            projected = segments[live].reshape(-1, 3)[:, axes]
            if not len(projected):
                cuts.append({"at": height, "spans": None, "length": 0.0, "segments": 0})
                continue
            cuts.append(
                {
                    "at": height,
                    "minimum": projected.min(0).tolist(),
                    "maximum": projected.max(0).tolist(),
                    "spans": np.ptp(projected, axis=0).tolist(),
                    "length": float(lengths[live].sum()),
                    "segments": int(live.sum()),
                }
            )
    return {"name": name, "axis": axis, "span_axes": "".join("XYZ"[j] for j in axes), "cuts": cuts}
