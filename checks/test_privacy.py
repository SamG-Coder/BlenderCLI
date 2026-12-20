# SPDX-License-Identifier: GPL-2.0-or-later
import json
from pathlib import Path
import tempfile
import unittest

from test_cli import invoke


class PrivacyBlur(unittest.TestCase):
    def test_preview_round_trip(self):
        with tempfile.TemporaryDirectory() as folder:
            scene = Path(folder) / "preview.blend"
            png = Path(folder) / "preview.png"
            params = dict(bounds=[-2, -2, 0, 2, 2, 2], padding=0.15, radius=8)
            events = invoke("new", "add", "cube", "Box", "{}", "cycles", "cpu",
                            "privacy-blur", "Box", json.dumps(params), "save", str(scene))
            self.assertEqual(events[-2]["result"]["selected"], 4)
            code = """
import bpy
s = bpy.context.scene
assert s.compositing_node_group
s.render.resolution_x = s.render.resolution_y = 64
s.render.resolution_percentage = 100
s.cycles.samples = 1
s.cycles.use_denoising = False
bpy.ops.object.camera_add(location=(0, 0, 6))
s.camera = bpy.context.object
o = bpy.data.objects['Box']
assert len(o.data.vertices) == 8
for frame in (1, 2):
    o.location.x = frame / 10
    s.frame_set(frame)
    m = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    assert len(m.vertices) == 12
    assert not any(v.value for v in m.attributes['Privacy region'].data)
"""
            invoke("open", str(scene), "cycles", "cpu", "exec", code, "render", str(png))
            self.assertTrue(png.read_bytes().startswith(b"\x89PNG"))

    def test_reject_missing_or_empty_region(self):
        for settings in ({"attribute": "missing"}, {"bounds": [4, 4, 4, 5, 5, 5]}):
            result = invoke("new", "add", "cube", "Box", "{}", "cycles", "cpu",
                            "privacy-blur", "Box", json.dumps(settings), status=1)
            self.assertFalse(result[-1]["ok"])
