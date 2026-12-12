# SPDX-License-Identifier: GPL-2.0-or-later
"""Install test. Run blender.exe checks/shape_sweep.py [output.json] [seed-count]."""

import hashlib
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from bl_shape.audit import gap, measure
from bl_shape.head import NAMES, head


def topology(mesh):
    loops = np.empty(len(mesh.loops), dtype="i")
    mesh.loops.foreach_get("vertex_index", loops)
    return hashlib.sha256(loops.tobytes()).hexdigest()


def run(count):
    cases = [{"shape": {key: value for key in NAMES}} for value in (-1, 0, 1)]
    cases.extend({"seed": i} for i in range(count))
    records = []
    signature = None
    for params in cases:
        start = time.perf_counter()
        result = head(**params)
        elapsed = (time.perf_counter() - start) * 1000
        report = measure("Head", intersections=True)
        key = topology(bpy.data.objects["Head"].data)
        if signature is None:
            signature = key
        bad = [
            k
            for k in (
                "unused_vertices",
                "wire_edges",
                "boundary_edges",
                "overfull_edges",
                "inconsistent_edges",
                "degenerate_triangles",
                "overlap_pairs",
            )
            if report[k] != 0
        ]
        if (
            bad
            or key != signature
            or report["components"] != 1
            or report["faces"] != report["quads"]
            or report.get("signed_volume", 0) <= 0
            or report["vertices"] - report["edges"] + report["faces"] != 2
        ):
            raise RuntimeError((params, bad, report))
        left, right = [gap("Head", k) for k in result["objects"][1:]]
        if left["overlap_pairs"] or right["overlap_pairs"]:
            raise RuntimeError((params, left, right))
        eye_gap = min(m["min_median_max"][0] for m in [left, right]) * 1000
        records.append(
            {
                "params": params,
                "build_ms": round(elapsed, 3),
                "dimensions": report["size"],
                "head_overlap_pairs": report["overlap_pairs"],
                "eye_overlap_pairs": left["overlap_pairs"] + right["overlap_pairs"],
                "closest_sample_mm": eye_gap,
            }
        )
        for name in result["objects"][::-1]:
            item = bpy.data.objects[name]
            mesh = item.data
            bpy.data.objects.remove(item, do_unlink=True)
            bpy.data.meshes.remove(mesh)
    return {
        "cases": len(records),
        "head_topology_sha256": signature,
        "vertices": report["vertices"],
        "quads": report["quads"],
        "minimum_sampled_eye_gap_mm": min(r["closest_sample_mm"] for r in records),
        "median_head_build_ms": float(np.median([r["build_ms"] for r in records])),
        "records": records,
    }


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "out/shape/sweep.json")
    data = run(int(sys.argv[2]) if len(sys.argv) > 2 else 64)
    out.parent.mkdir(exist_ok=True, parents=True)
    out.write_text(json.dumps(data, indent=2), encoding="utf8")
    print({k: v for k, v in data.items() if k != "records"})
