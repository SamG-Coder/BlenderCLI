# SPDX-License-Identifier: GPL-2.0-or-later
"""Constraint-based modelling commands for BlenderCLI and direct Python."""

from .geometry import LandmarkField, blend, loft, patch, profile, quads

__all__ = ("LandmarkField", "blend", "command", "fit", "loft", "make_mesh", "patch", "profile", "quads")


def make_mesh(name, xyz, faces):
    import bpy
    import numpy as np

    if not isinstance(name, str) or not name or name in bpy.data.objects or len(name.encode()) > 63:
        raise ValueError("Give the mesh a new name of 1..63 UTF-8 bytes")
    from .geometry import points

    xyz = points(xyz, minimum=3)
    if not len(faces) or abs(xyz).max() > np.finfo(np.float32).max:
        raise ValueError("A mesh needs faces and representable coordinates")
    mesh = bpy.data.meshes.new(name)
    try:
        if isinstance(faces, np.ndarray) and faces.ndim == 2 and faces.shape[1] == 4:
            # Internally generated quads have constant stride. Skip per-face Python conversion.
            if faces.dtype.kind not in "iu" or faces.min() < 0 or faces.max() >= len(xyz):
                raise ValueError("Quad indices must refer to supplied vertices")
            mesh.vertices.add(len(xyz))
            mesh.loops.add(faces.size)
            mesh.polygons.add(len(faces))
            mesh.vertices.foreach_set("co", np.ascontiguousarray(xyz, dtype="f").ravel())
            mesh.loops.foreach_set("vertex_index", np.ascontiguousarray(faces, dtype="i").ravel())
            mesh.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4, dtype="i"))
            mesh.update(calc_edges=True)
            smooth = np.ones(len(faces), dtype=bool)
        else:
            if any(len(polygon) < 3 for polygon in faces):
                raise ValueError("A polygon requires three or more vertices")
            indices = np.concatenate(faces)
            if indices.dtype.kind not in "iu" or indices.min() < 0 or indices.max() >= len(xyz):
                raise ValueError("Polygon indices must refer to supplied vertices")
            mesh.from_pydata(xyz.tolist(), [], faces)
            smooth = np.fromiter((len(f) <= 4 for f in faces), dtype=bool)
        if mesh.validate(clean_customdata=False):
            raise ValueError("Invalid shape topology")
        mesh.polygons.foreach_set("use_smooth", smooth)
        mesh.update()
        obj = bpy.data.objects.new(name, mesh)
        bpy.context.scene.collection.objects.link(obj)
        return obj
    except Exception:
        bpy.data.meshes.remove(mesh, do_unlink=True)
        raise


def fit(objects, source, target, radius, pins=(), mirror=False):
    """Solve a single smooth world-space field for one or more independent meshes."""
    import bpy
    import numpy as np

    from .audit import coordinates

    if bpy.context.mode != "OBJECT":
        raise ValueError("Fit requires Object Mode")
    if not isinstance(objects, list) or not objects or len(objects) != len(set(objects)):
        raise ValueError("Expected a nonempty list of distinct mesh names")
    field = LandmarkField(source, target, radius, pins, mirror)
    pending = []
    minimum = field.check_centers()
    total, peak = 0, 0.0
    bpy.context.view_layer.update()
    for name in objects:
        obj = bpy.context.scene.objects[name]
        if obj.type != "MESH" or obj.data.shape_keys or obj.data.users > 1 or not obj.data.is_editable:
            raise ValueError(f"{name} requires an editable single-user mesh without shape keys")
        matrix = np.array(obj.matrix_world)
        inverse = np.linalg.inv(matrix)
        before = coordinates(obj.data, matrix)
        after = field(before)
        minimum = min(minimum, field.min_determinant(before))
        peak = max(peak, float(np.linalg.norm(after - before, axis=1).max()))
        total += len(before)
        local = after @ inverse[:3, :3].T + inverse[:3, 3]
        coords = np.ascontiguousarray(local, dtype="f").ravel()
        if not np.isfinite(coords).all():
            raise ValueError(f"Non-finite coordinates for {name}")
        pending.append((obj.data, coords))
    if not np.isfinite(minimum) or minimum <= 0.01:
        raise ValueError("Field folds or collapses at a sample. Increase radius or reduce displacement.")
    for mesh, data in pending:
        mesh.vertices.foreach_set("co", data)
        mesh.update()
    return {
        "objects": objects,
        "vertices": total,
        "max_move": peak,
        "minimum_sampled_determinant": minimum,
        "landmark_error": float(abs(field(source) - target).max()),
    }


SHAPES = {
    "loft": {
        "name": "Hull",
        "sections": [[0, 1, -1, 1], [2, 0.8, -1, 0.7]],
        "segments": 64,
        "steps": 6,
        "exponent": 2,
        "cap": True,
    },
    "patch": {
        "name": "Panel",
        "bottom": [[0, 0, 0], [1, 0, 0]],
        "top": [[0, 1, 0], [1, 1, 0]],
        "left": [[0, 0, 0], [0, 0.5, 0.2], [0, 1, 0]],
        "right": [[1, 0, 0], [1, 1, 0]],
        "u": 16,
        "v": 16,
    },
    "blend": {
        "name": "Shoulder",
        "start": [[0, 0, 0], [1, 0, 0]],
        "end": [[0, 1, 1], [1, 1, 1]],
        "before": [[0, -1, 0], [1, -1, 0]],
        "after": [[0, 1, 2], [1, 1, 2]],
        "steps": 12,
        "tension": 1,
        "closed": False,
    },
    "fit": {
        "objects": ["Hull"],
        "source": [[1, 0, 0]],
        "target": [[1.1, 0, 0]],
        "pins": [[0, 0, 0]],
        "radius": 1,
        "mirror": True,
    },
    "audit": {"name": "Hull", "intersections": True},
    "section": {"name": "Hull", "axis": "Z", "at": [0.1, 1, 1.9]},
    "gap": {"source": "Hull", "target": "Panel"},
}


def command(group, action, options=None):
    options = {} if options is None else options
    if not isinstance(options, dict):
        raise TypeError("Expected a JSON object")
    if group not in ("human", "shape"):
        raise ValueError("Expected human or shape")
    if group == "human":
        from .head import HELP, head

        if action == "help":
            return HELP
        if action == "head":
            return head(**options)
        raise ValueError("Use human help for available commands")
    if action == "help":
        return SHAPES
    if action in ("loft", "patch", "blend"):
        name, args = options.get("name", action.title()), options.copy()
        args.pop("name", None)
        xyz, faces = {"loft": loft, "patch": patch, "blend": blend}[action](**args)
        obj = make_mesh(name, xyz, faces)
        return {"name": obj.name, "vertices": len(xyz), "faces": len(faces)}
    if action == "fit":
        return fit(**options)
    if action == "section":
        from .audit import section

        return section(**options)
    if action in ("audit", "gap"):
        from .audit import gap, measure

        return (measure if action == "audit" else gap)(**options)
    raise ValueError("Use shape help for available commands")
