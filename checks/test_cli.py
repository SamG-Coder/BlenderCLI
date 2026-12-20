# SPDX-License-Identifier: GPL-2.0-or-later
# Modified for BlenderCLI on 2026-12-13. Separate automatic and explicit Metal selection.
"""Black-box tests against the installed CLI. Run with a system Python."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_EXE = ROOT / "install/blender.exe"
if sys.platform == "darwin":
    install = Path(os.environ.get("BLENDERCLI_INSTALL_DIR", ROOT / "out/install-macos_arm64"))
    DEFAULT_EXE = install / "Blender.app/Contents/MacOS/Blender"
EXE = Path(os.environ.get("BLENDERCLI_EXE", DEFAULT_EXE)).resolve()


def call(*argv, stdin=None, status=0):
    # Initial Metal shader compilation can take several minutes on physical Macs.
    timeout = 600 if sys.platform == "darwin" else 120
    p = subprocess.run([EXE, *argv], input=stdin, cwd=ROOT, capture_output=True, timeout=timeout)
    if p.returncode != status:
        raise AssertionError((p.returncode, argv, p.stdout[-1200:], p.stderr[-1600:]))
    return p


def invoke(*args, stdin=None, status=0):
    p = call(*args, stdin=stdin, status=status)
    for marker in (b"Traceback", b"Error: Python", b"Exception in module"):
        if marker in p.stderr:
            raise AssertionError(p.stderr[-2000:])
    lines = [json.loads(line) for line in p.stdout.splitlines()]
    assert lines and all(msg["ok"] for msg in lines) == (status == 0), lines
    return lines


class Commands(unittest.TestCase):
    def test_reuse_evaluated_boolean(self):
        source = """
import bpy


def apply_case(case, solver, reuse):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.mesh.primitive_cube_add()
    target = bpy.context.object
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.4, depth=4)
    tool = bpy.context.object
    bpy.context.view_layer.objects.active = target
    if case == "parent":
        parent = bpy.data.objects.new("Parent", None)
        bpy.context.collection.objects.link(parent)
        target.parent = parent
    mod = target.modifiers.new("Hole", "BOOLEAN")
    mod.solver = solver
    mod.object = tool
    if case == "hidden":
        mod.show_viewport = False
    if case == "stack":
        target.modifiers.new("Keep", "BEVEL")
    options = {} if reuse is None else {"reuse_evaluated_boolean": reuse}
    status = bpy.ops.object.modifier_apply(modifier=mod.name, **options)
    assert status == {"FINISHED"}
    assert len(target.modifiers) == int(case == "stack")
    mesh = target.data
    assert len(mesh.vertices) > 8 and not mesh.validate()
    vertices = sorted(tuple(round(x, 5) for x in v.co) for v in mesh.vertices)
    return vertices, len(mesh.polygons), len(mesh.uv_layers)


for solver in ("EXACT", "MANIFOLD"):
    for case in ("single", "stack", "hidden", "parent"):
        expected = apply_case(case, solver, None)
        for reuse in (False, True):
            assert apply_case(case, solver, reuse) == expected, (case, solver, reuse)
