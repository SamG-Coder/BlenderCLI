# SPDX-License-Identifier: GPL-2.0-or-later
"""Evaluated assembly checks with synthetic geometry and the installed executable."""

from pathlib import Path
import tempfile
import unittest

from test_assembly import PANEL, MOVE, HASH
from test_shapes import stream


MIXED = """
import numpy as np
c = bpy.data.curves.new("Path", "CURVE")
c.dimensions = "3D"
c.bevel_depth = 0.025
s = c.splines.new("POLY")
s.points.add(1)
s.points[0].co, s.points[1].co = (0,0,0,1), (1,0,1,1)
ob = bpy.data.objects.new("Path", c)
bpy.context.scene.collection.objects.link(ob)
ob.rotation_euler.y = 0.78539816
ob.scale = (2,1,2)
ob.location = (0,0,1)
d = bpy.data.hair_curves.new("Fibres")
d.add_curves([2,2])
d.attributes['position'].data.foreach_set("vector", np.array([0,0,0, 0,0,1, 2,0,2, 2,0,3], 'f'))
d.attributes.new("radius", "FLOAT", "POINT").data.foreach_set('value', np.full(4,0.125,'f'))
hair = bpy.data.objects.new("Fibres", d)
bpy.context.scene.collection.objects.link(hair)
hair.rotation_euler.z = 1.57079633
hair.scale = (2,1,3)
hair.location = (0,0,2)
"""
EXPLICIT = """
def limits():
    obj = bpy.data.objects["Path"].evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = obj.to_mesh()
    try:
        xyz = [obj.matrix_world @ v.co for v in mesh.vertices]
        return [[fun(v[i] for v in xyz) for i in range(3)] for fun in (min, max)]
    finally:
        obj.to_mesh_clear()
"""
STRIPS = """
import bl_shape
bl_shape.make_mesh("Across", [(-2,-.1,0),(2,-.1,0),(2,.1,0),(-2,.1,0)], [(0,1,2,3)])
ob = bl_shape.make_mesh("Along", [(-.1,-2,0),(.1,-2,0),(.1,2,0),(-.1,2,0)], [(0,1,2,3)])
ob.location.z = .03
"""


