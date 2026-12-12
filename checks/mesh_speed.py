# SPDX-License-Identifier: GPL-2.0-or-later
"""Run via blender run checks/mesh_speed.py to compare equivalent flat-shading writes."""
import bpy
import json
from statistics import median
from time import perf_counter
from pathlib import Path

mesh = bpy.data.meshes.new("Grid")
stride = 321
mesh.from_pydata([(i % stride, i // stride, 0) for i in range(stride*stride)], [],
                 [(i,i+1,i+1+stride,i+stride) for i in range(stride*(stride-1))
                  if (i+1) % stride], shade_flat=False)
data = mesh.attributes.new("sharp_face","BOOLEAN","FACE").data
size = len(data)
zero = memoryview(bytes(size)).cast("?")
test = memoryview(bytearray(size)).cast("?")
times = {"loop": [], "bulk": []}
for i in range(10):
    for variant in (times if i%2 == 0 else reversed(times)):
        data.foreach_set("value",zero)
        start = perf_counter()
        if variant == "loop":
            for value in mesh.attributes["sharp_face"].data:
                value.value = True
        else:
            mesh.shade_flat()
        times[variant].append(round((perf_counter()-start)*1000,4))
        data.foreach_get("value",test)
        assert all(test)
print(size, {k:median(v) for k,v in times.items()})
Path("out").mkdir(exist_ok=True)
Path("out/flat-shading.json").write_text(json.dumps(times,indent=2))
