# SPDX-License-Identifier: GPL-2.0-or-later
"""Regression coverage for high-sided caps, assembly scope and contact policies."""

import tempfile
import unittest
from pathlib import Path

from test_shapes import stream


SECTIONS = [[0, 1, -1, 1], [1, 1, -1, 1]]


def cylinder(name, n=64, **options):
    return "shape", "loft", dict(name=name, sections=SECTIONS, segments=n, steps=1, **options)


class Subdivision(unittest.TestCase):
    def test_python_lists_valence_and_quad_budget(self):
        fixture = """
from bl_shape import make_mesh, quad_caps
from math import sin, cos, tau
ring = [(cos(tau*i/8), sin(tau*i/8), 0) for i in range(8)]
xyz, caps = quad_caps(ring, [list(range(8))])
make_mesh("Fan",ring+[(0,0,0)],[(8,i,(i+1)%8) for i in range(8)])
"""
        rows = stream(
            ("exec", fixture), ("eval", "[len(xyz),len(caps)]"),
            ("shape", "preflight", {"objects": ["Fan"], "threshold": 8}),
            ("modifier", "Fan", "SUBSURF", {"levels": 1, "render_levels": 2}),
            ("shape", "preflight", {"quad_budget": 95}),
            ("shape", "preflight", {"quad_budget": 96}),
        )
        self.assertEqual(rows[1]["result"], [9, 4])
        self.assertEqual(rows[2]["result"]["risks"][0]["vertex_examples"], [8])
        self.assertTrue(rows[4]["result"]["risks"][0]["over_budget"])
        self.assertFalse(rows[5]["result"]["risks"])

    def test_dense_loft_is_quad_capped_and_preserves_explicit_topology(self):
        rows = stream(
            cylinder("Auto", 292), ("shape", "audit", {"name": "Auto", "intersections": True}),
            cylinder("Odd", 65), cylinder("Small", 16), cylinder("Legacy", 64, cap=True),
            cylinder("Open", cap=False), cylinder("Concave", exponent=0.8),
            ("shape", "preflight", {"objects": ["Auto", "Odd", "Small", "Legacy", "Open", "Concave"]}),
        )
        mesh = rows[1]["result"]
        self.assertEqual(mesh["faces"], mesh["quads"])
        self.assertEqual(mesh["boundary_edges"] + mesh["overlap_pairs"], 0)
        self.assertAlmostEqual(mesh["signed_volume"], 3.14159, places=3)
        self.assertEqual([r["result"]["faces"] for r in rows[2:7]], [67, 18, 66, 64, 66])
        risks = rows[-1]["result"]["risks"]
        self.assertEqual([r["name"] for r in risks], ["Odd", "Legacy", "Concave"])
        self.assertTrue(all(r["large_faces"] == 2 for r in risks))

    def test_preflight_avoids_evaluation_and_copy_retains_attributes(self):
        setup = """
import numpy as np
obj = bpy.data.objects["Input"]
obj.location.x = 2
m = obj.data
colors = m.color_attributes.new(name="Color",type='FLOAT_COLOR',domain="POINT")
colors.data.foreach_set("color",np.tile(np.array([.25,.5,.75,1.],"f"),len(m.vertices)))
uv = m.uv_layers.new(name="Mapped")
for loop in m.loops:
    uv.data[loop.index].uv = m.vertices[loop.vertex_index].co.xy
obj.data.materials.append(bpy.data.materials.new("Side"))
obj.data.materials.append(bpy.data.materials.new("Caps"))
for f in m.polygons:
    f.material_index = int(f.loop_total > 4)
"""
        verify = """
o = bpy.data.objects["Output"]
m = o.data
valid = dict(
    material=sum(f.material_index==1 for f in m.polygons),
    color=max(abs(c.color[0]-.25) for c in m.color_attributes["Color"].data),
    uv=max((m.uv_layers['Mapped'].data[l.index].uv-m.vertices[l.vertex_index].co.xy).length for l in m.loops),
    position=o.location.x, modifiers=len(o.modifiers),
    original=len(bpy.data.objects["Input"].data.vertices),
)
"""
        with tempfile.TemporaryDirectory() as folder:
            filename = str(Path(folder) / "input.blend")
            rows = stream(
                cylinder("Input", cap=True), ("exec", setup),
                ("modifier", "Input", "SUBSURF", {"levels": 1, "render_levels": 1}),
                ("save", filename), ("open", filename), ("shape", "preflight", {}),
                ("shape", "recap", {"source": "Input", "name": "Output"}),
                ("exec", verify), ("eval", "valid"),
                ("shape", "recap", {"source": "Input", "replace": True}),
                ("shape", "preflight", {}), ("shape", "audit", {"name": "Input", "intersections": True}),
            )
        risks = rows[4]["result"]["subdivision_warnings"]
        self.assertEqual(rows[5]["result"]["risks"], risks)
        self.assertEqual(risks[0]["max_sides"], 64)
        self.assertEqual(risks[0]["modifiers"][0]["estimated_quads"], 384)
        stats = rows[8]["result"]
        self.assertLess(stats["color"], 0.00001)
        self.assertLess(stats["uv"], 0.00001)
        self.assertEqual(stats["material"], rows[6]["result"]["cap_quads"])
        self.assertEqual((stats["position"], stats["modifiers"], stats["original"]), (2, 1, 128))
        self.assertEqual(rows[10]["result"]["risks"], [])
        self.assertEqual(rows[-1]["result"]["overlap_pairs"], 0)

    def test_reject_bad_caps_and_preserve_bound_drivers(self):
        rows = stream(
            cylinder("Odd", 65), cylinder("Bound", cap=True), ("add", "cube", "Trim", {}),
            ("shape", "bind", {"source": "Bound", "name": "Trim"}),
            ("shape", "recap", {"source": "Odd", "name": "Wrong"}),
            ("shape", "recap", {"source": "Bound", "replace": True}),
            ("shape", "recap", {"source": "Bound", "name": "Wrong", "faces": [64, 0]}),
            ("eval", "[len(bpy.data.objects),len(bpy.data.meshes),len(bpy.data.objects['Bound'].data.vertices)]"),
            status=1,
        )
        self.assertEqual([r["ok"] for r in rows[4:7]], [False] * 3)
        self.assertIn("bound followers", rows[5]["error"]["message"])
        self.assertEqual(rows[-1]["result"], [3, 3, 128])

    def test_full_scope_pruning_and_group_policies(self):
        near = {"within": ["A", "B"], "mode": "allow"}
        distant = {"between": [["A", "B"], ["Far"]], "mode": "join"}
        rows = stream(
            ("add", "cube", "A", {}), ("add", "cube", "B", {"location": [1, .1, .1]}),
            ("add", "cube", "Far", {"location": [100, 0, 0]}),
            ("shape", "audit", {"objects": ["A"]}),
            ("shape", "audit", {"full": True}),
            ("shape", "audit", {"full": True, "check_pairs": [near]}),
            ("shape", "audit", {"full": True, "check_pairs": [near, distant]}),
            ("shape", "audit", {"full": True, "objects": ["A"]}),
            ("shape", "audit", {"check_pairs": [near, ["B", "A"]]}),
            ("shape", "audit", {"full": True, "details": True}),
            status=1,
        )
        partial, full, allowed, missing = [r["result"] for r in rows[3:7]]
        self.assertEqual(partial["coverage"]["omitted_meshes"], 2)
        self.assertTrue(full["coverage"]["all_meshes_checked"])
        self.assertTrue(full["self_intersections_checked"])
        self.assertEqual(full["pairs_checked"], 3)
        self.assertEqual(full["undeclared_overlaps"], 1)
        self.assertFalse(full["ok"])
        self.assertTrue(allowed["ok"])
        self.assertEqual(allowed["accepted_overlaps"], 1)
        self.assertEqual(missing["failed_pairs"], 2)
        self.assertEqual([row["ok"] for row in rows[7:9]], [False, False])
        self.assertEqual(len(rows[-1]["result"]["contacts"]), 3)
