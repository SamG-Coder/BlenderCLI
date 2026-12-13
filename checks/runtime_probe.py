# SPDX-License-Identifier: GPL-2.0-or-later
"""Run via blender.exe checks/runtime_probe.py <directory> [render engine].

Compare registry.json and scene.json across two clean installations. Render separately
so that unsupported offscreen devices cannot mask the registry and I/O checks.
"""

import hashlib
import importlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

out = Path(sys.argv[1]).resolve()
out.mkdir(exist_ok=True, parents=True)


def save(file, values):
    (out / file).write_text(json.dumps(values, sort_keys=True, indent=1) + "\n", encoding="utf8")


def signature(rna):
    return [[p.identifier, p.type, p.is_array if hasattr(p, "is_array") else False] for p in rna.properties]


def registry():
    ops = {}
    for module in dir(bpy.ops):
        group = getattr(bpy.ops, module)
        for op in dir(group):
            op_type = getattr(group, op).get_rna_type()
            ops[op_type.identifier] = signature(op_type)
    types = {}
    for name in dir(bpy.types):
        cls = getattr(bpy.types, name)
        if hasattr(cls, "bl_rna"):
            types[name] = signature(cls.bl_rna)
    options = bpy.app.build_options
    build = {key: getattr(options, key) for key in dir(options) if isinstance(getattr(options, key), bool)}
    values = {
        "ops": ops,
        "types": types,
        "options": build,
        "addons": sorted(bpy.context.preferences.addons.keys()),
        "layouts": sorted((screen.name, sorted(a.type for a in screen.areas)) for screen in bpy.data.screens),
    }
    save("registry.json", values)
    print("Registry", len(ops), "operators", len(types), "RNA classes", len(build), "options", flush=True)


def scene_setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add()
    obj = bpy.context.object
    modifier = obj.modifiers.new("Surface", "SUBSURF")
    modifier.levels = modifier.render_levels = 2
    mat = bpy.data.materials.new("Probe")
    nt = mat.node_tree
    shader = nt.nodes.get("Principled BSDF")
    node = nt.nodes.new("ShaderNodeMath")
    node.operation = "MULTIPLY"
    node.inputs[0].default_value = 0.35
    node.inputs[1].default_value = 0.6
    nt.links.new(node.outputs[0], shader.inputs["Roughness"])
    shader.inputs["Base Color"].default_value = (0.2, 0.4, 0.6, 1)
    obj.data.materials.append(mat)
    bpy.ops.object.camera_add(location=(0, 0, 5))
    scene = bpy.context.scene
    scene.camera = bpy.context.object
    bpy.ops.object.light_add(type="AREA", location=(0, 0, 3))
    bpy.context.object.data.energy = 140
    bpy.context.object.data.shape = "DISK"
    return scene


def boolean_volume():
    """Exercise the exact GMP path as well as the Manifold library."""
    import bmesh

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add()
    obj = bpy.context.object
    bpy.ops.mesh.primitive_cube_add(location=(1, 0, 0), scale=(1, 2, 2))
    cutter = bpy.context.object
    modifier = obj.modifiers.new("Difference", "BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.object = cutter
    result = {}
    for solver in ("FLOAT", "EXACT", "MANIFOLD"):
        modifier.solver = solver
        deps = bpy.context.evaluated_depsgraph_get()
        evaluated = obj.evaluated_get(deps)
        bm = bmesh.new()
        try:
            bm.from_mesh(evaluated.data)
            volume = bm.calc_volume(signed=True)
            assert all(edge.is_manifold for edge in bm.edges) and abs(volume - 4.0) < 1e-4
            result[solver] = round(volume, 5)
        finally:
            bm.free()
    return result


def probe_files():
    scene_setup()
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "roundtrip.blend"))
    bpy.ops.wm.open_mainfile(filepath=str(out / "roundtrip.blend"), load_ui=True)
    obj = bpy.data.objects["Cube"]
    ev = obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    surface = np.empty(len(ev.data.vertices) * 3, dtype="f")
    ev.data.vertices.foreach_get("co", surface)
    assert surface.size > 24 and np.isfinite(surface).all()
    assert obj.data.materials[0].node_tree.nodes["Math"].operation == "MULTIPLY"
    result = {
        "vertices": surface.size // 3,
        "geometry": hashlib.sha256(surface).hexdigest(),
        "screens": sorted(s.name for s in bpy.data.screens),
    }
    for module in (
        "MaterialX",
        "pxr.Usd",
        "OpenImageIO",
        "PyOpenColorIO",
        "openvdb",
        "opentimelineio",
        "aud",
    ):
        try:
            importlib.import_module(module)
        except ImportError as exc:
            result[module] = str(exc)
        else:
            result[module] = True
    for suffix, export, load, options in (
        (
            "glb",
            bpy.ops.export_scene.gltf,
            bpy.ops.import_scene.gltf,
            {"export_draco_mesh_compression_enable": True},
        ),
        ("fbx", bpy.ops.export_scene.fbx, bpy.ops.import_scene.fbx, {}),
        ("usd", bpy.ops.wm.usd_export, bpy.ops.wm.usd_import, {}),
        ("obj", bpy.ops.wm.obj_export, bpy.ops.wm.obj_import, {}),
    ):
        file = str(out / ("probe." + suffix))
        assert "FINISHED" in export(filepath=file, **options)
        assert Path(file).stat().st_size > 24
        bpy.ops.wm.read_factory_settings(use_empty=True)
        assert "FINISHED" in load(filepath=file)
        result[suffix] = sorted(len(o.data.vertices) for o in bpy.context.scene.objects if o.type == "MESH")
        assert result[suffix]
        bpy.ops.wm.open_mainfile(filepath=str(out / "roundtrip.blend"))
    result["boolean_volumes"] = boolean_volume()
    save("scene.json", result)
    print(result, flush=True)


def render(engine):
    scene = scene_setup()
    if engine == "CYCLES_CPU":
        import _bl_cli

        _bl_cli.cycles("CPU")
    else:
        scene.render.engine = engine
    scene.render.resolution_x = scene.render.resolution_y = 96
    scene.render.resolution_percentage = 100
    if engine.startswith("CYCLES"):
        scene.cycles.samples = 4
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.render.image_settings.file_format = "OPEN_EXR"
    scene.render.filepath = str(out / (engine + ".exr"))
    assert "FINISHED" in bpy.ops.render.render(write_still=True)
    data = bpy.data.images.load(scene.render.filepath)
    pixels = np.empty(len(data.pixels), dtype="f")
    data.pixels.foreach_get(pixels)
    assert pixels.size == 96 * 96 * 4 and np.isfinite(pixels).all() and np.ptp(pixels[0::4]) > 0.01
    if engine == "CYCLES_CPU":
        assert scene.cycles.device == "CPU"
    np.save(out / (engine + ".npy"), pixels)
    print(engine, hashlib.sha256(pixels).hexdigest(), flush=True)


if len(sys.argv) > 2:
    render(sys.argv[2])
else:
    registry()
    probe_files()
