# SPDX-License-Identifier: GPL-2.0-or-later
"""Matched 8 mm handle test. Run with the installed BlenderCLI from the checkout."""

import json
import sys
from hashlib import sha256
from math import atan2
from pathlib import Path
from time import perf_counter

import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "checks"))
from bl_shape import fit
from bl_shape import panels as shape
from bl_shape.deform import snapshot
from panel_study import inspect, maps, results, source

out = root / "out/surface-optimizer"
out.mkdir(parents=True, exist_ok=True)
digest = sha256(source.read_bytes()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
bpy.context.view_layer.update()
s = snapshot("Bonnet")
p = s.before
pos = [1.815, 0, 0.66]
mid = int(np.linalg.norm(p - pos, axis=1).argmin())
base = np.array([v.co[:] for v in s.obj.data.vertices], dtype="f")
tri = s.tris
edges, counts = np.unique(
    np.sort(np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]]), axis=1), axis=0, return_counts=True
)
boundary = np.unique(edges[counts == 1])
outside = np.linalg.norm(p - p[mid], axis=1) >= 0.32


def others():
    result = {}
    for obj in bpy.context.scene.objects:
        if obj.type == "MESH" and obj.name != "Bonnet":
            data = np.empty(3 * len(obj.data.vertices), dtype="f")
            obj.data.vertices.foreach_get("co", data)
            result[obj.name] = sha256(data.tobytes() + np.array(obj.matrix_world).tobytes()).hexdigest()
    return result


def reset():
    s.obj.data.vertices.foreach_set("co", base.ravel())
    s.obj.data.update()
    bpy.context.view_layer.update()


# Corresponding stations on the two swage centre lines from the model's
# construction chart. This belongs to the fixture, never to the solver.
grid = p.reshape(88, 153, 3)
end = np.array([0, 0.0018, 0.0043, 0.0082])
u = np.r_[end, np.linspace(0.014, 0.986, 80), 1 - end[::-1]]
half = np.r_[np.linspace(0, 0.982, 73), 0.989, 0.994, 0.997, 1]
q = np.r_[-half[:0:-1], half]
charted_v = (0.498 + (0.769 - 0.498) * u[:, None] - 0.00395) * q
station = 0.233 + 0.235 * (2.12 - grid[:, :, 0])
features = ["LeftCrease", "RightCrease"]
crease = []
for group, side in zip(features, (1, -1)):
    ids = (153 * np.arange(len(grid)) + np.argmin(abs(charted_v * side - station), axis=1)).tolist()
    crease.extend(ids)
    s.obj.vertex_groups.new(name=group).add(ids, 1.0, "REPLACE")
views = [
    {"view": [0.42, 0.31, 0.85], "stripe": [0.6, 0.8, 0]},
    {"view": [0.25, -0.45, 1.0], "stripe": [0.9, -0.3, 0.2]},
]

witnesses = others()
inspect("fleet", "Bonnet")
fit(["Bonnet"], [p[mid]], [p[mid] + [0, 0, 0.008]], 0.32, strict=True)
inspect("edit320", "Bonnet")
report = {
    "source_sha256": digest,
    "unchanged_other_meshes": len(witnesses),
    "rim": len(boundary),
    "creases": len(crease),
    "outside": int(outside.sum()),
}
for tag in ("optimized", "protected"):
    reset()
    panel = shape.surface("Bonnet", axis=[0, 0, 1], radius=0.32)
    panel.lock_boundary().constrain_height(position=pos, offset=0.008)
    if tag == "protected":
        panel.preserve_features(features)
    start = perf_counter()
    check = panel.optimize(
        preserve_symmetry=True, preserve_thickness=True, views=views, falloff=0.03, detail=0.95
    )
    check["seconds"] = perf_counter() - start
    edited = snapshot("Bonnet").before
    displacement = np.linalg.norm(edited - p, axis=1)
    check["rim_movement_mm"] = float(displacement[boundary].max() * 1000)
    check["crease_movement_mm"] = float(displacement[crease].max() * 1000)
    check["lift_mm"] = float((edited[mid, 2] - p[mid, 2]) * 1000)
    assert not displacement[outside].any() and not displacement[boundary].any()
    assert abs(check["lift_mm"] - 8) < 0.0001
    if tag == "protected":
        assert not displacement[crease].any()
    check["audit"] = panel.validate()
    assert not any(
        check["audit"][key]
        for key in (
            "boundary_edges",
            "degenerate_triangles",
            "overlap_pairs",
            "inconsistent_edges",
            "overfull_edges",
        )
    )
    assert others() == witnesses
    for key in ("variation_rms", "reflection_rms"):
        assert check["final"][key] < check["constrained"][key]
    report[tag] = check
    inspect(tag, "Bonnet")
    for axis in ("u", "v"):
        assert (
            results[tag]["crown"]["80"][axis]["variation_rms"]
            < results["edit320"]["crown"]["80"][axis]["variation_rms"]
        )

# Neither observer nor stripe were in the training views. Compare derivatives
# of reflection coordinates estimated on an independent regular ray-cast grid.
for key, directions in maps.items():
    z = directions[:23] @ np.array([0.8, 0.6, 0])
    yy, yx = np.gradient(np.gradient(z, 0.005, axis=0), 0.005)
    xx = np.gradient(np.gradient(z, 0.005, axis=1), 0.005, axis=1)
    report.setdefault("held_out_crown_reflection_rms", {})[key] = float(
        np.sqrt(np.mean((xx**2 + 2 * yx**2 + yy**2)[2:-2, 2:-2]))
    )
scores = report["held_out_crown_reflection_rms"]
assert scores["protected"] < scores["edit320"]
dest = out / "Huracan-optimized.blend"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True, copy=True)
bpy.ops.wm.open_mainfile(filepath=str(dest), load_ui=False)
bpy.context.view_layer.update()
assert others() == witnesses
assert sha256(source.read_bytes()).hexdigest() == digest
assert np.array_equal(snapshot("Bonnet").before, edited)
report["reload_error_mm"] = 0
(out / "validation.json").write_text(json.dumps(report, indent=2), encoding="utf8")
(out / "results.json").write_text(json.dumps(results, indent=2), encoding="utf8")
np.savez(out / "reflections.npz", **maps)
print("Optimisation", report["held_out_crown_reflection_rms"], flush=True)

if "--render" in sys.argv:
    sys.path.insert(0, str(root / "examples/cars"))
    import studio

    scene = bpy.context.scene
    cam, floor = studio.setup(scene, 1440, 32)
    options = bpy.context.preferences.addons["cycles"].preferences
    devices = options.get_devices_for_type("OPTIX")
    if any(d.type == "OPTIX" for d in devices):
        options.compute_device_type = "OPTIX"
        for device in devices:
            device.use = device.type == "OPTIX"
        scene.cycles.device = "GPU"
    cam.location = (4.6, -2.38, 2.36)
    cam.data.lens = 64
    floor.rotation_euler.z = atan2(cam.location.x, -cam.location.y)
    studio.aim(cam, (1.76, -0.17, 0.6))
    scene.render.filepath = str(out / "bonnet.png")
    bpy.ops.render.render(write_still=True)