print("Boolean comparisons passed")
"""
        with tempfile.TemporaryDirectory() as directory:
            script = Path(directory) / "boolean.py"
            script.write_text(source, encoding="utf-8")
            self.assertIn(b"Boolean comparisons passed", call(str(script)).stdout)


    def test_help_uses_platform_command(self):
        binary = "blender.exe" if os.name == "nt" else "./blender"
        self.assertEqual(invoke("help")[0]["result"]["python"], f"{binary} script.py [args ...]")

    def test_registered_shapes(self):
        ops = invoke("help")[0]["result"]["operator_shapes"]
        if EXE == ROOT / "cli/blender-app.sh":
            available = invoke("eval", "'primitive_quad_sphere_add' in dir(bpy.ops.mesh)")
            self.assertEqual("quad_sphere" in ops, available[0]["result"])
        else:
            self.assertIn("quad_sphere", ops)
        for name in ("torus", "circle", "bezier_curve", "nurbs_surface"):
            self.assertIn(name, ops)
        args = [v for k in ops for v in ("add", k, k, "{}")]
        results = invoke("add", "cube", "Keep", "{}", "select", "Keep", *args,
                         "eval", "[x.name for x in bpy.context.selected_objects]",
                         "eval", "bpy.context.object.name", "inspect", "validate")
        self.assertEqual(results[-4]["result"], ["Keep"])
        self.assertEqual(results[-3]["result"], "Keep")
        objects = {o["name"]: o for o in results[-2]["result"]["objects"]}
        self.assertEqual(set(objects), set(ops) | {"Keep"})
        self.assertEqual(objects["bezier_curve"]["type"], "CURVE")
        self.assertEqual(objects["nurbs_surface"]["type"], "SURFACE")
        self.assertIsNotNone(objects["nurbs_surface"]["world_bounds"])

    def test_named_primitive_failure(self):
        actions = [
            ("add", "cube", "Body", {}), ("select", "Body"),
            ("add", "torus", "Bad", {"no_such_prop": 10}),
            ("eval", "[len(bpy.data.meshes),bpy.context.object.name]"),
            ("op", "object.mode_set", {"mode":"EDIT"}),
            ("add", "torus", "WrongMode", {}),
            ("op", "object.mode_set", {"mode":"OBJECT"}), ("validate",),
        ]
        data = "".join(json.dumps(dict(cmd=c, args=a))+"\n" for c,*a in actions)
        lines = invoke("--stream", stdin=data.encode(), status=1)
        self.assertEqual([i for i,m in enumerate(lines) if not m["ok"]], [2,5])
        self.assertEqual(lines[3]["result"], [1,"Body"])
        self.assertEqual(lines[-1]["result"]["vertices"], 8)

    def test_curved_primitives_and_references(self):
        wing = invoke("add", "rounded_box", "Wing",
                      '{"shape":{"size":[3,2,1],"radius":0.25,"segments":10}}',
                      "inspect", "validate")
        self.assertEqual(wing[-2]["result"]["objects"][0]["dimensions"], [3,2,1])
        self.assertGreater(wing[-1]["result"]["vertices"], 100)
        invoke("add","rounded_box","Bad",'{"shape":{"radius":4}}',status=1)
        ring = invoke("add", "circle", "Ring", "{}", "validate")[-1]["result"]
        self.assertEqual(ring["faces"], 0)
        self.assertGreater(ring["vertices"], 0)
        result = invoke("add", "cube", "Panel", "{}", "add", "cylinder", "Cut",
                        '{"shape":{"depth":4,"radius1":0.4,"radius2":0.4}}',
                        "validate", "modifier", "Panel", "BOOLEAN",
                        '{"operation":"DIFFERENCE","object":"Cut"}', "validate",
                        "add", "empty", "Anchor", "{}", "edit", "Panel",
                        json.dumps({"parent":{"$ref":'data.objects["Anchor"]'}}),
                        "get", 'data.objects["Panel"].parent')
        self.assertEqual(result[-1]["result"], "Anchor")
        self.assertGreater(result[4]["result"]["faces"], result[2]["result"]["faces"])

    def test_bulk_shading(self):
        code = """mesh = bpy.data.meshes.new('test')
