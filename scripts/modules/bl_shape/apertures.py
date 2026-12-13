# SPDX-License-Identifier: GPL-2.0-or-later
"""Cut a disk of faces and connect its boundary to a curved opening on a copy."""

import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np

from .audit import evaluated
from .contacts import Surface, check
from .geometry import integer, points
from .surface import number, publish, workspace


def boundary(bm, center, frame, normal, surround, faces):
    """Order the selected disk's perimeter in face winding order."""
    if faces is None:
        # Select only the front-facing connected sheet closest to the centre.
        candidates = {}
        origin, axis = Vector(center), Vector(normal)
        horizontal, vertical = map(Vector, frame)
        for f in bm.faces:
            if f.normal.dot(axis) <= 0:
                continue
            delta = f.calc_center_median() - origin
            if delta.dot(horizontal)**2 + delta.dot(vertical)**2 <= surround**2:
                candidates[f] = delta.length_squared
        if not candidates:
            raise ValueError("No front-facing faces. Check axes and surround")
        todo = [min(candidates, key=candidates.get)]
        selected = set(todo)
        while todo:
            for edge in todo.pop().edges:
                for other in edge.link_faces:
                    if other in candidates and other not in selected:
                        selected.add(other)
                        todo.append(other)
    else:
        bm.faces.ensure_lookup_table()
        selected = {bm.faces[integer(i, 0, len(bm.faces) - 1)] for i in faces}
    links = {}
    for face in selected:
        for loop in face.loops:
            edge = loop.edge
            if not edge.is_manifold:
                raise ValueError("The cut must be inside the surface, away from open edges")
            if any(f not in selected for f in edge.link_faces):
                if loop.vert in links:
                    raise ValueError("Pinched cut perimeter. Refine the surface")
                links[loop.vert] = loop.link_loop_next.vert
    if len(links) < 4:
        raise ValueError("Select a disk with at least four perimeter vertices")
    ring = [min(links, key=lambda v: v.index)]
    while links and ring[-1] in links:
        ring.append(links.pop(ring[-1]))
    if links or ring[-1] != ring[0]:
        raise ValueError("Choose one disk with one simple boundary")
    ring.pop()
    verts = {v for f in selected for v in f.verts}
    edges = {e for f in selected for e in f.edges}
    if len(verts) - len(edges) + len(selected) != 1:
        raise ValueError("The selected faces must form a disk")
    return selected, ring


