# SPDX-License-Identifier: GPL-2.0-or-later
"""Public modelling workflows in fresh BlenderCLI processes. No external assets."""

import json
from pathlib import Path
import tempfile
import unittest

from test_assembly import HASH, PANEL
from test_cli import call, invoke
from test_shapes import stream


COUNTS = ("eval", "[len(bpy.data.meshes), len(bpy.data.curves), len(bpy.data.objects)]")
PANEL_CURVED = ("shape", "patch", dict(PANEL[2], u=16, v=16, left=[[0, 0, 0], [0, .5, .2], [0, 1, 0]]))
FRAME = [[0, 1, 1], [1, 0, 0], [0, -1, 0]]
WAVE = dict(start=[0, .5, .14], end=[1, .5, .14], width=.45, wavelength=.55, height=.026,
            across=[0, 1, 0], bow=.05, seed=0)


class Modelling(unittest.TestCase):
    def test_example_saves_and_reopens_with_live_bindings(self):
        with tempfile.TemporaryDirectory() as folder:
            path = str(Path(folder, "panel.blend"))
            call("examples/surface_tools.py", path)
            edit = dict(objects=["Pad"], source=[[.5, .86, .02]], target=[[.5, .86, .045]],
                        radius=.18, followers="auto")
            audit = {"full": True, "curves": True,
                     "check_pairs": [{"pair": ["Pad", "Brush"], "mode": "allow"}]}
            roots = ("eval", "hash(tuple(tuple(s.points[0].co) for s in bpy.data.objects['Brush'].data.splines))")
            rows = stream(("exec", "sentinel = 1"), ("open", path), ("eval", "'sentinel' in globals()"),
                          ("validate",), ("shape", "audit", audit), roots, ("shape", "fit", edit),
                          roots, ("shape", "audit", audit))
            self.assertFalse(rows[2]["result"])
            self.assertEqual(rows[3]["result"]["meshes"], 3)
            self.assertTrue(rows[4]["result"]["ok"])
            self.assertCountEqual(rows[6]["result"]["objects"], ["Pad", "Stripe", "Brush"])
            self.assertNotEqual(rows[5]["result"], rows[7]["result"])
            self.assertTrue(rows[8]["result"]["ok"])

    def test_guide_recipes_in_clean_scenes(self):
        topics = invoke("shape", "guide", "{}")[0]["result"]
        self.assertTrue({"organic", "opening", "detail", "strands", "fabric", "landmarks", "checks"} <= topics.keys())
        guides = stream(*[("shape", "guide", {"topic": topic}) for topic in topics])
        requests = []
        for reply in guides:
            requests.append(("new",))
            requests.extend((row["cmd"], *row["args"]) for row in reply["result"]["commands"])
        for row in stream(*requests):
            if row["cmd"] == "shape":
                result = row["result"]
                self.assertTrue(result.get("ok", True))
                self.assertEqual(result.get("overlap_pairs", 0), 0)
                self.assertTrue(result.get("complete", True))

    def test_run_shares_live_globals_and_restores_process_state(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder, "stage.py")
            Path(folder, "studio_helper.py").write_text("factor = 2")
            script.write_text(
                "import sys, __main__, studio_helper\n"
                "assert __main__.__dict__ is globals() and len(sys.argv) == 1\n"
                "def shoot(): return value * studio_helper.factor\n"
                "assert shoot() == 6\n"
            )
            results = invoke("exec", "import sys; original = (sys.argv, sys.path); value = 3",
                             "run", str(script), "exec", "value = 4",
                             "eval", "[shoot(), original == (sys.argv, sys.path)]")
            self.assertEqual(results[-1]["result"], [8, True])
            failure = Path(folder, "broken.py")
            failure.write_text("value = -1\npartial = True\nraise ValueError('broken')")
            terminate = Path(folder, "exit.py")
            terminate.write_text("value = -2\nraise SystemExit(3)")
            sequence = [
                ("exec", "value = 3"), ("run", str(script)), ("run", str(failure)),
                ("eval", "[shoot(), 'partial' in globals()]"), ("run", str(terminate)),
                ("eval", "shoot()"), ("new",), ("eval", "'shoot' in globals()")
            ]
            data = "".join(json.dumps({"cmd": row[0], "args": row[1:]}) + "\n" for row in sequence)
            output = call("--stream", stdin=data.encode(), status=1)
            rows = [json.loads(line) for line in output.stdout.splitlines()]
            self.assertEqual(rows[2]["error"]["message"], "broken")
            self.assertEqual(rows[3]["result"], [6, False])
            self.assertIn("exited with 3", rows[4]["error"]["message"])
            self.assertEqual(rows[5]["result"], 6)
            self.assertFalse(rows[-1]["result"])

    def test_organic_fusion_and_bore(self):
        parts = [
            {"center": [0, 0, 0], "radii": [.5, .4, .3], "axes": [[0, 1, 0], [1, 0, 0], [0, 0, 1]]},
            {"start": [.25, 0, 0], "end": [.9, .1, 0], "radius": .23, "tip": .13},
            {"op": "subtract", "start": [0, 0, -.6], "end": [0, 0, .6], "radius": .14, "smooth": .04},
        ]
        opts = dict(name="Junction", parts=parts, voxel=.035, smooth=.12)
        rows = stream(
            ("shape", "volume", opts),
            ("shape", "audit", dict(name="Junction", intersections=True)), COUNTS,
            ("shape", "volume", dict(opts, name="Bad", voxel=1e-6)),
            ("shape", "volume", dict(opts, name="Bad", parts=[parts[-1]])), COUNTS, status=1,
        )
        m = rows[1]["result"]
        self.assertGreater(m["signed_volume"], 0)
        self.assertEqual(m["components"], 1)
        self.assertEqual(m["vertices"] - m["edges"] + m["faces"], 0)  # One through-bore.
        self.assertEqual(m["quads"], m["faces"])
        for key in ("boundary_edges", "inconsistent_edges", "overfull_edges", "overlap_pairs"):
            self.assertEqual(m[key], 0, key)
        self.assertFalse(rows[3]["ok"] or rows[4]["ok"])
        self.assertEqual(rows[2]["result"], rows[-1]["result"])

    def test_curved_opening_with_support_and_rollback(self):
        aperture = dict(source="Grid", name="Socket", center=[.5, .5, .1], u=[.16, 0, 0],
                        v=[0, .1, 0], pinch=.6, crown=.015, support="Lens", gap=.008)
        rows = stream(
            PANEL_CURVED, HASH,
            ("shape", "volume", dict(name="Lens", parts=[{"center": [.5, .5, -.08], "radius": .23}], voxel=.018)),
            ("shape", "aperture", aperture),
            ("shape", "audit", dict(name="Socket", intersections=True)),
            ("shape", "gap", {"source": "Socket", "target": "Lens"}), COUNTS,
            ("exec", 'bpy.data.objects["Lens"].location.z=.045'),
            ("shape", "aperture", dict(aperture, name="Fail")), COUNTS, HASH,
            ("exec", 'bpy.data.objects["Lens"].location.z=0'),
            ("shape", "aperture", dict(aperture, name="Fail", minimum=.02)), COUNTS, status=1,
        )
        result = rows[4]["result"]
        self.assertEqual(result["boundary_components"], 2)
        self.assertEqual(result["components"], 1)
        self.assertEqual(result["boundary_edges"], 64 + len(rows[3]["result"]["rim"]))
        self.assertEqual(result["overlap_pairs"], 0)
        self.assertEqual(rows[5]["result"]["overlap_pairs"], 0)
        self.assertIn("intersects", rows[8]["error"]["message"])
        self.assertEqual(rows[6]["result"], rows[9]["result"])
        self.assertEqual(rows[1]["result"], rows[10]["result"])
        self.assertIn("clearance", rows[12]["error"]["message"])
        self.assertEqual(rows[6]["result"], rows[13]["result"])

    def test_conform_follows_waves_and_checks_face_interiors(self):
        make = """import bl_shape as s
s.make_mesh('Trim', [[.2,.2,.35],[.8,.2,.35],[.8,.8,.38],[.2,.8,.38]], [[0,1,2,3]])"""
        cover = dict(source="Grid", template="Fine", name="Stamp", direction=[0, 0, -1],
                     offset=.012, relief=1, minimum=.002)
        wave = dict(name="Grid", waves=[WAVE], followers="auto")
        coords = ("eval", "[hash(tuple(tuple(v.co) for v in bpy.data.objects[n].data.vertices)) "
                          "for n in ('Fine', 'Stamp')]")
        rows = stream(
            PANEL_CURVED, ("exec", make), COUNTS,
            ("shape", "conform", dict(cover, template="Trim")), COUNTS,
            ("shape", "adapt", dict(source="Trim", name="Fine", max_length=.08, passes=5)), COUNTS,
            ("shape", "conform", dict(cover, preview=True)), COUNTS,
            ("shape", "conform", cover), coords,
            ("shape", "folds", dict(wave, preview=True)), coords,
            ("shape", "folds", wave), coords,
            ("shape", "gap", {"source": "Grid", "target": "Stamp"}), status=1,
        )
        self.assertIn("clearance", rows[3]["error"]["message"])
        self.assertEqual(rows[2]["result"], rows[4]["result"])
        self.assertEqual(rows[6]["result"], rows[8]["result"])
        self.assertAlmostEqual(rows[9]["result"]["height"][1], .042, places=6)
        self.assertEqual(rows[10]["result"], rows[12]["result"])
        self.assertEqual(rows[10]["result"][0], rows[14]["result"][0])
        self.assertNotEqual(rows[10]["result"][1], rows[14]["result"][1])
        self.assertEqual(rows[13]["result"]["objects"], ["Grid", "Stamp"])
        self.assertEqual(rows[15]["result"]["overlap_pairs"], 0)

    def test_wave_repeatability_slope_and_resolution(self):
        def fold(**settings):
            return ("shape", "folds", dict(name="Grid", waves=[dict(WAVE, **settings)], max_slope=.17))

        rows = stream(PANEL_CURVED, HASH, fold(wavelength=.005), HASH, fold(), HASH,
                      ("new",), PANEL_CURVED, fold(), HASH,
                      ("new",), PANEL_CURVED, fold(seed=12), HASH, status=1)
        self.assertIn("wavelength", rows[2]["error"]["message"])
        self.assertEqual(rows[1]["result"], rows[3]["result"])
        self.assertLessEqual(rows[4]["result"]["peak_slope"], .17)
        self.assertEqual(rows[5]["result"], rows[9]["result"])
        self.assertNotEqual(rows[9]["result"], rows[13]["result"])

    def test_partial_strands_obstacles_and_live_roots(self):
        args = dict(source="Grid", name="Fibers", count=64, segments=4, length=.2, radius=.0035,
                    spacing=.085, attempts=6, seed=16, avoid=["Roof"], bend=[.6, 0, 0])
        roof = ("shape", "patch", dict(PANEL[2], name="Roof"))
        path = ("eval", "hash(tuple(tuple(v.co) for s in bpy.data.objects['Fibers'].data.splines for v in s.points))")
        rows = stream(
            PANEL, roof, ("exec", "bpy.data.objects['Roof'].location = (.5, 0, .08)"),
            COUNTS, ("shape", "strands", dict(args, preview=True)), COUNTS,
            ("shape", "strands", args), ("shape", "gap", {"source": "Fibers", "target": "Roof"}),
            ("shape", "audit", {"name": "Fibers", "intersections": True}), path,
            ("shape", "fit", dict(objects=["Grid"], source=[[.25, .5, 0]], target=[[.25, .5, .02]],
                                  radius=.4, followers="auto")), path,
        )
        preview, result = rows[4]["result"], rows[6]["result"]
        self.assertEqual(rows[3]["result"], rows[5]["result"])
        self.assertEqual(preview["rejected"], result["rejected"])
        self.assertFalse(result["complete"])
        self.assertGreater(result["splines"], 5)
        for key in ("obstacle", "spacing"):
            self.assertGreater(result["rejected"][key], 0)
        self.assertEqual(rows[7]["result"]["overlap_pairs"], 0)
        self.assertEqual(rows[8]["result"]["overlap_pairs"], 0)
        self.assertEqual(rows[8]["result"]["components"], result["splines"])
        self.assertNotEqual(rows[9]["result"], rows[11]["result"])

    def test_pixel_landmark_on_named_surface_rejects_miss_and_overshoot(self):
        opts = dict(objects=["Grid"], landmarks={"dot": {"object": "Grid", "pixel": [521, 527]}},
                    views=[dict(frame=FRAME, size=[1000, 1000], pixels={"dot": [547, 525]})],
                    lock_depth=True, radius=.5, tolerance_px=.001)
        rows = stream(PANEL, HASH, ("shape", "solve", dict(opts, preview=True)), HASH,
                      ("shape", "solve", dict(opts, tolerance_px=1e-10)), HASH,
                      ("shape", "solve", dict(opts, landmarks={"dot": {"object": "Grid", "pixel": [-30, 21]}})),
                      HASH, ("shape", "solve", opts), HASH, status=1)
        self.assertIn("tolerance", rows[4]["error"]["message"])
        self.assertIn("missed", rows[6]["error"]["message"])
        for i in (3, 5, 7):
            self.assertEqual(rows[1]["result"], rows[i]["result"])
        self.assertNotEqual(rows[1]["result"], rows[9]["result"])
        self.assertLess(rows[8]["result"]["measured_max_error_px"], .001)
        self.assertEqual(rows[8]["result"]["reprojection"], rows[2]["result"]["reprojection"])
        self.assertAlmostEqual(rows[8]["result"]["measured_landmarks"]["dot"][2], 0)

    def test_weighted_landmarks_fit_real_vertices_and_fraction(self):
        refs = dict(a=[.25, .5, 0], b={"object": "Grid", "vertices": [59, 61], "weights": [1, 1]},
                    c=[.75, .5, 0])
        rule = {"kind": "fraction", "points": ["a", "b", "c"], "value": .54}
        args = dict(objects=["Grid"], landmarks=refs, pins=["a", "c"], constraints=[rule], radius=.45)
        rows = stream(
            PANEL, HASH, ("shape", "solve", dict(args, targets={"b": [.38, .5, 0]})), HASH,
            ("shape", "solve", args),
            ("eval", "sum(bpy.data.objects['Grid'].data.vertices[i].co.x for i in (59,61)) / 2"),
            ("exec", "bpy.data.objects['Grid'].vertex_groups.new(name='Band').add([59,61],1.0,'REPLACE')"),
            ("shape", "solve", dict(args, landmarks=dict(refs, b={"object": "Grid", "group": "Band"}),
                                    constraints=[dict(rule, value=.5)])),
            status=1,
        )
        self.assertFalse(rows[2]["ok"])
        self.assertEqual(rows[1]["result"], rows[3]["result"])
        self.assertAlmostEqual(rows[5]["result"], .52, places=5)
        self.assertAlmostEqual(rows[4]["result"]["measured_landmarks"]["b"][0], rows[5]["result"])
        self.assertAlmostEqual(rows[-1]["result"]["measured_landmarks"]["b"][0], .5, places=5)
