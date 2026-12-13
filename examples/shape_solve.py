# SPDX-License-Identifier: GPL-2.0-or-later
"""Fit a sphere to two calibrated PNG masks and save the resulting editable mesh."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from bl_shape import match


def mask(path, rx, rz, resolution=512):
    # Two exact orthographic views of the same ellipsoid. Pixel centres
    # map to a four-unit square, with the origin at the image centre.
    x = (np.arange(resolution) + 0.5) * 4 / resolution - 2
    foreground = (x[None, :] / rx) ** 2 + (x[:, None] / rz) ** 2 <= 1
    image = bpy.data.images.new(path.stem, width=resolution, height=resolution, alpha=True)
    try:
        image.pixels.foreach_set(np.repeat(foreground.astype("f").ravel(), 4))
        image.filepath_raw = str(path)
        image.file_format = "PNG"
        image.save()
    finally:
        bpy.data.images.remove(image)


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    views = []
    for name, width, axis in (("front", 1.15, [0.25, 0, 0, 0.5]), ("side", 0.85, [0, 0.25, 0, 0.5])):
        path = out / (name + ".png")
        mask(path, width, 1.2)
        views.append({"image": str(path), "matrix": [axis, [0, 0, -0.25, 0.5], [0, 0, 0, 1]]})
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1)
    obj = bpy.context.object
    report = match([obj.name], views, tolerance=0.35, regularization=0.05)
    bpy.context.view_layer.update()
    report["dimensions"] = list(obj.dimensions)
    (out / "fit.json").write_text(json.dumps(report, indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "fit.blend"))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
