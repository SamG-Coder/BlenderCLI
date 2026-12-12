# SPDX-License-Identifier: GPL-2.0-or-later
"""Black-box tests against the installed CLI. Run with a system Python."""
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "install/blender.exe"


def call(*argv, stdin=None, status=0):
    p = subprocess.run([EXE, *argv], input=stdin, cwd=ROOT, capture_output=True, timeout=120)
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

    def test_python_and_legacy_flags(self):
        lines = invoke("exec", "print('this is a log'); x = 7", "eval", "x * 6")
        self.assertEqual(lines[-1]["result"], 42)
        p = call("-b", "--factory-startup", "--python-expr",
                 "import bpy; print('BG', bpy.app.background, len(bpy.data.objects))")
        self.assertIn(b"BG True 3", p.stdout)
        self.assertIn(b"--stream", call("--help").stdout)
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
