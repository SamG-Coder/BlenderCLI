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


def area_limit(spans):
    """Use one relative triangle-area floor in audits and constructive operations."""
    return float(max(spans)) ** 2 * 1.0e-12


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
        invalid = np.flatnonzero(areas <= area_limit(size))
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


def section(name, at, axis="Z", *, loops=False):
    """Measure axis-aligned or oblique cuts on evaluated geometry in world space."""
    from .sections import sections

    with evaluated(name) as (_, xyz, tris):
        return {"name": name, **sections(xyz, tris, at, axis, loops)}
