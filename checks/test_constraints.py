# SPDX-License-Identifier: GPL-2.0-or-later
"""Geometry, tolerance and failure checks on a real BlenderCLI worker."""

import json
import math
import tempfile
import unittest
from pathlib import Path

from test_cli import ROOT, call
from test_shapes import stream

FRONT = [[0.25, 0, 0, 0.5], [0, 0, -0.25, 0.5], [0, 0, 0, 1]]
SIDE = [[0, 0.25, 0, 0.5], [0, 0, -0.25, 0.5], [0, 0, 0, 1]]
BALL = ("add", "sphere", "Ball", {"shape": {"u_segments": 24, "v_segments": 12}})
PANEL = ("add", "plane", "Panel", {"shape": {"x_segments": 10, "y_segments": 10}})
HASH = ("eval", 'hash(tuple(tuple(v.co) for v in bpy.data.objects["Panel"].data.vertices))')


class Surfaces(unittest.TestCase):
    def test_weld_preserves_layer_names_and_remaps_weights(self):
        setup = """a,b=[bpy.data.objects[n] for n in ('A','B')]
b.data.materials.append(bpy.data.materials.new('Color'))
b.data.uv_layers.new(name='Paint')
a.vertex_groups.new(name='Left').add([0,1,2,3],.5,'REPLACE')
b.vertex_groups.new(name='Right').add([0,1,2,3],.5,'REPLACE')"""
        rows = stream(
            ("add", "plane", "A", {}),
            ("add", "plane", "B", {"location": [2, 0, 0]}),
            ("exec", setup),
            ("shape", "weld", {"objects": ["A", "B"]}),
            ("exec", 'o=bpy.data.objects["Welded"]'),
            ("eval", "[g.name for g in o.vertex_groups]"),
            ("eval", "[[(g.group,g.weight) for g in v.groups] for v in o.data.vertices if v.co.x==1]"),
            ("eval", "[p.material_index for p in o.data.polygons]"),
            ("eval", "[uv.name for uv in o.data.uv_layers]"),
        )
        self.assertEqual(rows[5]["result"], ["Left", "Right"])
        self.assertEqual(rows[6]["result"], [[[0, 0.25], [1, 0.25]]] * 2)
        self.assertEqual(rows[7]["result"], [0, 1])
        self.assertIn("Paint", rows[8]["result"])

    def test_blender_camera_projection(self):
        spec = {"type": "ORTHO", "ortho_scale": 4}
        views = [
            {"camera": "First", "aspect": 1, "points": {"a": [0.525, 0.49]}},
            {"camera": "Other", "aspect": 1, "points": {"a": [0.48, 0.49]}},
        ]
        rows = stream(
            PANEL,
            ("add", "camera", "First", {"location": [0, 0, 10], "shape": spec}),
            (
                "add",
                "camera",
                "Other",
                {"location": [10, 0, 0], "rotation_euler": [0, math.pi / 2, 0], "shape": spec},
            ),
            (
                "shape",
                "solve",
                {
                    "objects": ["Panel"],
                    "landmarks": {"a": {"object": "Panel", "vertex": 60}},
                    "radius": 2,
                    "views": views,
                },
            ),
        )
        for measured, wanted in zip(rows[-1]["result"]["landmarks"]["a"], (0.10, 0.04, 0.08)):
            self.assertAlmostEqual(measured, wanted, places=5)

    def test_closed_ridge_on_a_turned_part(self):
        # Seven rings with a bevel in the middle and a broad outer rim.
        make = {
            "name": "Collar",
            "sections": [
                [0, 1, -1, 1],
                [0.1, 0.9, -0.9, 0.9],
                [0.2, 0.8, -0.8, 0.8],
                [0.3, 0.7, -0.7, 0.7],
                [0.5, 0.7, -0.7, 0.7],
                [0.7, 0.7, -0.7, 0.7],
                [0.9, 0.7, -0.7, 0.7],
            ],
            "segments": 32,
            "steps": 1,
            "cap": False,
        }
        rows = stream(
            ("shape", "loft", make),
            (
                "exec",
                'o=bpy.data.objects["Collar"];o.vertex_groups.new(name="Area").add(list(range(len(o.data.vertices))),1,"REPLACE")',
            ),
            ("shape", "flow", {"source": "Collar", "group": "Area", "ridge": True, "offsets": [0.025, 0.06]}),
        )
        data = rows[-1]["result"]
        self.assertEqual(data["ridge"]["depth"], 3)
        self.assertAlmostEqual(data["ridge"]["mean_turn_degrees"], 45, delta=0.25)
        for ring in data["loops"]:
            self.assertEqual(ring["edges"], 32)
            self.assertTrue(ring["closed"])

    def test_lip_ridge_inside_transition(self):
        rows = stream(
            ("human", "head", {}),
            ("shape", "flow", {"source": "Head", "group": "Lips", "ridge": True, "offsets": [0.0012, 0.0024]}),
        )
        data = rows[1]["result"]
        self.assertGreater(data["ridge"]["depth"], 0)
        for loop in data["loops"]:
            self.assertTrue(loop["closed"])
            self.assertLess(loop["length"], 0.16)

    def test_flow_on_a_procedural_face(self):
        # Trace two closed offsets around the bend inside the orbital region.
        options = {
            "objects": ["Head", "Head.Eye.L", "Head.Eye.R"],
            "radius": 0.055,
            "landmarks": {"left": [0.032, -0.08, 0], "right": [-0.032, -0.08, 0]},
            "targets": {"left": [0.034, -0.08, 0]},
            "constraints": [{"kind": "symmetry", "normal": [1, 0, 0], "points": ["left", "right"]}],
        }
        rows = stream(
            ("human", "head", {}),
            (
                "shape",
                "flow",
                {"source": "Head", "group": "Orbit.L", "ridge": True, "offsets": [0.0012, 0.0024]},
            ),
            ("shape", "audit", {"name": "Flow", "intersections": True}),
            ("shape", "solve", options),
            ("shape", "gap", {"source": "Head", "target": "Head.Eye.L"}),
            ("shape", "gap", {"source": "Head", "target": "Head.Eye.R"}),
        )
        self.assertGreater(rows[1]["result"]["ridge"]["depth"], 0)
        for loop in rows[1]["result"]["loops"]:
            self.assertLess(loop["length"], 0.095)
            self.assertTrue(loop["closed"])
            self.assertEqual(loop["components"], 1)
        for key in (
            "boundary_edges",
            "overfull_edges",
            "inconsistent_edges",
            "degenerate_triangles",
            "overlap_pairs",
        ):
            self.assertEqual(rows[2]["result"][key], 0)
        self.assertAlmostEqual(rows[3]["result"]["landmarks"]["right"][0], -0.034, places=5)
        for row in rows[-2:]:
            self.assertEqual(row["result"]["overlap_pairs"], 0)
            self.assertGreater(row["result"]["min_median_max"][0], 0.0)

    def test_mismatched_rails_and_rollback(self):
        bottom = {
            "bottom": [[0, 0, 0], [1, 0, 0]],
            "top": [[0, 1, 0], [1, 1, 0]],
            "left": [[0, 0, 0], [0, 1, 0]],
            "right": [[1, 0, 0], [1, 1, 0]],
            "u": 12,
            "v": 2,
            "name": "Bottom",
        }
        top = {"start": [[0, 2, 0], [1, 2, 0]], "end": [[0, 1, 0], [1, 1, 0]], "steps": 2, "name": "Top"}
        weld = {"objects": ["Bottom", "Top"]}
        rows = stream(
            ("shape", "patch", bottom),
            ("shape", "blend", top),
            ("shape", "weld", {**weld, "closed": True}),
            ("eval", '("Welded" in bpy.data.meshes,"Welded" in bpy.data.objects)'),
            ("shape", "weld", weld),
            ("shape", "audit", {"name": "Welded", "intersections": True}),
            ("eval", '[len(bpy.data.objects[n].data.vertices) for n in ("Bottom","Top")]'),
            status=1,
        )
        self.assertFalse(rows[2]["ok"])
        self.assertEqual(rows[3]["result"], [False, False])
        result = rows[4]["result"]
        self.assertEqual((result["split_edges"], result["seam_edges"], result["flipped_sources"]), (11, 12, 1))
        self.assertEqual(rows[5]["result"]["components"], 1)
        self.assertEqual(rows[5]["result"]["overlap_pairs"], 0)
        self.assertEqual(rows[6]["result"], [39, 6])

    def test_weld_skips_only_interior_contacts(self):
        # Two overlapping triangles inside the first piece, away from its
        # boundary strip. A collision between different objects is still fatal.
        def surface(name, sign, z):
            v = [[i, sign * j, 0] for j in range(3) for i in range(3)]
            f = [[i, i + 1, i + 4, i + 3] for i in (0, 1, 3, 4)]
            for height in z:
                k = len(v)
                v.extend([[0, 0, height + 1], [1, 1, height], [1, -1, height], [-1, 0, height]])
                f.extend([[k + i for i in tri] for tri in [(0, 1, 2), (0, 2, 3), (0, 3, 1), (1, 3, 2)]])
            return ("add", "mesh", name, {"shape": {"vertices": v, "faces": f}})

        options = {"objects": ["A", "B"], "allow_existing_contacts": True}
        rows = stream(
            surface("A", 1, [3, 3.3]),
            surface("B", -1, [6]),
            ("shape", "weld", {"objects": ["A", "B"]}),
            ("shape", "weld", options),
            surface("C", -1, [3.6]),
            ("shape", "weld", {**options, "objects": ["A", "C"], "name": "Cross"}),
            status=1,
        )
        self.assertFalse(rows[2]["ok"])
        self.assertGreater(rows[3]["result"]["existing_contacts"], 0)
        self.assertFalse(rows[5]["ok"])
        self.assertIn("intersects", rows[5]["error"]["message"])

    def test_quintic_jets_and_refinement(self):
        # Offset rails along the same circle, with unequal spacing on each side.
        def row(t):
            return [[x, 2 * math.sin(t), 2 * math.cos(t)] for x in (0, 1)]

        args = {
            "start": row(0),
            "end": row(0.9),
            "before": row(-0.1),
            "before2": row(-0.4),
            "after": row(1.1),
            "after2": row(1.6),
            "continuity": "G2",
            "steps": 1,
        }
        rows = stream(
            ("exec", "from bl_shape.interpolation import Strip; import numpy as np"),
            ("exec", f"strip=Strip(**{ {k: v for k, v in args.items() if k != 'steps'}!r})"),
            (
                "exec",
                "v=strip.evaluate([0,1],1)[:,0]; a=strip.evaluate([0,1],2)[:,0]; speed=np.linalg.norm(v,axis=1)[:,None]",
            ),
            ("eval", "(v/speed).tolist()"),
            ("eval", "(a/speed**2).tolist()"),
            ("shape", "blend", {**args, "error": 0.001}),
            ("shape", "blend", {**args, "name": "Bad", "after2": None}),
            status=1,
        )
        for i, t in enumerate((0, 0.9)):
            for v, expected in zip(rows[3]["result"][i], [0, math.cos(t), -math.sin(t)]):
                self.assertAlmostEqual(v, expected, places=10)
            for v, expected in zip(rows[4]["result"][i], [0, -0.5 * math.sin(t), -0.5 * math.cos(t)]):
                self.assertAlmostEqual(v, expected, places=10)
        self.assertGreater(rows[5]["result"]["faces"], 8)
        self.assertFalse(rows[6]["ok"])

    def test_adaptive_budget_and_flat_surface(self):
        rows = stream(
            BALL,
            PANEL,
            ("shape", "adapt", {"source": "Ball", "budget": 300, "error": 0.005}),
            ("shape", "adapt", {"source": "Ball", "error": 0.005}),
            ("shape", "adapt", {"source": "Panel", "error": 0.00001, "name": "Flat"}),
            ("shape", "audit", {"name": "Refined"}),
            status=1,
        )
        self.assertFalse(rows[2]["ok"])
        refined = rows[3]["result"]
        self.assertGreater(refined["estimated_error_before"], 0.005)
        self.assertLessEqual(refined["estimated_error_after"], 0.005)
        self.assertTrue(refined["converged"])
        self.assertEqual(rows[4]["result"]["splits"], [])
        self.assertEqual(rows[5]["result"]["boundary_edges"], 0)

    def test_multiple_feature_contours_and_weight_groups(self):
        # Same seed on a sphere at two spacings, with an unrelated vertex group.
        rows = stream(
            BALL,
            ("exec", 'g=bpy.data.objects["Ball"].vertex_groups.new(name="Base");g.add([0],.45,"REPLACE")'),
            ("shape", "flow", {"source": "Ball", "seeds": [[0, 0, 1]], "offsets": [0.37, 0.62]}),
            ("eval", '[g.name for g in bpy.data.objects["Flow"].vertex_groups]'),
            ("eval", 'bpy.data.objects["Flow"].vertex_groups["Base"].weight(0)'),
            ("shape", "audit", {"name": "Flow", "intersections": True}),
            ("shape", "flow", {"source": "Ball", "offsets": [0.3], "name": "Auto"}),
            ("shape", "flow", {"source": "Ball", "offsets": [100], "name": "Invalid"}),
            status=1,
        )
        for loop in rows[2]["result"]["loops"]:
            self.assertEqual((loop["closed"], loop["edges"], loop["components"]), (True, 24, 1))
        self.assertEqual(rows[3]["result"], ["Base", "Contour.001", "Contour.002"])
        self.assertAlmostEqual(rows[4]["result"], 0.45, places=5)
        self.assertEqual(rows[5]["result"]["overlap_pairs"], 0)
        self.assertTrue(rows[6]["result"]["loops"][0]["closed"])
        self.assertFalse(rows[7]["ok"])

    def test_cut_near_a_vertex_reuses_the_corner(self):
        # A near-hit on an irregular strip used to pass the command and
        # then fail the separate area audit with a sliver at the corner.
        rows = stream(
            ("human", "head", {"seed": 0}),
            (
                "shape",
                "flow",
                {"source": "Head", "group": "Orbit.L", "ridge": True, "offsets": [0.0012, 0.0024]},
            ),
            ("shape", "audit", {"name": "Flow", "intersections": True}),
        )
        self.assertEqual(rows[2]["result"]["degenerate_triangles"], 0)
        self.assertEqual(rows[2]["result"]["overlap_pairs"], 0)
        self.assertLess(max(r["max_snap"] for r in rows[1]["result"]["loops"]), 1.0e-6)

    def test_oblique_section(self):
        rows = stream(
            ("add", "cube", "Block", {}),
            ("shape", "section", {"name": "Block", "axis": [1, 1, 1], "at": [0, 3], "loops": True}),
        )
        a, b = rows[1]["result"]["cuts"]
        self.assertEqual(a["unresolved_components"], 0)
        loop = a["loops"][0]
        self.assertAlmostEqual(loop["area"], 3 * math.sqrt(3))
        self.assertAlmostEqual(loop["perimeter"], 6 * math.sqrt(2))
        self.assertLess(loop["harmonic_rms"]["8"], loop["harmonic_rms"]["1"])
        self.assertEqual(b["loops"], [])


