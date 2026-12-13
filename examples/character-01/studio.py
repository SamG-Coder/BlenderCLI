# SPDX-License-Identifier: GPL-2.0-or-later
"""Attach a temporary Cycles portrait studio. Choose a view using the VIEW environment variable."""

import math
import os

import bpy
from mathutils import Vector

s = bpy.context.scene
s.render.use_stamp_filename = False
s.world = bpy.data.worlds.new("Warm neutral")
s.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.36, 0.387, 0.405, 1)
s.world.node_tree.nodes.get("Background").inputs[1].default_value = 0.41


def link(data, p, t):
    o = bpy.data.objects.new(data.name, data)
    s.collection.objects.link(o)
    o.location = p
    o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
    return o


view = os.getenv("VIEW", "full")
views = {
    "full": (0, 0.896, 1.953, 1600, 2400, 0, 0, 100),
    "three": (47, 0.903, 1.984, 1440, 2160, 0, 0.31, 96),
    "back": (151, 0.91, 1.998, 1440, 2160, 0, 0.31, 93),
    "portrait": (7, 1.588, 0.545, 1680, 1920, -0.04, 0.031, 130),
    "face": (0, 1.67, 0.332, 1280, 1440, -0.05, 0.017, 130),
    "profile": (78, 1.655, 0.39, 1440, 1440, -0.021, 0.018, 135),
    "quarter": (-38, 1.656, 0.37, 1440, 1440, -0.041, 0.014, 137),
    "jacket": (-13, 1.244, 0.799, 1536, 1536, -0.032, 0.16, 96),
    "hand": (-39, 0.841, 0.315, 1200, 1400, -0.038, 0.06, 107),
    "boot": (37, 0.182, 0.476, 1880, 1200, -0.079, 0.27, 87),
    "pants": (-20, 0.60, 1.15, 1220, 1790, 0, 0.10, 104),
}
ang, z, h, w, l, y, pitch, lens = views[view]
a = math.radians(ang)
tx = -0.256 if view == "hand" else (-0.008 if view == "full" else 0.004)
cam = bpy.data.cameras.new("Lens")
cam.lens = lens
cam.sensor_fit = "VERTICAL"
cam.sensor_height = 36
cam.clip_start = 0.01
d = h * lens / 36
s.camera = link(cam, (tx + d * math.sin(a), y - d * math.cos(a), z + pitch), (tx, y, z))


def soft(n, p, t, size, power, c, ratio=1):
    l = bpy.data.lights.new(n, "AREA")
    l.energy = power
    l.shape = "RECTANGLE"
    l.size = size
    l.size_y = size * ratio
    l.color = c
    link(l, p, t)


soft("Key", (-1.49, -2.18, 2.65), (0, 0, 1.19), 1.16, 144, (1, 0.886, 0.78), 1.24)
soft("Fill", (1.65, -1.48, 1.83), (0, 0, 1.32), 1.41, 56, (0.77, 0.86, 1), 1.31)
soft("Rim", (1.21, 0.95, 2.29), (0, 0, 1.2), 0.57, 158, (1, 0.78, 0.58), 2.17)
soft("Top", (-0.53, 0.19, 3.62), (0, 0, 0.95), 1.12, 69, (1, 0.94, 0.88))
soft("Catch", (0.12, -2.55, 1.98), (0, 0, 1.48), 0.41, 15, (1, 0.92, 0.83))
# Curved cyclorama, with its wall centred behind the subject for any azimuth.
rows = [(-9, -0.0004), (1.25, -0.0004)]
for i in range(1, 25):
    q = i * math.pi / 48
    rows.append((1.25 + 1.42 * math.sin(q), 1.42 * (1 - math.cos(q)) - 0.0004))
rows.append((2.67, 11))
v = [
    (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z)
    for y, z in rows
    for x in [-12, 12]
]
f = [(i, i + 1, i + 3, i + 2) for i in range(0, len(v) - 2, 2)]
m = bpy.data.meshes.new("Seamless")
m.from_pydata(v, [], f)
for fa in m.polygons:
    fa.use_smooth = True
o = bpy.data.objects.new("Seamless", m)
s.collection.objects.link(o)
ma = bpy.data.materials.new("Paper")
ps = ma.node_tree.nodes.get("Principled BSDF")
ps.inputs["Base Color"].default_value = (0.44, 0.396, 0.37, 1)
ps.inputs["Roughness"].default_value = 0.91
ps.inputs["Emission Color"].default_value = (0.32, 0.294, 0.285, 1)
ps.inputs["Emission Strength"].default_value = 0.58
o.data.materials.append(ma)
s.render.engine = "CYCLES"
s.render.resolution_x = w
s.render.resolution_y = l
s.render.resolution_percentage = int(os.getenv("SCALE", "100"))
s.cycles.samples = int(os.getenv("SPP", "40"))
s.cycles.max_bounces = 7
s.cycles.use_denoising = True
s.cycles.adaptive_threshold = 0.009
s.view_settings.exposure = -0.61
