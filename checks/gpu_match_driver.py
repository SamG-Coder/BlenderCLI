# SPDX-License-Identifier: GPL-2.0-or-later
"""Run by gpu_match.py in the chosen application."""
import bpy
import os
from pathlib import Path
import runpy
import time
import json

runpy.run_path(str(Path(os.environ["CAR_PATH"])/"model.py"), run_name="__main__")
scene = bpy.context.scene
result = Path(os.environ["CAR_TIMES"])
r = scene.render
r.filepath = str(result.with_suffix(".png"))
assert (r.resolution_x,r.resolution_y,r.resolution_percentage)==(1536,1024,100)
assert scene.cycles.samples == 16 and scene.cycles.use_denoising
prefs = bpy.context.preferences.addons["cycles"].preferences
t = time.perf_counter()
if os.environ["CAR_BUILD"] == "normal":
    prefs.compute_device_type = "OPTIX"
    prefs.refresh_devices()
    for d in prefs.devices:
        d.use = d.type == "OPTIX"
    scene.cycles.device = "GPU"
    scene.cycles.denoising_use_gpu = True
    r.use_persistent_data = True
times = []
for i in range(4):
    if i:
        t = time.perf_counter()
    assert bpy.ops.render.render(write_still=True) == {"FINISHED"}
    times.append(round((time.perf_counter()-t)*1000,3))
assert prefs.compute_device_type == "OPTIX" and scene.cycles.device == "GPU"
assert scene.cycles.denoising_use_gpu and r.use_persistent_data
enabled = [d.name for d in prefs.devices if d.use and d.type=="OPTIX"]
assert enabled
result.write_text(json.dumps(dict(times_ms=times, devices=enabled, denoiser=scene.cycles.denoiser,
                                  version=bpy.app.version_string)))
