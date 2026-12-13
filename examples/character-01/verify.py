# SPDX-License-Identifier: GPL-2.0-or-later
"""Reopen the saved file and run the same evaluated surface checks as shape audit."""

import json
from pathlib import Path

import bpy
import numpy as np
from bl_shape.audit import coordinates, measure

scene = bpy.context.scene
out = Path(bpy.data.filepath).parent
rows = []
points = []
failures = []
deps = bpy.context.evaluated_depsgraph_get()
for x in scene.objects:
    ev = x.evaluated_get(deps)
    if x.type == "CURVES":
        p = np.empty(len(ev.data.points) * 3, dtype="f")
        ev.data.attributes["position"].data.foreach_get("vector", p)
        world = np.array(ev.matrix_world)
        p = p.reshape(-1, 3) @ world[:3, :3].T + world[:3, 3]
        points.extend([p.min(0), p.max(0)])
    else:
        d = ev.to_mesh()
        if d and len(d.vertices) > 0:
            p = coordinates(d, ev.matrix_world)
            points.extend([p.min(0), p.max(0)])
        ev.to_mesh_clear()
    if x.type != "MESH":
        continue
    report = measure(x.name, True)
    rows.append(report)
    issues = {
        k: report[k]
        for k in [
            "overlap_pairs",
            "overfull_edges",
            "inconsistent_edges",
            "degenerate_triangles",
            "unused_vertices",
            "wire_edges",
        ]
        if report[k]
    }
    if report.get("signed_volume", 0) < 0:
        issues["volume"] = report["signed_volume"]
    if issues:
        failures.append([x.name, issues])
        print(x.name, issues, report.get("first_overlap_center", ""), flush=True)
lower = np.min(points, axis=0)
upper = np.max(points, axis=0)
summary = {
    "minimum": lower.tolist(),
    "maximum": upper.tolist(),
    "size": (upper - lower).tolist(),
    "meshes": len(rows),
    "vertices_evaluated": sum(q["vertices"] for q in rows),
    "faces_evaluated": sum(q["faces"] for q in rows),
    "objects": len(scene.objects),
    "hair_curves": sum(len(o.data.curves) for o in scene.objects if o.type == "CURVES"),
    "studio_objects": sum(o.type in ("CAMERA", "LIGHT") for o in scene.objects),
    "images": len([i for i in bpy.data.images if i.filepath]),
    "issues": len(failures),
}
print(summary)
(out / "audit.json").write_text(json.dumps({"summary": summary, "issues": failures, "rows": rows}, indent=2))