class Inspection(unittest.TestCase):
    def test_dimension_limits_and_empty_inputs(self):
        limits = {"size_limits": {"X": [0.8, 1.2], "Z": [0.3, 0.5]}}
        rows = stream(
            ("shape", "audit", {}), PANEL, ("shape", "bounds", limits), ("shape", "audit", limits),
            ("shape", "bounds", {"size_limits": {"X": [1, 1]}}),
            ("shape", "bounds", {"size_limits": {"X": [1, 0]}}), status=1,
        )
        self.assertFalse(rows[0]["result"]["ok"])
        self.assertEqual(rows[2]["result"]["size_violations"], [{"axis": "Z", "size": 0, "limits": [0.3, 0.5]}])
        self.assertFalse(rows[3]["result"]["ok"])
        self.assertTrue(rows[4]["result"]["ok"])
        self.assertIn("reversed", str(rows[5]))

    def test_evaluated_mixed_bounds_after_reload(self):
        with tempfile.TemporaryDirectory() as folder:
            filename = str(Path(folder) / "scene.blend")
            rows = stream(
                PANEL, ("exec", MIXED), ("save", filename), ("open", filename), ("inspect",),
                ("exec", EXPLICIT), ("eval", "limits()"),
                ("shape", "bounds", {"objects": ["Fibres"], "strand_radius": True}),
                ("shape", "silhouette", {"objects": ["Fibres"], "rows": [0, 0.5, 1]}),
            )
        info = rows[4]["result"]
        bounds = info["bounds"]
        self.assertEqual(bounds["types"], {"MESH": 1, "CURVE": 1, "CURVES": 1})
        self.assertEqual((bounds["strands"], bounds["strand_points"]), (2, 4))
        self.assertEqual(bounds["maximum_objects"][2], "Fibres")
        self.assertEqual(bounds["minimum_objects"][2], "Grid")
        self.assertEqual(bounds["size"][2], 11)
        box = next(r["world_bounds"] for r in info["objects"] if r["name"] == "Path")
        for side, expected in zip(box, rows[6]["result"]):
            for x, y in zip(side, expected):
                self.assertAlmostEqual(x, y, places=5)
        self.assertLess(box[1][2] - box[0][2], 0.11)
        for measured, expected in zip(rows[7]["result"]["size"], (0.25, 4.5, 9.75)):
            self.assertAlmostEqual(measured, expected, places=5)
        self.assertEqual([r["width"] for r in rows[8]["result"]["rows"]], [0, None, 0])

    def test_crossed_strips_need_edge_clearance(self):
        rule = {"pair": ["Along", "Across"], "minimum": 0.04}
        setup = {"check_pairs": [rule, dict(rule, pair=rule["pair"][::-1])]}
        rows = stream(
            ("exec", STRIPS), ("shape", "audit", setup), ("exec", "ob.location.z = 0.06"),
            ("shape", "audit", setup), ("shape", "audit", {"check_pairs": [dict(rule, minimum=0, mode="join")]}),
            ("shape", "audit", {"check_pairs": [rule, rule["pair"]]}), status=1,
        )
        a = rows[1]["result"]
        self.assertFalse(a["ok"])
        self.assertEqual(a["pairs_checked"], 1)
        violation = a["contacts"][0]
        self.assertEqual(violation["status"], "insufficient_clearance")
        self.assertAlmostEqual(violation["distance"], 0.03)
        self.assertEqual(len(violation["points"]), 2)
        self.assertTrue(rows[3]["result"]["ok"])
        self.assertEqual(rows[4]["result"]["contacts"][0]["status"], "missing_join")
        self.assertIn("Conflicting", str(rows[5]))

    def test_crossings_self_and_between_objects(self):
        fixture = """
import bl_shape
a = [(0,0,0), (2,0,0), (0,2,0)]
b = [(.5,.5,-1),(.5,.5,1),(.5,1,1)]
for name, xyz, faces in [('P',a,[(0,1,2)]),('Q',b,[(0,1,2)]),('Both',a+b,[(0,1,2),(3,4,5)])]:
    bl_shape.make_mesh(name, xyz, faces).location.x = 5
"""
        both = {"objects": ["P", "Q"], "all_pairs": True}
        rows = stream(
            ("exec", fixture), ("shape", "audit", both),
            ("shape", "audit", dict(both, check_pairs=[{"pair": ["P", "Q"], "mode": "join"}])),
            ("shape", "audit", {"objects": ["Both"], "intersections": True, "details": True}),
            ("shape", "audit", {"name": "Both", "intersections": True}),
        )
        pair = rows[1]["result"]["contacts"][0]
        self.assertEqual(pair["status"], "intersection")
        self.assertTrue(rows[2]["result"]["ok"])
        own = rows[3]["result"]
        self.assertFalse(own["ok"])
        self.assertEqual(own["reports"][0], rows[4]["result"])
        for hit in [pair["point"], own["issues"][0]["points"][0]]:
            self.assertAlmostEqual(hit[0], 5.5)
            self.assertAlmostEqual(hit[2], 0)
            self.assertTrue(0.5 <= hit[1] <= 0.75)

    def test_clearance_blocks_a_staged_edit_and_join_is_explicit(self):
        pair = ["Grid", "Roof"]
        roof = ("shape", "patch", dict(PANEL[2], name="Roof"))
        rule = {"pair": pair, "minimum": 0.02}
        rows = stream(
            PANEL, roof, ("exec", "bpy.data.objects['Roof'].location.z = .07"), HASH,
            ("shape", "fit", dict(MOVE, check_pairs=[rule])), HASH,
            ("exec", "bpy.data.objects['Roof'].location.z = .04"),
            ("shape", "fit", dict(MOVE, check_pairs=[{"pair": pair, "mode": "join"}])),
            ("shape", "audit", {"check_pairs": [{"pair": pair, "mode": "allow"}]}),
            status=1,
        )
        self.assertIn("clearance", str(rows[4]))
        self.assertEqual(rows[3]["result"], rows[5]["result"])
        self.assertGreater(rows[7]["result"]["contacts"][0]["overlap_pairs"], 0)
        self.assertTrue(rows[8]["result"]["ok"])

    def test_visibility_samples_and_camera(self):
        setup = """
import bl_shape
for name,y,x in (("Target",0,1),("Left",-.5,0),("Back",.25,1)):
    bl_shape.make_mesh(name,[(-1,y,-1),(x,y,-1),(x,y,1),(-1,y,1)],[(0,1,2,3)])
cam = bpy.data.cameras.new("Lens")
ob = bpy.data.objects.new("Lens",cam)
bpy.context.scene.collection.objects.link(ob)
ob.location.y = -4
ob.rotation_euler.x = 1.57079632679
"""
        opts = {"name": "Target", "occluders": ["Back", "Left"], "resolution": [32, 32]}
        camera = dict(opts, view={"camera": "Lens", "size": [200, 200]})
        rows = stream(
            ("exec", setup), ("shape", "visibility", opts), ("shape", "visibility", camera),
            ("exec", 'cam.type = "ORTHO"; cam.ortho_scale = 3'), ("shape", "visibility", camera),
            ("exec", 'bpy.data.objects["Back"].location.y = -1'), ("shape", "visibility", camera),
        )
        for i in (1, 2, 4):
            result = rows[i]["result"]
            self.assertEqual(result["target_samples"], 1024)
            self.assertEqual(result["blocked_by"], {"Left": 512})
            self.assertAlmostEqual(result["visible_fraction"], 0.5)
        self.assertAlmostEqual(rows[1]["result"]["visible_center"][0], 0.5)
        self.assertEqual(rows[6]["result"]["visible_fraction"], 0)
        self.assertIsNone(rows[6]["result"]["visible_center"])

    def test_mask_rows_do_not_bridge_a_gap(self):
        with tempfile.TemporaryDirectory() as folder:
            filename = str(Path(folder) / "mask.png")
            setup = f"""
image = bpy.data.images.new("Sample",width=12,height=12,alpha=True)
image.pixels[:] = [v for y in range(12) for x in range(12)
                  for v in (1,1,1,float(2<=x<10 and 1<=y<=10 and y!=5))]
image.filepath_raw = {filename!r}
image.file_format = 'PNG'
image.save()
bpy.data.images.remove(image)
"""
            rows = stream(
                ("exec", setup), ("add", "cube", "Block", {}),
                ("shape", "silhouette", {"objects": ["Block"], "rows": [0.2,0.5], "image": filename}),
                ("eval", 'bpy.data.images.get("mask.png") is None'),
            )
        a, b = rows[2]["result"]["rows"]
        self.assertAlmostEqual(a["delta"], 0.2)
        self.assertIsNone(b["target"])
        self.assertIsNone(b["delta"])
        self.assertTrue(rows[3]["result"])

    def test_silhouette_projection_and_empty_rows(self):
        setup = """
import bl_shape
bl_shape.make_mesh("Shape", [(0,0,0), (2,0,0), (1,0,2), (0,0,2)], [(0,1,2,3)])
"""
        opts = {"objects": ["Shape"], "rows": [0, {"at": 0.5, "width": 0.7, "label": "middle"}, 1]}
        view = {"size": [400, 200], "matrix": [[.25,0,0,0],[0,0,-.5,1],[0,0,0,1]]}
        rows = stream(
            ("exec", setup), ("shape", "silhouette", opts), ("shape", "silhouette", dict(opts, view=view)),
            ("shape", "silhouette", {"rows": [-0.01]}),
            ("shape", "silhouette", dict(opts, half_band=0.1)), status=1,
        )
        for i in (1, 2):
            samples = rows[i]["result"]["rows"]
            self.assertEqual([s["width"] for s in samples], [0.5, 0.75, 1])
            self.assertAlmostEqual(samples[1]["delta"], 0.05)
            self.assertEqual(samples[1]["right_object"], "Shape")
        self.assertEqual(rows[2]["result"]["height"], 200)
        self.assertFalse(rows[3]["ok"])
        self.assertAlmostEqual(rows[4]["result"]["rows"][1]["width"], 0.80)
