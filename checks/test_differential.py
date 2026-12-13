# SPDX-License-Identifier: GPL-2.0-or-later
"""Analytic surfaces through the installed BlenderCLI. No external model fixtures."""

import json
import unittest

from test_cli import invoke

GRID = """
import numpy as np
from bl_shape import make_mesh, quads
x,y=np.meshgrid(np.linspace(-0.3,0.3,13),np.linspace(-0.3,0.3,13))
faces=quads(np.arange(x.size).reshape(x.shape))
"""


class Differential(unittest.TestCase):
    def measure(self, setup, vertices):
        return invoke(
            "exec", setup, "shape", "differential", json.dumps({"name": "Surface", "vertices": vertices})
        )[-1]["result"]

    def test_plane_and_uv(self):
        setup = (
            GRID
            + """
mesh=make_mesh("Surface",np.column_stack((x.ravel(),y.ravel(),x.ravel()*0)),faces).data
uv=mesh.uv_layers.new(name="Chart")
coords=np.column_stack((x.ravel()*3,y.ravel()))[faces.ravel()]
coords[len(coords)//2:,0]+=1
uv.uv.foreach_set("vector",coords.astype("f").ravel())
"""
        )
        result = self.measure(setup, [0, 84])
        self.assertEqual(result["fitted"], 121)
        self.assertEqual(result["oriented"], 0)
        self.assertEqual(result["samples"][1]["k"], [0, 0])
        self.assertIsNone(result["samples"][0]["k"])
        self.assertIsNone(result["alignment_degrees"])
        self.assertEqual(result["uv_seams"], 12)
        self.assertAlmostEqual(result["uv_ratio"]["median"], 3, places=5)

    def test_cylinder_world_scale(self):
        data = self.measure(
            """
import numpy as np
from bl_shape import make_mesh, quads
angle,z=np.meshgrid(np.arange(64)*np.pi/32,np.arange(7)*0.1)
p=np.stack((np.cos(angle),np.sin(angle),z),axis=-1).reshape(-1,3)
o=make_mesh("Surface",p,quads(np.arange(len(p)).reshape(7,64),True))
o.scale=(2,2,2)
""",
            [192],
        )
        sample = data["samples"][0]
        self.assertAlmostEqual(sample["k"][0], 0, places=5)
        self.assertAlmostEqual(sample["k"][1], 0.5, places=5)
        self.assertAlmostEqual(abs(sample["direction_max"][1]), 1, places=5)
        self.assertAlmostEqual(data["alignment_degrees"]["median"], 0, places=4)
        self.assertEqual(data["saddle_fraction"], 0)

    def test_saddle(self):
        data = self.measure(
            GRID
            + """
p=np.column_stack((x.ravel(),y.ravel(),(x*y).ravel()))
make_mesh("Surface",p,faces)
""",
            [84],
        )
        self.assertGreater(data["saddle_fraction"], 0.99)
        a, b = data["samples"][0]["k"]
        self.assertAlmostEqual(a, -1, places=2)
        self.assertAlmostEqual(b, 1, places=2)
        self.assertGreater(data["alignment_degrees"]["median"], 40)

    def test_isotropic_sphere_and_invalid_uv(self):
        data = self.measure(
            """
from bl_shape import make_mesh
points=[[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]]
faces=[[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]]
obj=make_mesh("Surface",points,faces)
layer=obj.data.uv_layers.new()
layer.uv.foreach_set("vector",[0.0]*48)
""",
            [0],
        )
        self.assertEqual(data["samples"][0]["k"], [1, 1])
        self.assertIsNone(data["samples"][0]["direction_max"])
        self.assertEqual(data["invalid_uv_corners"], 24)
        self.assertIsNone(data["uv_ratio"])

    def test_regular_caps(self):
        for segments in [6, 42, 256, 258]:
            params = {
                "name": "Surface",
                "sections": [[0, 1, -1, 1], [2, 1, -1, 1]],
                "segments": segments,
                "cap": "quads",
            }
            rows = invoke(
                "shape",
                "loft",
                json.dumps(params),
                "shape",
                "differential",
                '{"name":"Surface"}',
                "shape",
                "audit",
                '{"name":"Surface","intersections":true}',
            )
            a, b = rows[1]["result"], rows[2]["result"]
            self.assertEqual(a["quads"], a["faces"])
            self.assertEqual(a["boundary_edges"] + a["nonmanifold_or_reversed_edges"], 0)
            self.assertEqual(b["degenerate_triangles"] + b["overlap_pairs"], 0)
            if 8 <= segments <= 256:
                self.assertEqual(a["irregular_interior"], 8)

    def test_procedural_head(self):
        row = invoke("human", "head", "shape", "differential", '{"name":"Head"}')[-1]["result"]
        self.assertEqual(row["adjacent_3_5"], 0)
        self.assertEqual(row["fitted"], row["vertices"])
        self.assertEqual(row["valence_interior"]["3"] - row["valence_interior"]["5"], 8)
