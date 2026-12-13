# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare matched, vehicle-local inspection windows on the two editable car scenes."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "scripts/modules"))
from bl_shape import fairness, fit
from bl_shape.deform import Batch, snapshot
from bl_shape.variation import profiles, sample

out = root / "out/panel-study"
out.mkdir(parents=True, exist_ok=True)
source = root / "out/cars/huracan/huracan.blend"
configs = {
    "crown": ([1.50, 0.015, 1.2], [0.535, 0, 0], [0, 0.15, 0], [108, 31]),
    "ridge": ([1.50, 0.195, 1.2], [0.535, 0, 0], [0, 0.22, 0], [108, 45]),
}
results, maps = {}, {}


def inspect(tag, name):
    row = results[tag] = {}
    for location, (origin, u, v, size) in configs.items():
        row[location] = {
            str((window - 1) * 5): fairness(name, origin, u, v, 1.1, resolution=size, window=window)
            for window in (13, 17, 21)
        }
        # Double the ray density while keeping the 80 mm physical window.
        row[location]["80_dense"] = fairness(
            name, origin, u, v, 1.1, resolution=[2 * n - 1 for n in size], window=33
        )
    h, step, frame = sample(name, [1.50, 0.015, 1.2], [0.535, 0, 0], [0, 0.40, 0], (108, 81), 1.1)
    _, _, p, q = profiles(h, step, 17)
    normal = frame[2] - p[..., None] * frame[0] - q[..., None] * frame[1]
    normal /= np.linalg.norm(normal, axis=-1, keepdims=True)
    # Orthographic observer, virtual environment at infinity. No painted stripes.
    view = np.array([0.70, -0.26, 0.67])
    view /= np.linalg.norm(view)
    refl = 2 * normal * (normal @ view)[..., None] - view
    maps[tag] = refl
    assert np.max(abs(np.linalg.norm(refl, axis=-1) - 1)) < 1.0e-10
    print(
        tag,
        [
            [round(row[k][str(w)][axis]["variation_rms"], 3) for axis in ("u", "v")]
            for k in configs
            for w in (60, 80, 100)
        ],
        flush=True,
    )


if __name__ == "__main__":
    bpy.ops.wm.open_mainfile(filepath=str(root / "out/lamborghini_agent/Huracan_EVO.blend"), load_ui=False)
    half = max(
        (o for o in bpy.context.scene.objects if o.name.startswith("Front bonnet,")),
        key=lambda obj: -sum(p[1] for p in obj.bound_box),
    )
    half.matrix_world = Matrix.Rotation(np.pi, 4, "Z") @ half.matrix_world
    bpy.context.view_layer.update()
    inspect("original", half.name)
    for tag, radius in [
        ("fleet", None),
        ("edit230", 0.23),
        ("edit320", 0.32),
        ("disk230", 0.23),
        ("disk320", 0.32),
    ]:
        bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
        bpy.context.view_layer.update()
        if radius:
            state = snapshot("Bonnet")
            p = state.before
            mid = np.linalg.norm(p - [1.815, 0, 0.66], axis=1).argmin()
            target = p[mid] + [0.0, 0.0, 0.008]
            if tag.startswith("disk"):
                # A controlled comparison with a single handle. The radial trial function
                # comes from a flat, clamped disk. Use the same ambient chord distance
                # as fit() on the real lid, without implying a global surface solution.
                batch = Batch(["Bonnet"])
                r = np.minimum(1.0, np.linalg.norm(p - p[mid], axis=1) / radius)
                q = r**2
                logq = np.log(q, out=np.zeros_like(q), where=q > 0.0)
                weight = 1.0 - 4.0 * q + q * q * (3.0 - 2.0 * logq)
                batch["Bonnet"].xyz += weight[:, None] * (target - p[mid])
                batch.commit(True)
            else:
                fit(["Bonnet"], [p[mid]], [target], radius, strict=True)
            move = snapshot("Bonnet").before - p
            assert abs(move[mid, 2] - 0.008) < 1e-7
            tris = state.tris
            edges = np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
            unique, count = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
            assert not move[unique[count == 1]].any()
        inspect(tag, "Bonnet")
    (out / "results.json").write_text(json.dumps(results, indent=2), encoding="utf8")
    np.savez(out / "reflections.npz", **maps)
