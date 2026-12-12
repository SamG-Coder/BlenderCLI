# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise the public CLI without any character assets or external modelling runtime."""

import json
import tempfile
import unittest
from pathlib import Path

from test_cli import invoke


def stream(*rows, status=0):
    data = b"".join((json.dumps({"cmd": row[0], "args": row[1:]}) + "\n").encode() for row in rows)
    return invoke("--stream", stdin=data, status=status)


class Shapes(unittest.TestCase):
    def test_help_and_examples(self):
        info, options, groups = [r["result"] for r in invoke("help", "human", "help", "shape", "help")]
        self.assertIn("human", info["verbs"])
        self.assertIn("shape", info["verbs"])
        self.assertIn("eye_spacing", options["parameters"])
        self.assertIn("blend", groups)
        messages = stream(*[("shape", kind, config) for kind, config in groups.items()])
        self.assertTrue(all(x["ok"] for x in messages))

    def test_cross_sections_and_volume(self):
        opts = {"name": "Test", "sections": [[0, 2, -1, 1], [1, 2, -1, 1]], "segments": 96, "cap": "quads"}
        results = stream(
            ("shape", "loft", opts),
            ("shape", "audit", {"name": "Test", "intersections": True}),
            ("shape", "section", {"name": "Test", "at": [-10, 0.5, 3]}),
        )
        result = results[1]["result"]
        self.assertEqual(result["quads"], result["faces"])
        self.assertEqual(result["boundary_edges"], 0)
        self.assertEqual(result["wire_edges"], 0)
        self.assertEqual(result["overlap_pairs"], 0)
        self.assertAlmostEqual(result["signed_volume"], 6.283, delta=0.008)
        a, b, c = results[2]["result"]["cuts"]
        self.assertIsNone(a["spans"])
        self.assertIsNone(c["spans"])
        self.assertEqual(b["spans"], [4, 2])
        self.assertAlmostEqual(b["length"], 9.688, delta=0.01)
        cube = invoke("add", "cube", "Block", "{}", "shape", "section", '{"name":"Block","axis":"Y","at":[0]}')
        self.assertEqual(cube[-1]["result"]["cuts"][0]["length"], 8.0)

    def test_patch_and_blend(self):
        patch = {
            "name": "P",
            "bottom": [[0, 0, 0], [1, 0, 0]],
            "top": [[0, 1, 0], [1, 1, 0]],
            "left": [[0, 0, 0], [0, 0.5, 0.3], [0, 1, 0]],
            "right": [[1, 0, 0], [1, 1, 0]],
            "u": 4,
            "v": 4,
        }
        blend = {
            "name": "B",
            "start": [[0, 0, 0], [1, 0, 0]],
            "end": [[0, 1, 1], [1, 1, 1]],
            "before": [[0, -1, 0], [1, -1, 0]],
            "after": [[0, 1, 2], [1, 1, 2]],
            "steps": 32,
        }
        rows = stream(
            ("shape", "patch", patch),
            ("shape", "audit", {"name": "P"}),
            ("eval", 'list(bpy.data.meshes["P"].vertices[10].co)'),
            ("shape", "blend", blend),
            ("eval", 'list(bpy.data.meshes["B"].vertices[2].co)'),
            ("shape", "patch", dict(patch, name="Fail", left=[[2, 0, 0], [1, 1, 1]])),
            ("eval", "len(bpy.data.meshes)"),
            status=1,
        )
        self.assertEqual(rows[1]["result"]["boundary_edges"], 16)
        self.assertEqual(rows[1]["result"]["boundary_components"], 1)
        self.assertEqual(rows[1]["result"]["wire_edges"], 0)
        self.assertAlmostEqual(rows[2]["result"][2], 0.3, places=6)
        self.assertGreater(rows[4]["result"][1], 20 * rows[4]["result"][2])
        self.assertFalse(rows[5]["ok"])
        self.assertEqual(rows[6]["result"], 2)

    def test_world_fit_and_rollback(self):
        fit = {
            "objects": ["A", "B"],
            "source": [[3, 1, 1]],
            "target": [[3.1, 1, 1]],
            "pins": [[1, 1, 1]],
            "radius": 2.6,
            "mirror": True,
        }
        rows = stream(
            ("add", "cube", "A", {"location": [2, 0, 0]}),
            ("add", "cube", "B", {"location": [-2, 0, 0]}),
            ("shape", "fit", fit),
            ("shape", "fit", dict(fit, objects=["A", "missing"])),
            ("shape", "fit", dict(fit, target=[[0, 1, 1]], radius=2.0)),
            ("shape", "fit", dict(fit, pins=fit["source"])),
            (
                "eval",
                'min((v.co.x+1)**2+(v.co.y-1)**2+(v.co.z-1)**2 for v in bpy.data.objects["A"].data.vertices)',
            ),
            ("inspect",),
            status=1,
        )
        self.assertEqual([r["ok"] for r in rows], [True, True, True, False, False, False, True, True])
        self.assertLess(rows[2]["result"]["landmark_error"], 1.0e-8)
        bounds = {obj["name"]: obj["world_bounds"] for obj in rows[-1]["result"]["objects"]}
        self.assertAlmostEqual(bounds["A"][1][0], 3.1, places=5)
        self.assertAlmostEqual(bounds["B"][0][0], -3.1, places=5)
        self.assertLess(rows[-2]["result"], 1.0e-12)  # Only the pinned corner must stay fixed.

    def test_reject_bad_edit_and_creation(self):
        rows = stream(
            ("add", "cube", "Test", {}),
            ("edit", "Test", {"location": [3, 2, 1], "scale": [1, 2]}),
            ("add", "cube", "X", {"name": "Test"}),
            ("add", "cube", "Y", {"shape": {"size": float("inf")}}),
            ("shape", "loft", {"sections": [[0, 1, -1, 1], [0, 1, -1, 1]]}),
            ("human", "head", {"shape": {"jaw_width": 2}}),
            ("inspect",),
            status=1,
        )
        self.assertEqual([r["ok"] for r in rows], [True, False, False, False, False, False, True])
        (item,) = rows[-1]["result"]["objects"]
        self.assertEqual(item["name"], "Test")
        self.assertEqual(item["position"], [0.0, 0.0, 0.0])
        invoke("add", "cube", "Bad", '{"shape":{"size":1e999}}', status=2)

    def test_intersections_on_evaluated_mesh(self):
        rows = stream(
            ("add", "cube", "A", {}),
            ("add", "cube", "B", {"location": [3, 0, 0]}),
            ("shape", "gap", {"source": "A", "target": "B"}),
            ("edit", "B", {"location": [1, 0.2, 0.1]}),
            ("shape", "gap", {"source": "A", "target": "B"}),
            ("modifier", "A", "SUBSURF", {"levels": 1}),
            ("shape", "audit", {"name": "A"}),
        )
        self.assertAlmostEqual(rows[2]["result"]["min_median_max"][0], 1.0)
        self.assertEqual(rows[2]["result"]["overlap_pairs"], 0)
        self.assertGreater(rows[4]["result"]["overlap_pairs"], 0)
        self.assertGreater(rows[6]["result"]["vertices"], 8)

    def test_editable_head_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "model.blend"
            rows = invoke(
                "human",
                "head",
                "validate",
                "save",
                path,
                "new",
                "open",
                path,
                "shape",
                "audit",
                '{"name":"Head","intersections":true}',
                "shape",
                "gap",
                '{"source":"Head","target":"Head.Eye.L"}',
                "shape",
                "gap",
                '{"source":"Head","target":"Head.Eye.R"}',
            )
            self.assertEqual(rows[1]["result"]["meshes"], 3)
            info = rows[-3]["result"]
            for k in (
                "boundary_edges",
                "overfull_edges",
                "degenerate_triangles",
                "overlap_pairs",
                "inconsistent_edges",
            ):
                self.assertEqual(info[k], 0)
            self.assertEqual(info["faces"], info["quads"])
            self.assertEqual(info["components"], 1)
            self.assertGreater(info["signed_volume"], 0)
            for eye in rows[-2:]:
                self.assertEqual(eye["result"]["overlap_pairs"], 0)
                self.assertGreater(eye["result"]["min_median_max"][0], 0)

    def test_seed_and_overrides(self):
        read = ("eval", 'hash(tuple(tuple(v.co) for v in bpy.data.objects["Head"].data.vertices))')
        rows = stream(
            ("human", "head", {"seed": 13}),
            read,
            ("new",),
            ("human", "head", {"seed": 13}),
            read,
            ("new",),
            ("human", "head", {"seed": 13, "shape": {"nose_projection": 1}}),
            read,
        )
        self.assertEqual(rows[1]["result"], rows[4]["result"])
        self.assertNotEqual(rows[1]["result"], rows[7]["result"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
