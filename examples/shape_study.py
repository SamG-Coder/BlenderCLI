# SPDX-License-Identifier: GPL-2.0-or-later
"""Render static studio views of the procedural head without external assets."""

import sys
from pathlib import Path

import bpy
from bl_shape import command
from mathutils import Vector


def render(out, name="Head", size=1000):
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = scene.render.resolution_y = size
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.world = bpy.data.worlds.new("Dark studio")
    scene.world.color = (0.035, 0.046, 0.066)
    if scene.world.node_tree:
        bg = scene.world.node_tree.nodes.get("Background")
        bg.inputs[0].default_value = (*scene.world.color, 1.0)

    def matte(label, rgb):
        mat = bpy.data.materials.new(label)
        if not mat.node_tree:
            mat.use_nodes = True
        mat.diffuse_color = (*rgb, 1.0)
        principled = mat.node_tree.nodes.get("Principled BSDF")
        principled.inputs["Base Color"].default_value = (*rgb, 1.0)
        principled.inputs["Roughness"].default_value = 0.59
        return mat

    clay = matte("Stoneware", (0.52, 0.36, 0.255))
    for key in (name, name + ".Eye.L", name + ".Eye.R"):
        bpy.data.objects[key].data.materials.append(clay)
    target = Vector((0, -0.004, -0.022))
    cam = bpy.data.cameras.new("Study")
    ob = bpy.data.objects.new(cam.name, cam)
    scene.collection.objects.link(ob)
    scene.camera = ob
    cam.type = "ORTHO"
    cam.ortho_scale = 0.309
    for i, (xyz, power, diameter) in enumerate(
        [((-0.27, -0.47, 0.46), 6.2, 0.30), ((0.57, -0.38, 0.11), 2.7, 0.50), ((0.3, 0.34, 0.38), 9.4, 0.28)]
    ):
        light = bpy.data.lights.new(f"Studio {i}", "AREA")
        light.energy, light.shape, light.size = power, "DISK", diameter
        lamp = bpy.data.objects.new(light.name, light)
        scene.collection.objects.link(lamp)
        lamp.location = target + Vector(xyz)
        lamp.rotation_euler = (target - lamp.location).to_track_quat("-Z", "Y").to_euler()
    for label, delta in [("front", (0, -1, 0)), ("profile", (1, 0, 0)), ("angle", (0.57, -0.92, 0.06))]:
        ob.location = target + Vector(delta)
        ob.rotation_euler = (target - ob.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(out / (label + ".png"))
        if label == "angle":
            bpy.ops.wm.save_as_mainfile(filepath=str(out / "head.blend"))
        bpy.ops.render.render(write_still=True)

    # Draw the real cage on a disposable copy, leaving the saved source untouched.
    item = bpy.data.objects[name]
    display = item.copy()
    scene.collection.objects.link(display)
    item.hide_render = True
    try:
        display.data = item.data.copy()
        display.data.materials.append(matte("Edge lines", (0.02, 0.025, 0.034)))
        wire = display.modifiers.new("Cage", "WIREFRAME")
        wire.use_replace = False
        wire.use_even_offset = False
        wire.material_offset = 1
        wire.thickness = 0.000062
        wire.offset = 1.0
        cam.ortho_scale = 0.117
        detail = Vector((0.012, -0.083, -0.021))
        ob.location = detail + Vector((0.28, -1, 0.01))
        ob.rotation_euler = (detail - ob.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(out / "topology.png")
        bpy.ops.render.render(write_still=True)
    finally:
        cage = display.data
        bpy.data.objects.remove(display, do_unlink=True)
        if cage.users == 0:
            bpy.data.meshes.remove(cage)
        item.hide_render = False


if __name__ == "__main__":
    dest = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("out/shape/studio")
    if "Head" not in bpy.data.objects:
        command("human", "head", {"seed": int(sys.argv[2])} if len(sys.argv) > 2 else {})
    render(dest)