mesh.shade_flat()
mesh.from_pydata([(0,0,0), (1,0,0), (1,1,0), (0,1,0)], [], [(0,1,2), (2,3,0)])
assert all(not f.use_smooth for f in mesh.polygons)
mesh.shade_smooth()
assert all(f.use_smooth for f in mesh.polygons)
mesh.shade_flat()
assert all(not f.use_smooth for f in mesh.polygons)
assert all(v.value for v in mesh.attributes['sharp_face'].data)
"""
        invoke("exec", code)

    def test_checkpoints(self):
        history = invoke("add", "cube", "Body", "{}", "checkpoint", "before",
                         "edit", "Body", '{"location":[3,2,1]}', "checkpoint", "after",
                         "exec", "old_ref = bpy.data.objects['Body']", "undo",
                         "eval", "'old_ref' in globals()", "inspect", "redo", "inspect")
        self.assertFalse(history[-4]["result"])
        self.assertEqual(history[-3]["result"]["objects"][0]["position"], [0, 0, 0])
        self.assertEqual(history[-1]["result"]["objects"][0]["position"], [3, 2, 1])
        self.assertTrue(all(m["ms"] >= 0 for m in history))
        invoke("undo", status=1)
        invoke("redo", status=1)
        invoke("checkpoint", "", status=1)

    def test_preview_preserves_final(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "draft.png"
            path.write_bytes(b"old version")
            replies = invoke("add", "camera", "Camera", "{}", "cycles", "cpu",
                             "set", "scene.cycles.samples", "16",
                             "set", "scene.render.resolution_x", "1920",
                             "set", "scene.render.resolution_y", "200",
                             "set", "scene.render.resolution_percentage", "90",
                             "set", "scene.render.filepath", '"//original.jpg"',
                             "preview", path, "get", "scene.cycles.samples",
                             "get", "scene.render.resolution_percentage", "get", "scene.render.filepath")
            self.assertEqual(replies[-4]["result"]["samples"], 4)
            self.assertEqual(int.from_bytes(path.read_bytes()[16:20], "big"), 960)
            self.assertEqual([r["result"] for r in replies[-3:]], [16, 90, "//original.jpg"])
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_failed_preview_preserves_previous_image(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "draft.png"
            path.write_bytes(b"old version")
            commands = [("cycles", "cpu"), ("set", "scene.cycles.samples", 30),
                        ("preview", str(path)), ("get", "scene.cycles.samples")]
            data = "".join(json.dumps(dict(cmd=c, args=args))+"\n" for c, *args in commands)
            lines = invoke("--stream", stdin=data.encode(), status=1)
            self.assertFalse(lines[-2]["ok"])
            self.assertEqual(lines[-1]["result"], 30)
            self.assertEqual(path.read_bytes(), b"old version")
            self.assertEqual(list(path.parent.iterdir()), [path])

    def test_cycles_worker(self):
        lines = invoke("cycles", "cpu", "get", "scene.render.engine",
                       "get", "scene.cycles.device", "get", "scene.render.use_persistent_data")
        self.assertEqual(lines[0]["result"]["devices"], ["CPU"])
        self.assertEqual([m["result"] for m in lines[1:]], ["CYCLES", "CPU", True])
        failed, current = invoke("--stream", status=1, stdin=(
            b'{"cmd":"cycles","args":["invalid"]}\n'
            b'{"cmd":"get","args":["scene.render.engine"]}\n'))
        self.assertFalse(failed["ok"])
        self.assertEqual(current["result"], "BLENDER_EEVEE")

    def test_legacy_cycles_devices(self):
        code = """
import _bl_cli
from types import SimpleNamespace
devices = [("CPU", "CPU", "cpu", False, False, True, False, True),
           ("VM", "METAL", "METAL_Paravirtual", False, True, True, False, True),
           ("GPU", "METAL", "gpu", False, True, False, False, True)]
prefs = SimpleNamespace(get_device_types=lambda ctx: [("METAL",)],
                        get_device_list=lambda backend: devices)
"""
        lines = invoke("exec", code, "eval", "_bl_cli._detect_device(prefs, 'AUTO')",
                       "eval", "_bl_cli._detect_device(prefs, 'METAL')")
        self.assertEqual(lines[1]["result"], ["METAL", ["gpu"], ["GPU"], False])
        self.assertEqual(lines[2]["result"][1], ["METAL_Paravirtual", "gpu"])

    def test_cycles_auto_fallback(self):
        # Simulate an installed driver with no compatible GPUs. The second
        # request should reuse the selection without touching the driver.
        code = """import _bl_cli
