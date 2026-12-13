# SPDX-License-Identifier: GPL-2.0-or-later
"""Reference fitting, editable details, material compression and layer constraints."""

import unittest

from test_assembly import HASH, MOVE, PANEL
from test_paths import PATH, TRACE
from test_shapes import stream


class SurfaceEdits(unittest.TestCase):
    def test_single_calibrated_view_preserves_depth_in_pixels(self):
        ortho = [[.5, 0, 0, 0], [0, .5, 0, 0], [0, 0, 0, 1]]
        perspective = [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 2]]
        for matrix in (ortho, perspective):
            with self.subTest(matrix=matrix):
                view = {"matrix": matrix, "size": [800, 400], "pixels": {"point": [224, 102]}}
                options = {"objects": ["Grid"], "landmarks": {"point": {"object": "Grid", "vertex": 60}},
                           "views": [view], "radius": .9, "tolerance": 1e-7}
                rows = stream(
                    PANEL, HASH, ("shape", "solve", options),
                    ("shape", "solve", dict(options, lock_depth=True, preview=True)), HASH,
                    ("shape", "solve", dict(options, lock_depth=True)),
                    ("eval", 'list(bpy.data.objects["Grid"].data.vertices[60].co)'),
                    ("shape", "solve", dict(options, lock_depth=True, views=[dict(view, size=[0, 200])])),
                    status=1,
                )
                self.assertFalse(rows[2]["ok"])
                self.assertEqual(rows[1]["result"], rows[4]["result"])
                self.assertTrue(rows[5]["result"]["depth_locked"])
                self.assertLess(rows[5]["result"]["max_image_error_px"], 0.001)
                for got, expected in zip(rows[6]["result"], (.56, .51, 0)):
                    self.assertAlmostEqual(got, expected, places=6)
                self.assertFalse(rows[7]["ok"])

    def test_followers_auto_handles_chains_and_stale_bindings(self):
        rows = stream(
            PANEL, ("shape", "patch", dict(PANEL[2], name="Cover")),
            ("shape", "bind", {"source": "Grid", "name": "Cover"}),
            ("shape", "trace", dict(TRACE, source="Cover")), PATH, HASH,
            ("shape", "fit", dict(MOVE, followers="auto", preview=True)), PATH, HASH,
            ("shape", "fit", dict(MOVE, followers="auto")), PATH, HASH,
            ("exec", 'bpy.data.objects["Bead"].data.splines[0].points.add(1)'),
            ("shape", "fit", dict(MOVE, followers="auto")), HASH, status=1,
        )
        self.assertEqual(rows[6]["result"]["objects"], ["Grid", "Cover", "Bead"])
        self.assertEqual(rows[4]["result"], rows[7]["result"])
        self.assertEqual(rows[5]["result"], rows[8]["result"])
        self.assertGreater(max(p[2] for p in rows[10]["result"]), 0.02)
        self.assertIn("Topology changed", rows[13]["error"]["message"])
        self.assertEqual(rows[11]["result"], rows[14]["result"])

    def test_paint_stays_on_connected_surface_and_moves_with_driver(self):
        fixture = """
import bl_shape
a = [(0,0,0),(1,0,0),(0,1,0),(0,0,.002),(1,0,.002),(0,1,.002)]
o = bl_shape.make_mesh("Layers",a,[(0,1,2),(3,4,5)])
"""
        mark = {"name": "Layers", "attribute": "Marks", "points": [[0, 0, -.01]],
                "radius": .1, "color": [1, .3, 0, 1], "opacity": .5}
        read = ("eval", "[p.color[0] for p in o.data.color_attributes['Marks'].data]")
        rows = stream(
            ("exec", fixture), ("shape", "paint", dict(mark, preview=True)),
            ("eval", "len(o.data.color_attributes)"), ("shape", "paint", mark), read,
            ("shape", "paint", mark),
            ("shape", "fit", {"objects": ["Layers"], "source": [[0, 0, 0]], "target": [[0, 0, -.01]],
                               "radius": .4}), read,
            ("shape", "paint", dict(mark, max_distance=.001, points=[[0, 0, 10]])),
            ("shape", "paint", dict(mark, points=[[.4, .4, 0]])), read, status=1,
        )
        self.assertEqual(rows[2]["result"], 0)
        self.assertEqual(rows[4]["result"], [.5, 0, 0, 0, 0, 0])
        self.assertEqual(rows[7]["result"], [.75, 0, 0, 0, 0, 0])
        self.assertFalse(rows[8]["ok"] or rows[9]["ok"])
        self.assertEqual(rows[7]["result"], rows[-1]["result"])

    def test_compression_tension_resolution_and_clearance(self):
        strain = {"rest": "Rest", "direction": [1, 0, 0], "wavelength": .5}
        args = {"name": "Grid", "strain": strain, "max_slope": .3}
        rows = stream(
            PANEL, ("shape", "patch", dict(PANEL[2], name="Rest")), HASH,
            ("shape", "folds", args),
            ("exec", 'bpy.data.objects["Rest"].scale.x = 1.08'),
            ("shape", "folds", dict(args, strain=dict(strain, wavelength=.2))),
            ("shape", "folds", dict(args, preview=True)), HASH,
            ("exec", 'bpy.data.objects["Rest"].scale.y = .8'),
            ("shape", "folds", args),
            ("eval", '[v.co.z for v in bpy.data.objects["Grid"].data.vertices]'),
            status=1,
        )
        self.assertIn("compression", rows[3]["error"]["message"])
        self.assertIn("wavelength", rows[5]["error"]["message"])
        self.assertEqual(rows[2]["result"], rows[7]["result"])
        preview, final = rows[6]["result"], rows[9]["result"]
        self.assertAlmostEqual(preview["strain"]["peak_slack"], .08, places=5)
        self.assertLess(final["strain"]["peak_amplitude"], preview["strain"]["peak_amplitude"])
        self.assertLessEqual(final["peak_slope"], .3)
        self.assertGreater(max(rows[10]["result"]), .01)
        self.assertLess(min(rows[10]["result"]), -.01)

    def test_relax_preserves_pins_edges_and_budget(self):
        options = {"name": "Grid", "limit": .009, "pins": [61]}
        query = ("eval", "[list(o.data.vertices[i].co) for i in (0,60,61)]")
        rows = stream(
            PANEL, ("exec", 'o=bpy.data.objects["Grid"]; o.data.vertices[60].co.z=.04; o.data.update()'),
            HASH, query, ("shape", "relax", dict(options, preview=True)), HASH,
            ("shape", "relax", options), query,
        )
        self.assertEqual(rows[2]["result"], rows[5]["result"])
        self.assertLessEqual(rows[6]["result"]["max_move"], .009001)
        a, b = rows[3]["result"], rows[7]["result"]
        self.assertEqual([a[0], a[2]], [b[0], b[2]])
        self.assertLess(b[1][2], a[1][2])

    def test_layers_project_edge_interiors_without_publishing_preview(self):
        # The narrow strip passes directly under an edge, far from all vertices and face centres.
        fixture = """
import bl_shape
o = bl_shape.make_mesh("Top",[(0,0,.02),(1,0,.02),(0,1,.02)],[(0,1,2)])
bl_shape.make_mesh("Base",[(.45,-.4,0),(.55,-.4,0),(.55,.05,0),(.45,.05,0)],[(0,1,2,3)])
"""
        options = {"objects": ["Top"], "rules": [{"surface": "Top", "base": "Base", "minimum": .05}]}
        rows = stream(
            ("exec", fixture), ("shape", "thickness", dict(options, preview=True)),
            ("eval", "o.data.vertices[0].co.z"), ("shape", "thickness", options),
            ("shape", "audit", {"full": True, "check_pairs": [{"pair": ["Base", "Top"], "minimum": .04998}]}),
        )
        self.assertAlmostEqual(rows[2]["result"], .02)
        self.assertGreater(rows[3]["result"]["thickness"][0]["clearance_samples_added"], 0)
        self.assertTrue(rows[4]["result"]["ok"])