class Solves(unittest.TestCase):
    def test_recessed_profile_without_convex_hull_change(self):
        # A support-only fit would accept the straight cylinder unchanged.
        contour = []
        for sign in (1, -1):
            for i in range(65):
                z = sign * (i / 32 - 1)
                width = 0.25 * (1 - 0.18 * math.cos(z * math.pi / 2) ** 2)
                contour.append([0.5 + sign * width, 0.5 - 0.25 * z])
        views = [
            {"contour": contour, "size": [256, 256], "profile_rows": 32, "matrix": matrix}
            for matrix in (FRONT, SIDE)
        ]
        rows = stream(
            (
                "shape",
                "loft",
                {
                    "name": "Can",
                    "sections": [[-1, 1, -1, 1], [1, 1, -1, 1]],
                    "segments": 32,
                    "steps": 24,
                    "cap": "quads",
                },
            ),
            ("shape", "match", {"objects": ["Can"], "views": views, "controls": 64, "tolerance": 0.5}),
            ("shape", "section", {"name": "Can", "at": [0, 0.9]}),
        )
        report = rows[1]["result"]
        self.assertGreater(report["initial_rms_px"], 4.0)
        self.assertLess(report["final_rms_px"], 0.5)
        middle, end = rows[2]["result"]["cuts"]
        for width in middle["spans"]:
            self.assertAlmostEqual(width, 1.64, delta=0.035)
        for width in end["spans"]:
            self.assertGreater(width, 1.95)

    def test_shell_and_thickness_during_bend(self):
        fit = {
            "objects": ["Shell"],
            "source": [[0, 0, 0.1]],
            "target": [[0, 0, -0.03]],
            "radius": 1.2,
            "thickness": [{"shell": "Shell", "minimum": 0.095, "maximum": 0.12}],
        }
        rows = stream(
            PANEL,
            ("shape", "shell", {"source": "Panel", "thickness": 0.1}),
            ("shape", "fit", fit),
            ("shape", "audit", {"name": "Shell", "intersections": True}),
            ("shape", "thickness", {"objects": ["Shell"], "rules": [{"shell": "Shell", "preserve": True}]}),
        )
        self.assertAlmostEqual(rows[1]["result"]["measured"]["mean"], 0.1, places=6)
        layer = rows[2]["result"]["thickness"][0]
        self.assertLess(layer["before"]["minimum"], 0.09)
        self.assertGreaterEqual(layer["after"]["minimum"], 0.095 - 0.00001)
        self.assertLessEqual(layer["max_error"], 0.00001)
        self.assertEqual(rows[3]["result"]["boundary_edges"], 0)
        self.assertEqual(rows[3]["result"]["overlap_pairs"], 0)
        self.assertEqual(rows[4]["result"]["thickness"][0]["iterations"], 0)

    def test_paired_layers_cycle_and_conflicting_pin(self):
        rule = {"surface": "Panel", "base": "Rest", "minimum": 0.15}
        rows = stream(
            PANEL,
            ("add", "plane", "Rest", {"location": [0, 0, -0.1]}),
            HASH,
            (
                "shape",
                "solve",
                {
                    "objects": ["Panel"],
                    "landmarks": {"anchor": {"object": "Panel", "vertex": 60}},
                    "targets": {"anchor": [0, 0, 0]},
                    "radius": 1,
                    "thickness": [rule],
                },
            ),
            (
                "shape",
                "thickness",
                {
                    "objects": ["Panel", "Rest"],
                    "rules": [rule, {"surface": "Rest", "base": "Panel", "minimum": 0.1}],
                },
            ),
            HASH,
            ("shape", "thickness", {"objects": ["Panel"], "rules": [rule]}),
            ("shape", "gap", {"source": "Panel", "target": "Rest"}),
            status=1,
        )
        self.assertFalse(rows[3]["ok"])
        self.assertIn("fixed landmark", rows[3]["error"]["message"])
        self.assertFalse(rows[4]["ok"])
        self.assertEqual(rows[2]["result"], rows[5]["result"])
        self.assertAlmostEqual(rows[7]["result"]["min_median_max"][0], 0.15, places=5)

    def test_relations_and_straight_chain(self):
        points = {
            "root": [0, 0, 0],
            "middle": [1, 0, 0],
            "tip": [2, 0, 0],
            "left": [0, 1, 0],
            "right": [0, -1, 0],
        }
        rules = [
            {"kind": "symmetry", "points": ["left", "right"], "normal": [0, 1, 0]},
            {"kind": "ratio", "points": ["left", "right", "root", "tip"], "value": 1.25},
            {"kind": "plane", "points": ["right"], "normal": [0, 0, 1]},
            {"kind": "perimeter", "points": ["root", "left", "tip", "right"], "value": 2 + 2 * math.sqrt(3.56)},
        ]
        solve = {
            "objects": ["Panel"],
            "landmarks": points,
            "pins": ["root", "left"],
            "targets": {"tip": [1.6, 0, 0]},
            "chains": [
                {
                    "points": ["root", "middle", "tip"],
                    "pole": [0, 0, 1],
                    "minimum_angle": 90,
                    "maximum_angle": 120,
                }
            ],
            "constraints": rules,
            "radius": 3,
        }
        rows = stream(
            PANEL,
            HASH,
            ("shape", "solve", {**solve, "targets": {"tip": [2.3, 0, 0]}}),
            HASH,
            ("shape", "solve", solve),
            status=1,
        )
        self.assertFalse(rows[2]["ok"])
        self.assertEqual(rows[1]["result"], rows[3]["result"])
        solved = rows[4]["result"]
        self.assertLessEqual(solved["max_error"], 1.0e-5)
        self.assertAlmostEqual(solved["landmarks"]["middle"][2], 0.6)
        self.assertEqual(solved["landmarks"]["root"], [0, 0, 0])

    def test_measurements_and_example_prior(self):
        def sample(length):
            return {"origin": [0, 0, 0], "a": [length, 0, 0], "b": [0, 0.5 * length, 0]}

        opts = {
            "objects": ["Panel"],
            "landmarks": sample(1),
            "radius": 2,
            "pins": ["origin"],
            "prior": {"samples": [sample(0.8), sample(1.2)]},
            "constraints": [{"kind": "distance", "points": ["origin", "a"], "value": 1.1}],
        }
        rows = stream(PANEL, ("shape", "solve", opts))
        result = rows[1]["result"]
        self.assertAlmostEqual(result["landmarks"]["b"][1], 0.55, places=4)
        self.assertAlmostEqual(result["landmarks"]["a"][0], 1.1, places=5)

    def test_perspective_triangulation_with_rollback(self):
        # Target is (.03,.05,.04) under an orthographic and a perspective view.
        side = [[0.5, 1, 0, 2], [0.5, 0, -1, 2], [1, 0, 0, 4]]
        views = [
            {"matrix": FRONT, "points": {"p": [0.5075, 0.49]}},
            {"matrix": side, "points": {"p": [0.5 + 0.05 / 4.03, 0.5 - 0.04 / 4.03]}},
        ]
        solve = {
            "objects": ["Panel"],
            "landmarks": {"p": {"object": "Panel", "vertex": 60}},
            "radius": 1.5,
            "views": views,
            "tolerance": 1.0e-8,
        }
        rows = stream(
            PANEL,
            HASH,
            ("shape", "solve", {**solve, "views": [views[0], views[0]]}),
            ("shape", "solve", {**solve, "views": [views[0], {"matrix": SIDE, "points": {"p": [0.5, 0.3]}}]}),
            HASH,
            ("shape", "solve", solve),
            ("eval", 'list(bpy.data.meshes["Panel"].vertices[60].co)'),
            status=1,
        )
        self.assertEqual(rows[1]["result"], rows[4]["result"])
        self.assertFalse(rows[2]["ok"])
        self.assertFalse(rows[3]["ok"])
        self.assertLessEqual(rows[5]["result"]["max_error"], 1.0e-8)
        for x, y in zip(rows[6]["result"], (0.03, 0.05, 0.04)):
            self.assertAlmostEqual(x, y, places=6)

    def test_png_match_and_nonconvergence(self):
        with tempfile.TemporaryDirectory() as tmp:
            call(str(ROOT / "examples/shape_solve.py"), tmp)
            report = json.loads((Path(tmp) / "fit.json").read_text())
            self.assertLess(report["final_rms_px"], 0.35)
            self.assertGreater(report["initial_rms_px"], 10)
            for x, y in zip(report["dimensions"], (2.3, 1.7, 2.4)):
                self.assertAlmostEqual(x, y, delta=0.025)
            views = [
                {"image": str(Path(tmp) / name), "matrix": matrix}
                for name, matrix in (("front.png", FRONT), ("side.png", SIDE))
            ]
            rows = stream(
                PANEL,
                HASH,
                ("eval", "len(bpy.data.images)"),
                (
                    "shape",
                    "match",
                    {"objects": ["Panel"], "views": views, "tolerance": 0.00001, "iterations": 1},
                ),
                ("eval", "len(bpy.data.images)"),
                HASH,
                status=1,
            )
            self.assertFalse(rows[3]["ok"])
            self.assertEqual(rows[2]["result"], rows[4]["result"])
            self.assertEqual(rows[1]["result"], rows[5]["result"])


if __name__ == "__main__":
    unittest.main()