class Probe:
    calls = 0
    def get_device_types(self, ctx):
        return [('OPTIX',)]
    def get_device_list(self, backend):
        self.calls += 1
        return []
p = Probe()
assert not _bl_cli._device_cache
"""
        check = "_bl_cli._detect_device(p, 'AUTO')[0]"
        lines = invoke("exec", code, "eval", check, "eval", check, "eval", "p.calls")
        self.assertEqual([m["result"] for m in lines[1:]], ["CPU", "CPU", 1])

    def test_cycles_metal_automatic_device_selection(self):
        program = """
from types import SimpleNamespace
import _bl_cli

def probe_metal(physical, explicit_first):
    _bl_cli._device_cache.clear()
    def device(name, oidn):
        return SimpleNamespace(name=name, type='METAL', id='METAL_' + name,
                               meets_driver_requirement=True, has_openimagedenoise=oidn)
    devices = [device('Apple Paravirtual device (GPU)', True)]
    if physical:
        devices.append(device('Apple M4 (GPU)', False))
    prefs = SimpleNamespace(get_device_types=lambda ctx: [('METAL',)],
                            get_device_list=lambda backend: devices)
    def detect(backend):
        return _bl_cli._detect_device(prefs, backend)
    if explicit_first:
        direct = detect('METAL')
    result = detect('AUTO')
    if not explicit_first:
        direct = detect('METAL')
    return (result[0], result[2], result[3], direct[0], len(direct[1]), result is detect('AUTO'))
