# SPDX-License-Identifier: GPL-2.0-or-later
"""Assembly operations through the installed engine, using only synthetic geometry."""

from pathlib import Path
import tempfile
import unittest

from test_cli import EXE, ROOT, call
from test_shapes import stream


PANEL = (
    "shape",
    "patch",
    {
        "name": "Grid",
        "u": 10,
        "v": 10,
        "bottom": [[0, 0, 0], [1, 0, 0]],
        "top": [[0, 1, 0], [1, 1, 0]],
        "left": [[0, 0, 0], [0, 1, 0]],
        "right": [[1, 0, 0], [1, 1, 0]],
    },
)
MOVE = {"objects": ["Grid"], "source": [[0.5, 0.5, 0]], "target": [[0.5, 0.5, 0.06]], "radius": 0.9}
HASH = ("eval", 'hash(tuple(tuple(v.co) for v in bpy.data.objects["Grid"].data.vertices))')


class Assembly(unittest.TestCase):
    def test_nested_insert_clearance(self):
        setup = """
import numpy as np
for name, radius in [("Insert", 0.012), ("Surround", 0.0125)]:
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=radius)
    bpy.context.object.name = name

def insert():
    return np.array([tuple(v.co) for v in bpy.data.objects["Insert"].data.vertices])

original = insert()
"""
        move = dict(
            objects=["Insert"],
            source=[[0, 0, 0]],
            target=[[0.002, 0, 0]],
            radius=0.04,
            core_radius=0.018,
            strict=True,
            check_pairs=[["Insert", "Surround"]],
        )
        gap = ("shape", "gap", {"source": "Insert", "target": "Surround"})
        rows = stream(
            ("exec", setup),
            gap,
            ("shape", "fit", move),
            ("eval", "np.array_equal(original, insert())"),
            ("shape", "fit", dict(move, objects=["Insert", "Surround"])),
            gap,
            ("eval", "float(np.max(abs(insert()-original-[.002,0,0])))"),
            status=1,
        )
        self.assertIn("intersect", str(rows[2]))
        self.assertTrue(rows[3]["result"])
        self.assertTrue(rows[4]["ok"])
        self.assertEqual(rows[5]["result"]["overlap_pairs"], 0)
        self.assertAlmostEqual(
            rows[1]["result"]["min_median_max"][0], rows[5]["result"]["min_median_max"][0], delta=1e-8
        )
        self.assertLess(rows[6]["result"], 1e-8)

    def test_sleeve_example_after_reopening(self):
        with tempfile.TemporaryDirectory() as td:
            call(str(ROOT / "examples/assembly.py"), td)
            rows = stream(
                ("open", str(Path(td) / "assembly.blend")),
                ("validate",),
                ("shape", "tape", {"name": "Sleeve", "label": "middle"}),
                ("shape", "tape", {"name": "Sleeve", "label": "lower"}),
                ("shape", "transfer", {"followers": ["Sleeve.Low", "Band"]}),
                ("shape", "gap", {"source": "Band", "target": "Sleeve"}),
            )
            self.assertEqual(rows[1]["result"]["meshes"], 3)
            self.assertAlmostEqual(rows[2]["result"]["length"], 6.7, delta=1e-5)
            self.assertAlmostEqual(rows[3]["result"]["length"], 5.32, delta=1e-5)
            self.assertLess(rows[4]["result"]["max_move"], 1e-7)
            self.assertEqual(rows[5]["result"]["overlap_pairs"], 0)
            self.assertGreater(rows[5]["result"]["min_median_max"][0], 0.02)

    def test_pin_distance_and_failed_reduction(self):
        rows = stream(
            PANEL,
            ("shape", "patch", dict(PANEL[2], name="Other", u=1, v=1)),
            ("shape", "bind", {"source": "Grid", "name": "Other", "pins": [[0, 120]], "max_distance": 0.1}),
            ("shape", "bind", {"source": "Grid", "name": "Other", "pins": [[0, 0]], "max_distance": 0.1}),
            ("shape", "lod", {"source": "Other", "name": "TooSmall", "ratio": 0.5}),
            ("eval", "sorted(bpy.data.objects.keys())"),
            ("shape", "lod", {"source": "Grid", "name": "Reduction", "ratio": 0.6}),
            ("eval", "sorted(bpy.data.objects.keys())"),
            status=1,
        )
        self.assertEqual([r["ok"] for r in rows], [True, True, False, True, False, True, True, True])
        self.assertIn("distance", str(rows[2]))
        self.assertEqual(rows[5]["result"], ["Grid", "Other"])
        self.assertEqual(rows[7]["result"], ["Grid", "Other", "Reduction"])

    @unittest.skipIf(EXE == ROOT / "cli/blender-app.sh", "Native radial field requires the fork")
    def test_native_field_and_jacobian(self):
        results = stream(
            (
                "exec",
                """
import numpy as np
from bl_shape import geometry as g
from mathutils.geometry import radial_field

native = g._native_field
if native is not radial_field:
    raise RuntimeError("Missing native field")
x = np.random.default_rng(7).uniform(-0.3, 0.7, (4100, 3))
src = np.array([[0.0, 0, 0], [0.48, 0.1, 0]])
dst = src + [[0.0, 0.03, -0.02], [0.015, -0.04, 0]]
errors = []
for core in (0.0, 0.17):
    f = g.LandmarkField(src, dst, 0.71, core_radius=core)
    y, J = f(x), f.jacobian(x)
    finite = np.stack([(f(x + e) - f(x - e)) / (2e-6) for e in 1e-6 * np.eye(3)], axis=2)
    g._native_field = None
    try:
        errors.extend(
            [np.max(abs(y - f(x))), np.max(abs(J - f.jacobian(x))), np.max(abs(J - finite))]
        )
    finally:
        g._native_field = native
p = src + [0.1, 0.02, 0.03]
errors.extend([np.max(abs(f(p) - p - (dst - src))), np.max(abs(f.jacobian(p) - np.eye(3)))])
for bad in (
    lambda: g.LandmarkField(src, dst, 0.71, core_radius=0.25),
    lambda: radial_field(x.astype("f"), src, dst, 0.71),
):
    try:
        bad()
    except ValueError:
        continue
    raise RuntimeError("Invalid field input accepted")
""",
            ),
            ("eval", "float(max(errors))"),
        )
        self.assertLess(results[1]["result"], 1e-8)

    def test_keys_normals_rig_and_rollback(self):
        setup = """
import numpy as np
import bl_shape as sh
from bl_shape import deform, transport

o = bpy.data.objects["Grid"]
o.scale = (1.8, 0.9, 1.5)
o.rotation_euler.z = 0.27
base = o.shape_key_add(name="Neutral")
raised = o.shape_key_add(name="Raised", from_mix=False)
raised.points[60].co.z = 0.06
tip = o.shape_key_add(name="Tip", from_mix=False)
tip.relative_key = raised
tip.points[60].co.z = 0.075
o.data.normals_split_custom_set([(0, 0, 1)] * len(o.data.loops))
bpy.ops.object.armature_add()
rig = bpy.context.object
rig.name = "Arm"
rig.select_set(False)
o.select_set(True)
bpy.context.view_layer.objects.active = o
bpy.context.view_layer.update()


def record():
    return (
        tuple(tuple(v.co) for v in o.data.vertices),
        tuple(tuple(tuple(v.co) for v in k.points) for k in o.data.shape_keys.key_blocks),
        tuple(rig.data.bones[0].head_local),
        tuple(rig.data.bones[0].tail_local),
    )


prior = record()
normal = np.array([tuple(n.vector) for n in o.data.corner_normals])
mat = np.array(o.matrix_world)[:3, :3]
origin = np.array(prior[0][60]) @ mat.T
f = sh.LandmarkField([origin], [origin + [0, 0, 0.07]], 1.6)
opts = dict(
    objects=["Grid"],
    source=[origin],
    target=[origin + [0, 0, 0.07]],
    radius=1.6,
    strict=True,
    armatures=["Arm"],
)
preview = sh.fit(**opts, preview=True)
unchanged = prior == record()
actual = deform.publish


def fail(flag):
    if flag:
        raise ValueError("synthetic write failure")


def interrupted(writes):
    actual([*writes, transport.Write(fail, False, True)])


deform.publish = interrupted
try:
    sh.fit(**opts)
except ValueError as error:
    if str(error) != "synthetic write failure":
        raise
else:
    raise RuntimeError("expected failure")
finally:
    deform.publish = actual
rolled_back = prior == record()
norm_err = np.max(abs(normal - np.array([tuple(n.vector) for n in o.data.corner_normals])))
report = sh.fit(**opts)
after = record()
ideal = f(np.array(prior[1]).reshape(-1, 3) @ mat.T)
key_err = np.max(abs(ideal - np.array(after[1]).reshape(-1, 3) @ mat.T))
bone_err = np.max(abs(f(prior[2:]) - after[2:]))
indices = [loop.vertex_index for loop in o.data.loops]
local = np.linalg.inv(mat) @ f.jacobian(np.array(prior[0]) @ mat.T) @ mat
expected = np.einsum("ni,nij->nj", normal, np.linalg.inv(local)[indices])
expected /= np.linalg.norm(expected, axis=1, keepdims=True)
normal_change = np.max(abs(expected - normal))
direction_error = np.max(abs(expected - [tuple(n.vector) for n in o.data.corner_normals]))
"""
        result = stream(
            PANEL,
            ("exec", setup),
            (
                "eval",
                "[unchanged,rolled_back,tip.relative_key==raised,bpy.context.object==o,bpy.context.selected_objects==[o],bpy.context.mode=='OBJECT']",
            ),
            ("eval", "[float(v) for v in (norm_err,key_err,bone_err,normal_change,direction_error)]"),
            ("eval", "report"),
        )
        self.assertEqual(result[2]["result"], [True] * 6)
        old, key, bone, change, err = result[3]["result"]
        self.assertLess(max(old, err), 0.0003)
        self.assertGreater(change, 0.01)
        self.assertLess(max(key, bone), 2e-7)
        self.assertEqual(
            [result[-1]["result"][key] for key in ("key_blocks", "bones", "custom_normals")], [3, 1, 400]
        )

    def test_key_outside_neutral_surface(self):
        result = stream(
            PANEL,
            (
                "exec",
                """
o = bpy.data.objects["Grid"]
o.shape_key_add(name="Basis")
k = o.shape_key_add(name="Lift")
k.points[60].co.z = 1
""",
            ),
            ("shape", "fit", dict(MOVE, source=[[0.5, 0.5, 1]], target=[[0.5, 0.5, 1.03]], radius=0.2)),
            ("eval", "k.points[60].co.z"),
        )
        self.assertEqual(result[2]["result"]["max_move"], 0)
        self.assertAlmostEqual(result[-1]["result"], 1.03, places=6)

    def test_contacts_only_exempt_unchanged_triangles(self):
        setup = """
import bl_shape as sh

a = [[-1, -1, 0], [1, -1, 0], [0, 1, 0]]
b = [[0, -0.5, -1], [0, -0.5, 1], [0, 0.5, 0.1]]
c = [[x + 5, y, z] for x, y, z in a]
sh.make_mesh("Fold", a + b + c, [[0, 1, 2], [3, 4, 5], [6, 7, 8]])
sh.make_mesh("Probe", [[x + 5, y, z + 0.01] for x, y, z in a], [[0, 1, 2]])
"""
        move = dict(objects=["Fold"], source=[[5, 1, 0]], target=[[5, 1, 0.04]], radius=0.5, strict=True)
        safe = dict(move, allow_existing_contacts=True)
        rows = stream(
            ("exec", setup),
            ("shape", "fit", move),
            ("shape", "fit", dict(safe, check_pairs=[["Fold", "Probe"]])),
            ("eval", "bpy.data.objects['Fold'].data.vertices[8].co.z"),
            ("shape", "fit", safe),
            ("shape", "fit", dict(safe, source=[[0, 1, 0]], target=[[0, 1, 0.04]])),
            status=1,
        )
        self.assertEqual([r["ok"] for r in rows], [True, False, False, True, True, False])
        self.assertIn("Probe", str(rows[2]))
        self.assertEqual(rows[3]["result"], 0)
        self.assertEqual(rows[4]["result"]["existing_contacts"], 1)

    def test_lod_chained_transfer_and_persistence(self):
        with tempfile.TemporaryDirectory() as td:
            path = str(Path(td) / "test.blend")
            rows = stream(
                PANEL,
                ("shape", "lod", {"source": "Grid", "name": "Low", "ratio": 0.55}),
                (
                    "exec",
                    """
import bl_shape as sh

sh.make_mesh("Detail", [[0.2, 0.2, 0.04], [0.7, 0.2, 0.04], [0.5, 0.62, 0.04]], [[0, 1, 2]])
""",
                ),
                ("shape", "bind", {"source": "Low", "name": "Detail", "max_distance": 0.05}),
                ("shape", "tape", {"name": "Grid", "label": "span", "path": [0, 10], "closed": False}),
                ("exec", "bpy.data.objects['Grid'].name='Renamed'"),
                ("save", path),
            )
            self.assertEqual(rows[1]["result"]["pins"], 40)
            self.assertLess(rows[1]["result"]["triangles"], 150)
            results = stream(
                ("open", path),
                ("shape", "tape", {"name": "Renamed", "label": "span"}),
                (
                    "shape",
                    "fit",
                    dict(MOVE, objects=["Renamed"], radius=1.6, core_radius=0.8, followers=["Detail", "Low"]),
                ),
                ("shape", "transfer", {"followers": ["Detail", "Low"]}),
                ("eval", "sorted(bpy.context.scene.objects.keys())"),
                (
                    "eval",
                    "[min(v.co.z for v in bpy.data.objects[name].data.vertices) for name in ('Low','Detail')]",
                ),
            )
            self.assertAlmostEqual(results[1]["result"]["length"], 1.0)
            self.assertEqual(results[2]["result"]["objects"], ["Renamed", "Low", "Detail"])
            self.assertLess(results[3]["result"]["max_move"], 1e-7)
            self.assertEqual(results[4]["result"], ["Detail", "Low", "Renamed"])
            for z, goal in zip(results[5]["result"], [0.06, 0.10]):
                self.assertAlmostEqual(z, goal, places=6)

    def test_stale_topology_and_cycle_leave_mesh_untouched(self):
        rows = stream(
            PANEL,
            ("shape", "lod", {"source": "Grid", "name": "Low", "ratio": 0.65}),
            ("shape", "bind", {"source": "Low", "name": "Grid"}),
            ("shape", "tape", {"name": "Low", "label": "guide", "path": [0, 1], "closed": False}),
            ("exec", "bpy.data.objects['Low'].data.flip_normals()"),
            HASH,
            ("shape", "fit", dict(MOVE, followers=["Low"])),
            HASH,
            ("shape", "tape", {"name": "Low", "label": "guide"}),
            status=1,
        )
        self.assertEqual([r["ok"] for r in rows], [True, True, False, True, True, True, False, True, False])
        self.assertEqual(rows[5]["result"], rows[7]["result"])
        for i in (6, 8):
            self.assertIn("topology", str(rows[i]).lower())

    def test_multiple_cuts_and_pin(self):
        tube = {
            "name": "Tube",
            "sections": [[0, 1, -1, 1], [2, 1, -1, 1]],
            "steps": 12,
            "segments": 48,
            "cap": False,
        }
        waist = {"name": "Tube", "label": "waist"}
        rim = {"name": "Tube", "label": "rim"}
        move = {
            "name": "Tube",
            "targets": {"waist": 6.43, "rim": 6.16},
            "radius": 1.25,
            "pins": [[0, -1, 0]],
            "controls": 8,
            "tolerance": 5e-6,
        }
        rows = stream(
            ("shape", "loft", tube),
            ("shape", "tape", dict(waist, at=0.45, recut=True)),
            ("shape", "tape", dict(rim, at=1.62)),
            ("shape", "resize", dict(move, preview=True)),
            ("shape", "tape", waist),
            ("shape", "resize", move),
            ("shape", "tape", waist),
            ("shape", "tape", rim),
            ("shape", "section", {"name": "Tube", "at": [0.45]}),
            ("eval", "list(bpy.data.objects['Tube'].data.vertices[0].co)"),
        )
        self.assertEqual(rows[1]["result"], rows[4]["result"])
        self.assertLess(rows[5]["result"]["max_error"], 5e-6)
        self.assertAlmostEqual(rows[6]["result"]["length"], 6.43, delta=5e-6)
        self.assertAlmostEqual(rows[7]["result"]["length"], 6.16, delta=5e-6)
        self.assertAlmostEqual(rows[8]["result"]["cuts"][0]["length"], 6.43, delta=5e-6)
        for actual, expected in zip(rows[9]["result"], [0, -1, 0]):
            self.assertAlmostEqual(actual, expected, delta=1e-9)

    def test_pca_fits_an_unseen_width_and_rejects_infeasible_goal(self):
        setup = """
import bl_shape as sh
import numpy as np

for name, x in [("Sheet", 1.0), ("Small", 0.8), ("Large", 1.6)]:
    sh.make_mesh(name, [[-x, 0, 0], [x, 0, 0], [x, 1, 0], [-x, 1, 0]], [[0, 1, 2, 3]])
sh.make_mesh("Detail", [[-1,0,0],[1,0,0],[1,1,.05],[-1,1,.05]], [[0,1,2,3]])
"""
        tape = {"name": "Sheet", "label": "width"}
        opts = {
            "name": "Sheet",
            "regions": [{"examples": ["Small", "Large"], "components": 1, "residual": ["Sheet", "Detail"]}],
            "targets": {"width": 2.6},
            "tolerance": 1e-6,
        }
        rows = stream(
            ("exec", setup),
            ("shape", "tape", dict(tape, path=[[-0.99, 0, 0], [0.99, 0, 0]], closed=False)),
            ("shape", "tape", dict(tape, path=[0, 1], closed=False, replace=True)),
            ("shape", "morph", dict(opts, landmarks=[{"vertex": 0, "target": [-1, 0, 0.2]}])),
            ("shape", "tape", tape),
            ("shape", "morph", opts),
            ("shape", "tape", tape),
            ("eval", "bpy.data.objects['Sheet'].data.vertices[2].co.z"),
            (
                "eval",
                "[[v.co.x for v in bpy.data.objects[n].data.vertices] for n in ('Small','Large','Sheet')]",
            ),
            status=1,
        )
        self.assertAlmostEqual(rows[1]["result"]["length"], 1.98, places=6)
        self.assertFalse(rows[3]["ok"])
        self.assertIn("residual", str(rows[3]))
        self.assertEqual(rows[4]["result"]["length"], 2.0)
        self.assertAlmostEqual(rows[6]["result"]["length"], 2.6, places=6)
        self.assertAlmostEqual(rows[7]["result"], 0.05, places=6)
        for coords, x in zip(rows[-1]["result"], (0.8, 1.6, 1.3)):
            self.assertAlmostEqual(coords[0], -x, places=6)
            self.assertAlmostEqual(coords[1], x, places=6)

    def test_region_blending_overlap_and_uncovered_vertices(self):
        setup = """
import bl_shape as sh

for name, z in [("Sheet", 0), ("High", 1)]:
    o = sh.make_mesh(name, [[0, 0, z], [1, 0, z], [1, 1, z], [0, 1, z]], [[0, 1, 2, 3]])
    o.vertex_groups.new(name="Front").add([0, 1], 1.0, "REPLACE")
    o.vertex_groups.new(name="Side").add([1, 2], 1.0, "REPLACE")
"""
        regions = [{"group": g, "modes": ["High"]} for g in ("Front", "Side")]
        opts = {"name": "Sheet", "regions": regions, "landmarks": [{"vertex": 0, "target": [0, 0, 0.3]}]}
        rows = stream(
            ("exec", setup),
            ("shape", "morph", dict(opts, preview=True)),
            ("shape", "morph", dict(opts, overlap=1.0)),
            ("eval", "[v.co.z for v in bpy.data.objects['Sheet'].data.vertices]"),
        )
        self.assertGreater(rows[1]["result"]["overlap_energy"], 0.01)
        self.assertLess(rows[2]["result"]["overlap_energy"], 1e-10)
        for height, want in zip(rows[-1]["result"], [0.3, 0.3, 0.3, 0]):
            self.assertAlmostEqual(height, want, places=6)


if __name__ == "__main__":
    unittest.main()
