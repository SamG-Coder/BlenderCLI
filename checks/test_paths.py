# SPDX-License-Identifier: GPL-2.0-or-later
"""Surface paths in the installed CLI. The fixtures use simple synthetic surfaces."""

from pathlib import Path
import tempfile
import unittest

from test_assembly import PANEL, MOVE, HASH
from test_shapes import stream


TRACE = {
    "source": "Grid", "name": "Bead", "spacing": 0.08, "radius": 0.002, "offset": 0.01,
    "points": [[0.1, 0.5, 0.05], [0.5, 0.5, 0.05], [0.5, 0.9, 0.05]],
}
PATH = ("eval", '[list(p.co) for p in bpy.data.objects["Bead"].data.splines[0].points]')


class Paths(unittest.TestCase):
    def test_bevel_collision_aborts_driver_and_curve_together(self):
        roof = ("shape", "patch", dict(PANEL[2], name="Roof"))
        request = dict(MOVE, followers=["Bead"], check_pairs=[["Bead", "Roof"]])
        count = ("eval", "[len(bpy.data.curves),len(bpy.data.meshes),len(bpy.data.objects)]")
        rows = stream(
            PANEL, roof, ("shape", "trace", TRACE),
            ("exec", "bpy.data.objects['Roof'].location.z = 0.069"),
            HASH, PATH, count, ("shape", "fit", request), HASH, PATH, count,
            ("exec", "bpy.data.objects['Roof'].location.z = 0.1"),
            ("shape", "fit", request), count, status=1,
        )
        self.assertIn("intersect", str(rows[7]))
        for i in (4, 5, 6):
            self.assertEqual(rows[i]["result"], rows[i+4]["result"])
        self.assertEqual(rows[12]["result"]["contacts"][0]["status"], "clear")
        self.assertEqual(rows[6]["result"], rows[13]["result"])

    def test_local_compression_and_drape_with_slope_limit(self):
        guide = {"start": [0.1, 0.5, 0], "end": [0.9, 0.5, 0], "width": 0.32, "height": 0.25}
        options = {"name": "Grid", "guides": [dict(guide, kind="compression")], "max_slope": 0.35}
        query = ("eval", "[list(v.co) for v in bpy.data.objects['Grid'].data.vertices]")
        rows = stream(
            PANEL, ("shape", "trace", TRACE), HASH,
            ("shape", "folds", dict(options, preview=True, followers=["Bead"])), HASH,
            ("shape", "folds", dict(options, followers=["Bead"])), query, PATH,
            ("shape", "folds", dict(options, guides=[dict(guide, width=0)])), query, status=1,
        )
        self.assertEqual(rows[2]["result"], rows[4]["result"])
        self.assertLess(rows[5]["result"]["scale"], 1)
        self.assertLessEqual(rows[5]["result"]["peak_slope"], 0.35)
        self.assertAlmostEqual(rows[5]["result"]["peak_slope"], 0.35, places=5)
        z = {(round(x, 2), round(y, 2)): h for x, y, h in rows[6]["result"]}
        self.assertGreater(z[0.5, 0.5], 0)
        self.assertLess(z[0.5, 0.3], 0)
        self.assertTrue(all(h == 0 for (x, y), h in z.items() if y < 0.15 or y > 0.85 or x == 0 or x == 1))
        self.assertGreater(max(p[2] for p in rows[7]["result"]), 0.01)
        self.assertEqual(rows[6]["result"], rows[9]["result"])
        rows = stream(
            PANEL, ("shape", "folds", {"name": "Grid", "guides": [dict(guide, height=0.015)]}), query,
        )
        self.assertTrue(all(h >= 0 for x, y, h in rows[2]["result"]))
        self.assertAlmostEqual(max(h for x, y, h in rows[2]["result"]), 0.015)

    def test_preview_save_and_bend(self):
        move = dict(MOVE, followers=["Bead"], strict=True)
        with tempfile.TemporaryDirectory() as folder:
            filename = str(Path(folder) / "curve.blend")
            rows = stream(
                PANEL, ("shape", "trace", TRACE), ("save", filename), ("open", filename), PATH,
                ("shape", "fit", dict(move, preview=True)), PATH, ("shape", "fit", move), PATH,
                ("shape", "transfer", {"followers": ["Bead"]}), PATH,
                ("shape", "audit", {"curves": True, "check_pairs": [["Grid", "Bead"]]}),
            )
        self.assertEqual(rows[4]["result"], rows[6]["result"])
        self.assertEqual(rows[5]["result"]["objects"], ["Grid", "Bead"])
        before, after = rows[4]["result"], rows[8]["result"]
        i = next(i for i, p in enumerate(before) if p[:2] == [0.5, 0.5])
        self.assertAlmostEqual(before[i][2], 0.01)
        self.assertAlmostEqual(after[i][2], 0.07, delta=0.0002)
        self.assertLess(after[0][2], after[i][2])
        self.assertEqual(after, rows[10]["result"])
        self.assertEqual(rows[11]["result"]["surfaces"], 2)
        self.assertEqual(rows[11]["result"]["failed_pairs"], 0)

    def test_curve_weights_stale_topology_and_rollback(self):
        setup = """
c = bpy.data.curves.new("Wire", "CURVE")
c.dimensions = "3D"
wire = bpy.data.objects.new("Wire", c)
bpy.context.scene.collection.objects.link(wire)
wire.location = (0.5, 0.5, 0)
wire.scale = (2.0, 1.5, 0.5)
wire.rotation_euler.z = 1.0
s = c.splines.new("NURBS")
s.points.add(2)
s.order_u = 3
for i, p in enumerate(s.points):
    p.co = ((i-1)*0.1, 0, 0.02, 1.0+i)
    p.tilt = 0.25
"""
        point = ("eval", "[list(s.points[1].co),s.points[1].tilt]")
        move = dict(MOVE, followers=["Wire"])
        rows = stream(
            PANEL, ("exec", setup), ("shape", "bind", {"source": "Grid", "name": "Wire"}),
            point, ("shape", "fit", move), point, HASH, ("exec", "s.points.add(1)"),
            ("shape", "fit", move), HASH, point, status=1,
        )
        self.assertGreater(rows[5]["result"][0][2], 0.13)
        self.assertEqual(rows[5]["result"][0][3], 2)
        self.assertEqual(rows[5]["result"][1], 0.25)
        self.assertIn("Topology changed", str(rows[8]))
        self.assertEqual(rows[6]["result"], rows[9]["result"])
        self.assertEqual(rows[5]["result"], rows[10]["result"])

    def test_dashes_end_treatment_and_failure_cleanup(self):
        dashed = dict(TRACE, dash=[0.1, 0.1], inset=0.05)
        cyclic = dict(TRACE, name="Loop", closed=True)
        rows = stream(
            PANEL, ("shape", "trace", dashed), PATH, ("shape", "trace", cyclic),
            ("shape", "trace", dict(TRACE, name="TooFar", max_distance=0.01)),
            ("shape", "trace", dict(TRACE, name="Collapsed", points=[[0, 0, 0.1], [0, 0, 0.3]])),
            ("eval", "[len(bpy.data.curves),len(bpy.data.objects)]"),
            status=1,
        )
        self.assertEqual(rows[1]["result"]["splines"], 4)
        self.assertAlmostEqual(rows[2]["result"][0][0], 0.15)
        self.assertAlmostEqual(rows[2]["result"][-1][0], 0.25)
        self.assertTrue(rows[3]["result"]["cyclic"])
        self.assertIn("projection limit", str(rows[4]))
        self.assertIn("collapsed", str(rows[5]))
        self.assertEqual(rows[6]["result"], [2, 3])