"""
        for first in (False, True):
            with self.subTest(explicit_first=first):
                replies = invoke("exec", program,
                                 "eval", f"probe_metal(False, {first})",
                                 "eval", f"probe_metal(True, {first})")
                self.assertEqual(replies[-2]["result"], ["CPU", ["CPU"], False, "METAL", 1, True])
                self.assertEqual(replies[-1]["result"],
                                 ["METAL", ["Apple M4 (GPU)"], False, "METAL", 2, True])

    def test_cycles_python_render(self):
        data = (ROOT / "examples/scene.jsonl").read_bytes()
        for cmd, args in [
            ("set", ["scene.render.engine", "CYCLES"]),
            ("set", ["scene.cycles.samples", 1]),
            ("set", ["scene.render.resolution_percentage", 5]),
            ("exec", ["bpy.ops.render.render()"]),
            ("get", ["scene.render.use_persistent_data"]),
            ("eval", ["__import__('_bl_cli')._device_cache['AUTO'][0]"]),
            ("get", ["scene.cycles.device"]),
        ]:
            data += (json.dumps(dict(cmd=cmd, args=args))+"\n").encode()
        lines = invoke("--stream", stdin=data)
        self.assertTrue(lines[-3]["result"])
        expected = "CPU" if lines[-2]["result"] == "CPU" else "GPU"
        self.assertEqual(lines[-1]["result"], expected)

    def test_probe(self):
        with tempfile.TemporaryDirectory() as folder:
            asset = Path(folder) / "coupé 1.blend"
            invoke("add", "cube", "Coupé", "{}", "save", asset)
            result = invoke("probe", asset)[0]["result"]
            self.assertEqual(result["blocks"]["objects"], ["Coupé"])
            self.assertIn("Coupé", result["blocks"]["meshes"])
            self.assertEqual(invoke("probe", status=2)[0]["error"]["type"], "Usage")
            asset.write_bytes(b"invalid")
            self.assertEqual(invoke("probe", asset, status=1)[0]["error"]["type"], "ReadError")

    def test_invalid_vertices(self):
        msg = invoke("add", "cube", "Block", "{}",
                     "exec", "bpy.data.meshes['Block'].vertices[0].co.x=float('nan')",
                     "validate", status=1)[-1]
        self.assertIn("Block", msg["error"]["message"])

    def test_linked_copies(self):
        actions = [
            ("add", "cube", "A", {}),
            ("copies", "A", [{"name": "B"}, {"name": "C", "bad": 1}]),
            ("copies", "A", [{"name": "B"}, {"name": "C", "location": [2, 0, 0]}]),
            ("eval", "len(bpy.data.meshes)"),
            ("inspect",),
        ]
        data = "".join(json.dumps(dict(cmd=v, args=a))+"\n" for v, *a in actions)
        result = invoke("--stream", stdin=data.encode(), status=1)
        self.assertEqual([m["ok"] for m in result], [True, False, True, True, True])
        self.assertEqual(result[-2]["result"], 1)
        self.assertEqual(len(result[-1]["result"]["objects"]), 3)

    def test_empty_and_discovery(self):
        scene, listing, schema = invoke("inspect", "ops", "primitive_cube", "describe", "mesh.primitive_cube_add")
        self.assertEqual(scene["result"]["objects"], [])
        self.assertIn("mesh.primitive_cube_add", listing["result"])
        self.assertIn("size", schema["result"]["properties"])
        self.assertEqual(schema["result"]["properties"]["location"]["size"], 3)

    def test_data_without_active_editor(self):
        data = (ROOT / "examples/scene.jsonl").read_bytes()
        lines = invoke("--stream", stdin=data)
        self.assertEqual(len(data.splitlines()), len(lines))
        self.assertGreater(lines[-2]["result"]["vertices"], 8)
        info = lines[-1]["result"]
        self.assertEqual(info["camera"], "Camera")
        self.assertEqual(len(info["objects"]), 3)
        self.assertEqual(next(o for o in info["objects"] if o["name"] == "Body")["position"], [0, 0, .5])
        frame = invoke("--stream", stdin=data+b'{"cmd":"frame","args":[25]}\n{"cmd":"inspect"}\n')[-1]
        self.assertEqual(next(o for o in frame["result"]["objects"] if o["name"] == "Body")["position"][0], 3)

    def test_primitives(self):
        kinds = ["cube", "sphere", "cylinder", "icosphere", "cone", "plane"]
        args = [token for k in kinds for token in ("add", k, k, "{}")]
        result = invoke(*args, "validate")[-1]["result"]
        self.assertEqual(result["meshes"], len(kinds))

    def test_operator_and_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder:
            asset = Path(folder) / "coupé 1.blend"
            glb = asset.with_suffix(".glb")
            lines = invoke("op", "mesh.primitive_cube_add", '{"size":3}',
                           "set", "context.object.location", "[2,1,0]",
                           "save", asset, "new", "open", asset, "export", glb,
                           "new", "import", glb, "inspect")
            self.assertEqual(glb.read_bytes()[:4], b"glTF")
            obj, = lines[-1]["result"]["objects"]
            self.assertEqual(obj["position"], [2, 1, 0])
            self.assertEqual(obj["dimensions"], [3, 3, 3])

    def test_recovery(self):
        data = b'not JSON\n{"id":"a","cmd":"op","args":["mesh.primitive_cube_add",{"bad":1}]}\n'
        data += b'{"id":"b","cmd":"add","args":["cube","Test",{}]}\n'
        data += b'{"id":"c","cmd":"add","args":["cube","Test",{}]}\n'
        data += b'{"id":"d","cmd":"validate"}\n'
        lines = invoke("--stream", stdin=data, status=1)
        self.assertEqual([x["ok"] for x in lines], [False, False, True, False, True])
        self.assertEqual(lines[1]["id"], "a")
        self.assertEqual(lines[-1]["result"]["meshes"], 1)

    def test_fail_fast(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "never.blend"
            invoke("save", path, "unknown", status=2)
            self.assertFalse(path.exists())
            invoke("select", "missing", "save", path, status=1)
            self.assertFalse(path.exists())
            invoke("open", path, status=1)

    def test_python_filename(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "coupé test.py"
            script.with_name("panel_helper.py").write_text("size = 3\n", encoding="utf-8")
            script.write_text(
                "import bpy, json, sys, panel_helper\n"
                "if __name__ == '__main__':\n"
                "    assert bpy.app.background and not bpy.data.objects\n"
                "    bpy.ops.mesh.primitive_cube_add(size=panel_helper.size)\n"
                "    print(json.dumps([sys.argv, __file__, bpy.context.object.dimensions.x]))\n",
                encoding="utf-8")
            args = ["--help", "-2.5", "two words", "--stream", "save", "other.py"]
            p = call(script, *args)
            self.assertEqual(json.loads(p.stdout), [[str(script), *args], str(script), 3])

    def test_python_filename_exit_codes(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "fail.py"
            self.assertIn(b"fail.py", call(script, status=2).stderr)
            script.write_text("raise SystemExit(7)\n", encoding="utf-8")
            self.assertEqual(call(script, status=7).stdout, b"")
            script.write_text("raise ValueError('expected')\n", encoding="utf-8")
            p = call(script, status=1)
            self.assertEqual(p.stdout, b"")
            self.assertIn(b"fail.py", p.stderr)
            self.assertIn(b"ValueError: expected", p.stderr)

    def test_python_filename_render(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / "render.py"
            script.write_text(
                "import bpy\n"
                "s = bpy.context.scene\n"
                "bpy.ops.object.camera_add()\n"
                "s.camera = bpy.context.object\n"
                "s.render.engine = 'CYCLES'\n"
                "s.render.resolution_x = s.render.resolution_y = 32\n"
                "s.cycles.samples = 1\n"
                "assert 'FINISHED' in bpy.ops.render.render()\n"
                "print(s.cycles.device, s.render.use_persistent_data)\n",
                encoding="utf-8")
            p = call(script)
            self.assertIn(p.stdout.strip(), (b"GPU True", b"CPU True"))
            self.assertIn(b"Cycles ", p.stderr)

    def test_python_and_legacy_flags(self):
        lines = invoke("exec", "print('this is a log'); x = 7", "eval", "x * 6")
        self.assertEqual(lines[-1]["result"], 42)
        p = call("-b", "--factory-startup", "--python-expr",
                 "import bpy; print('BG', bpy.app.background, len(bpy.data.objects))")
        self.assertIn(b"BG True 3", p.stdout)
        help_text = call("--help").stdout
        self.assertIn(b"--stream", help_text)
        self.assertIn(b"script.py", help_text)
        call("--factory-startup", "--python-exit-code", "7", "--python-expr",
             "raise ValueError('expected')", status=7)

    def test_edit_mode(self):
        lines = invoke("add", "cube", "Block", "{}", "select", "Block",
                       "op", "object.mode_set", '{"mode":"EDIT"}',
                       "op", "mesh.select_all", '{"action":"SELECT"}',
                       "op", "mesh.subdivide", '{"number_cuts":2}',
                       "op", "object.mode_set", '{"mode":"OBJECT"}', "validate")
        self.assertEqual(lines[-1]["result"]["faces"], 54)

    def test_renderer(self):
        with tempfile.TemporaryDirectory() as folder:
            for engine in ["CYCLES", "BLENDER_EEVEE", "BLENDER_WORKBENCH"]:
                with self.subTest(engine=engine):
                    path = Path(folder) / (engine + ".png")
                    data = (ROOT / "examples/scene.jsonl").read_bytes()
                    for prop, value in [("render.engine",engine), ("render.resolution_x",96),
                                        ("render.resolution_y",64), ("cycles.samples",2)]:
                        data += (json.dumps({"cmd":"set","args":["scene."+prop,value]})+"\n").encode()
                    data += (json.dumps({"cmd":"render","args":[str(path)]})+"\n").encode()
                    invoke("--stream", stdin=data)
                    self.assertTrue(path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"))


if __name__ == "__main__":
    unittest.main(verbosity=2)
