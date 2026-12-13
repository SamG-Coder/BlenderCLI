# SPDX-License-Identifier: GPL-2.0-or-later
"""Edit a sleeve, its trim and a reduced mesh in one BlenderCLI session."""

import json
from pathlib import Path
import sys

import bpy
import bl_shape as shape


def sleeve(name, radius):
    stations = [[z, r, -r, r] for z, r in [(0, 0.8), (0.35, 0.83), (1, radius), (1.65, 0.83), (2, 0.8)]]
    return shape.make_mesh(name, *shape.loft(stations, steps=8, segments=64, cap=False))


def main(output):
    output.mkdir(parents=True, exist_ok=True)
    sleeve("Sleeve", 1)
    # Aligned examples share indices with the part under construction.
    examples = [sleeve("Narrow", 0.9), sleeve("Wide", 1.2)]
    shape.tape("Sleeve", "middle", at=0.975, recut=True)
    shape.tape("Sleeve", "lower", at=0.36)
    trim = [[0.94, 1.025, -1.025, 1.025], [1, 1.032, -1.032, 1.032], [1.06, 1.025, -1.025, 1.025]]
    shape.make_mesh("Band", *shape.loft(trim, steps=3, segments=64, cap=False))
    report = {
        "bound": shape.bind("Sleeve", "Band", max_distance=0.04),
        "lod": shape.lod("Sleeve", "Sleeve.Low", ratio=0.3),
    }
    edit = dict(followers=["Band", "Sleeve.Low"], check_pairs=[["Sleeve", "Band"]])
    report["morph"] = shape.morph(
        "Sleeve",
        regions=[{"examples": [o.name for o in examples]}],
        targets={"middle": 6.7},
        tolerance=1e-5,
        **edit,
    )
    for obj in examples:
        bpy.data.meshes.remove(obj.data, do_unlink=True)

    # The second step retains the measured centre and changes the lower material path.
    goals = {"middle": 6.7, "lower": 5.32}
    report["resize"] = shape.resize("Sleeve", goals, radius=0.8, tolerance=1e-5, **edit)
    for label, target in goals.items():
        if abs(shape.tape("Sleeve", label)["length"] - target) > 1e-5:
            raise RuntimeError(f"Stored {label} measurement missed its target")
    low = bpy.data.objects["Sleeve.Low"]
    low.hide_set(True)
    low.hide_render = True
    bpy.ops.wm.save_as_mainfile(filepath=str(output / "assembly.blend"))
    (output / "assembly.json").write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
