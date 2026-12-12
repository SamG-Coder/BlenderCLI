# SPDX-License-Identifier: GPL-2.0-or-later
"""Blender side of the reference car comparison. Do not alter either saved model."""
import json
import os
from pathlib import Path
import runpy
import time
import bpy

folder = Path(os.environ["CAR_PATH"])
output = Path(os.environ["CAR_RESULT"])
start = time.perf_counter()
runpy.run_path(str(folder / "model.py"), run_name="__main__")
bpy.context.view_layer.update()
built = time.perf_counter()
s = bpy.context.scene
r = s.render
assert s.camera and len(s.objects) > 10
result = dict(build_ms=round(1000*(built-start), 3), version=bpy.app.version_string,
              objects=len(s.objects), meshes=sum(o.type == "MESH" for o in s.objects))
if os.environ.get("CAR_MASK") == "yes":
    # Exclude studio floors and large reflection cards. Models are in metres.
    hidden = []
    for ob in s.objects:
        if ob.type in {"MESH", "CURVE", "SURFACE"} and (
                max(ob.dimensions) > 7 or not ob.visible_camera):
            ob.hide_render = True
            hidden.append(ob.name)
    result["hidden"] = hidden
    r.engine = "BLENDER_WORKBENCH"
    r.film_transparent = True
    r.resolution_x, r.resolution_y, r.resolution_percentage = 1536, 1024, 100
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.filepath = str(folder / "silhouette.png")
    bpy.ops.render.render(write_still=True)
output.write_text(json.dumps(result))