def aperture(source, name, center, u, v, *, surround=2.0, faces=None, steps=6, pinch=0.0,
             crown=0.0, support=None, gap=0.0, minimum=0.0):
    """Replace a patch by connected quad rings. Optionally fit the rim over a backing mesh."""
    integer(steps, 2, 128)
    number(gap, "axial gap", zero=True)
    number(minimum, "minimum clearance", zero=True)
    if number(surround, "surround") <= 1 or not 0 <= number(pinch, "pinch", zero=True) < 1:
        raise ValueError("Use surround > 1 and 0 <= pinch < 1")
    if type(crown) not in (float, int) or not np.isfinite(crown):
        raise ValueError("Use a finite signed crown height")
    center, u, v = points([center, u, v])
    scale = np.linalg.norm([u, v], axis=1)
    if min(scale) == 0 or abs(u @ v) > np.prod(scale) * 1e-6:
        raise ValueError("Use two nonzero perpendicular half-axes")
    frame = np.array([u, v]) / scale[:, None]**2
    axis = np.cross(u, v) / np.prod(scale)
    backing = None
    if support is not None:
        if source == support:
            raise ValueError("Use a separate support")
        with evaluated(support) as (_, xyz, tri):
            support_mesh = Surface(xyz, tri)
            backing = support_mesh.index
            front = ((xyz - center) @ axis).max() + max(scale)
    elif gap or minimum:
        raise ValueError("A gap or clearance needs a support surface")

    with workspace([source], name) as (bm, _, attributes):
        selected, ring = boundary(bm, center, frame, axis, surround, faces)
        if len(ring) * (steps + 1) > 500_000:
            raise ValueError("Reduce rim density")
        outer = np.array([tuple(vtx.co) for vtx in ring])
        normals = np.array([tuple(vtx.normal) for vtx in ring])
        uv = (outer - center) @ frame.T
        radius = np.linalg.norm(uv, axis=1)
        if min(radius) <= 1 or min(normals @ axis) < 0.05:
            raise ValueError("Use a wider, front-facing surround enclosing the opening")
        direction = uv / radius[:, None]
        x, y = direction.T
        if min(x * np.roll(y, -1) - y * np.roll(x, -1)) <= 1e-7:
            raise ValueError("Opening requires a star-shaped perimeter. Adjust selection or centre")
        # Contract along each ray for pointed corners, preserving the cyclic ordering.
        # Interpolate x² + y² = 1 towards the pointed arch x² + |y| = 1.
        linear = pinch * abs(y)
        taper = 2 / (np.sqrt(linear**2 + 4 * (1 - pinch * y**2)) + linear)
        plan = center + (direction * taper[:, None]) @ np.array([u, v])
        # A grid cut has a stepped perimeter. First follow the original disk
        # to a smooth contour, so this stair pattern cannot modulate the crown.
        vertices = {v: i for i, v in enumerate(sorted({v for f in selected for v in f.verts}, key=lambda v: v.index))}
        disk = BVHTree.FromPolygons([v.co for v in vertices],
                                    [[vertices[v] for v in f.verts] for f in selected])
        above = max((np.asarray(v.co) - center) @ axis for v in vertices) + max(scale)
        shoulder = center + (1 + .92 * (min(radius) - 1)) * (direction @ np.array([u, v]))
        target = np.zeros(len(ring))
        if backing is not None:
            for i, p in enumerate(plan):
                hit, _, _, _ = backing.ray_cast(p + front * axis, -axis)
                if hit is None:
                    raise ValueError("The support must cover the entire rim")
                target[i] = (np.asarray(hit) - center) @ axis + gap
        # Quintic falloff preserves the source's tangent and curvature at
        # the shoulder. The compact bump has zero first and second end derivatives.
        rows = []
        for t in np.linspace(0, 1, steps + 1):
            flat = (1 - t) * shoulder + t * plan
            weight = t**3 * (10 - 15*t + 6*t*t)
            height = target.copy()
            if t < 1:
                for i, p in enumerate(flat):
                    hit, _, _, _ = disk.ray_cast(p + above * axis, -axis)
                    if hit is None:
                        raise ValueError("The transition must project inside the selected disk")
                    original = (np.asarray(hit) - center) @ axis
                    height[i] = ((1 - weight) * original + weight * target[i]
                                 + crown * (4 * t * (1 - t))**3)
            if backing is not None and t < 1:
                for i, p in enumerate(flat):
                    hit, _, _, _ = backing.ray_cast(p + front * axis, -axis)
                    if hit is not None:
                        height[i] = max(height[i], (np.asarray(hit) - center) @ axis + gap)
            rows.append(flat + height[:, None] * axis)

        slot = min(selected, key=lambda f: f.index).material_index
        bmesh.ops.delete(bm, geom=list(selected), context="FACES")
        prev = ring
        for row in rows:
            new = [bm.verts.new(p) for p in row]
            for i in range(len(new)):
                face = bm.faces.new((prev[i - 1], prev[i], new[i], new[i - 1]))
                face.material_index = slot
                face.smooth = True
            prev = new
        bm.verts.index_update()
        rim = [vtx.index for vtx in prev]

        def verify(xyz, tri):
            if backing is not None:
                result = check((name, support), Surface(xyz, tri), support_mesh, "clear", minimum)
                if not result["ok"]:
                    raise ValueError("The result intersects its support or violates minimum clearance. "
                                     "Increase gap or rim resolution")
            return {"rim": rim, "steps": steps, "removed_faces": len(selected), "support": support}

        return publish(bm, name, attributes, verify=verify)
