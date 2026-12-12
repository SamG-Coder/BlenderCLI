# SPDX-License-Identifier: GPL-2.0-or-later
"""Run from the checkout with install/blender.exe open out/coupe.blend cycles scene run checks/cycles_profile.py."""
from pathlib import Path
from statistics import median
import json
import time
import bpy

folder = Path("out/cycles").resolve()
folder.mkdir(exist_ok=True, parents=True)
s = bpy.context.scene
r, c = s.render, s.cycles
r.engine = "CYCLES"
r.resolution_x, r.resolution_y, r.resolution_percentage = 720, 450, 100
r.image_settings.file_format = "PNG"
c.samples = 8
c.seed = 0
pref = bpy.context.preferences.addons["cycles"].preferences
results = {}


def measure(name, gpu=False, denoise="cpu", cache=False, write=True, compression=15):
    c.device = 'GPU' if gpu else 'CPU'
    c.use_denoising = denoise != "off"
    c.denoiser = 'OPTIX' if denoise == "optix" else 'OPENIMAGEDENOISE'
    c.denoising_use_gpu = denoise in {"gpu", "optix"}
    r.use_persistent_data = cache
    r.filepath = str(folder / (name + ".png"))
    r.image_settings.compression = compression
    times = []
    for i in range(6):
        start = time.perf_counter()
        status = bpy.ops.render.render(write_still=write)
        times.append(round((time.perf_counter()-start)*1000, 3))
        if status != {'FINISHED'}:
            raise RuntimeError((status, name))
    if write and not Path(r.filepath).is_file():
        raise RuntimeError(name)
    results[name] = dict(ms=times, warm=median(times[1:]), gpu=gpu, denoise=denoise,
                         persistent=cache, write=write, compression=compression)
    (folder / "profile.json").write_text(json.dumps(results, indent=2))
    print(name, times[0], median(times[1:]), flush=True)


measure("cpu")
measure("cpu_nowrite", write=False)
measure("cpu_raw", denoise="off", write=False)
measure("cpu_cached", cache=True)
pref.compute_device_type = "OPTIX"
pref.refresh_devices()
for device in pref.devices:
    device.use = device.type == "OPTIX"
print([(d.type, d.name) for d in pref.devices if d.use], flush=True)
if not any(d.use for d in pref.devices):
    raise RuntimeError("OptiX unavailable")
measure("optix_cpu", True)
measure("optix_oidn", True, "gpu")
measure("optix_cached", True, "gpu", True)
measure("optix_nowrite", True, "gpu", True, False)
measure("optix_raw", True, "off", True, False)
measure("optix_fast_png", True, "gpu", True, True, 0)
measure("optix_denoiser", True, "optix", True, True, 0)
