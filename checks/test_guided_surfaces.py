# SPDX-License-Identifier: GPL-2.0-or-later
"""End-to-end shape tests using only synthetic rails, measurements and assemblies."""

import unittest

from test_cli import invoke


SETUP = """
import bpy
import bl_shape as shape
import numpy as np
from copy import deepcopy
from bl_shape.deform import snapshot

def rejected(fn):
    try:
        fn()
    except (TypeError, ValueError):
        return
    raise AssertionError("Expected a rejected request")

def xyz(name):
    return snapshot(name).before
"""


class GuidedSurfaces(unittest.TestCase):
    def test_calibrated_views_round_trip_and_independent_checks(self):
        invoke("exec", SETUP + """
from bl_shape.projection import Projection
config = deepcopy(shape.SHAPES["calibrate"])
points = np.array(list(config["landmarks"].values()))
for view in config["views"]:
    view["principal"] = [351, 227]
    view["pixels"] = {k: [x+31, y-13] for k,(x,y) in view["pixels"].items()}
    view["check_pixels"] = {"h": view["pixels"].pop("h")}
    view["check_pixels"]["h"][0] += 27
result = shape.calibrate(**config, tolerance_px=1.e-5, cameras=["A","B"])
for view, report in zip(result["views"], result["reports"]):
    assert abs(report["focal_px"] - 600) < 1.e-6, report
    assert abs(report["check_errors_px"]["h"] - 27) < 1.e-6
    a = Projection.from_view(view).project(points)
    b = Projection.from_view({"camera":report["camera"]}, 640/480).project(points)
    assert np.max(abs((a-b)*view["size"])) < .01
rejected(lambda: shape.calibrate(**config, cameras=["Unused", "A"]))
assert "Unused" not in bpy.data.objects
view = config["views"][1]
view["pixels"] = dict(list(view["pixels"].items())[:4])
rejected(lambda: shape.calibrate(**config, cameras=["Unused","Other"]))
assert len(bpy.data.cameras) == 2
""")

    def test_seeded_camera_with_outlier_and_planar_points(self):
        invoke("exec", SETUP + """
config = deepcopy(shape.SHAPES["calibrate"])
p = config["landmarks"]
v = config["views"][0]
seed = dict(eye=[.05,.05,-5.1],target=[0,0,0],up=[0,-1,0])
flat = dict(v, pixels=dict(list(v["pixels"].items())[:4]), focal_px=600, initial=seed)
r = shape.calibrate(p,[flat],tolerance_px=.001)
assert r["reports"][0]["rms_px"] < .001
bad = dict(v, pixels={**v["pixels"], "h":[510,381]}, focal_px=600,initial=seed)
report = shape.calibrate(p,[bad],robust_px=2)["reports"][0]
assert report["beyond_robust_scale"] == ["h"], report
assert report["max_px"] > 80 and report["errors_px"]["a"] < .2
rejected(lambda: shape.calibrate(p,[bad],robust_px=2,tolerance_px=1,cameras=["Fail"]))
assert "Fail" not in bpy.data.objects
rejected(lambda: shape.calibrate(p,[dict(v,check_pixels={"a":[0,0]})]))
rejected(lambda: shape.calibrate(p,[dict(v,pixels={k:[1,2] for k in p})]))
""")

    def test_match_surface_anchor_in_two_outlines(self):
        invoke("exec", SETUP + """
panel = dict(shape.SHAPES["patch"], u=8, v=8, left=[[0,0,0],[0,1,0]])
shape.command("shape","patch",panel)
before = xyz("Panel")
views = [dict(size=[1000,1000],contour=[[.1,.1],[.9,.1],[.9,.9],[.1,.9]],
              matrix=[[.8,0,z,.1],[0,-.8,0,.9],[0,0,0,1]],pixels={"center":[500+50*z,500]})
         for z in [0.,.4]]
opts = dict(objects=["Panel"],views=views,landmarks={"center":{"object":"Panel","vertex":40}},
            controls=20,radius=.6,tolerance=.2,tolerance_px=.25,regularization=.001,landmark_weight=4)
trial = shape.match(**opts,preview=True)
assert trial["measured_max_error_px"] < .001
assert np.array_equal(before,xyz("Panel"))
rejected(lambda: shape.match(**dict(opts,tolerance_px=0.,iterations=1)))
rejected(lambda: shape.match(**dict(opts,landmarks={"center":[.5,.5,0]})))
assert np.array_equal(before,xyz("Panel"))
r = shape.match(**opts)
assert len(r["reprojection"]) == 2 and r["reprojection"] == trial["reprojection"]
assert r["final_rms_px"] < r["initial_rms_px"] and abs(xyz("Panel")[40,2]-.05) < 1.e-5
""")

    def test_network_nonuniform_crossings_and_extra_rail_samples(self):
        invoke("exec", SETUP + """
x, y = [0.,.25,1.], [0.,.6,1.]
rows = [[[u,v,0] for u in x] for v in y]
cols = [[[u,v,0] for v in y] for u in x]
rows[1] = [[t,t,.6,h] for t,h in zip([0,.125,.25,.625,1],[0,.07,0,.12,0])]
opts = dict(rows=rows, columns=cols, u_knots=x, v_knots=y, u=4, v=3)
p, faces = shape.network(**opts)
grid = p.reshape(7,9,3)
assert np.allclose(grid[3,::2,2], [0,.07,0,.12,0])
assert np.allclose(grid[::3,::4].transpose(1,0,2),cols)
assert len(faces) == 48
shape.command("shape","network",dict(opts,name="Surface"))
assert shape.audit(name="Surface",intersections=True)["overlap_pairs"] == 0
cols[1][1][-1] = .01
rejected(lambda: shape.command("shape","network",dict(opts,name="Bad")))
assert "Bad" not in bpy.data.objects
rejected(lambda: shape.network(**dict(opts,u_knots=[0,0,1])))
rejected(lambda: shape.network([[[0,0,0]]*2]*2,[[[0,0,0]]*2]*2))
""")

    def test_concave_aperture_preserves_corners_and_source(self):
        invoke("exec", SETUP + """
shape.command("shape","network",shape.SHAPES["network"])
p = xyz("Skin")
corners = [[-1,-1],[1,-1],[1,.6],[.4,.6],[.4,0],[-.4,0],[-.4,1],[-1,1]]
opts = dict(source="Skin", name="Cut", center=[.5,.5,.12], u=[.15,0,0], v=[0,.13,0], crown=.01)
rejected(lambda: shape.aperture(**opts, outline=[[-1,-1],[1,1],[1,-1],[-.5,.8]]))
rejected(lambda: shape.aperture(**opts, outline=corners,pinch=.1))
assert "Cut" not in bpy.data.objects
r = shape.aperture(**opts,outline=corners)
rim = xyz("Cut")[r["rim"]]
for x,y in corners:
    assert np.min(np.linalg.norm(rim-[.5+.15*x,.5+.13*y,.12],axis=1)) < 1.e-6
assert np.array_equal(p,xyz("Skin"))
a = shape.audit(name="Cut",intersections=True)
assert a["boundary_components"] == 2 and a["components"] == 1
assert a["boundary_edges"] == 64 + len(rim)
assert not (a["overlap_pairs"] or a["inconsistent_edges"] or a["degenerate_triangles"])
""")

    def test_moving_assembly_and_grouped_contact_policy(self):
        invoke("exec", SETUP + """
for action in ("audit", "section", "gap"):
    assert callable(getattr(shape,action))
pivot = bpy.data.objects.new("Pivot",None)
bpy.context.scene.collection.objects.link(pivot)
def cube(name,location):
    bpy.ops.mesh.primitive_cube_add(size=.4,location=location)
    bpy.context.object.name = name
    return bpy.context.object
arm = cube("Arm",(2,0,0))
arm.parent = pivot
stop = cube("Stop",(.1,2,.1))
before = xyz("Arm")
r = shape.sweep(pivot="Pivot", axis=[0,0,1], angles=[0,90,180,90], max_reports=1)
assert [a["failed_pairs"] for a in r["samples"]] == [0,1,0,1], r
assert r["truncated"] and r["contacts"][0]["sample"] == 1 and not r["ok"]
assert np.array_equal(xyz("Arm"),before)
rejected(lambda: shape.sweep(moving=["Arm"],obstacles=["Arm"],axis=[1,0,0],distances=[1]))
stop.location = (2.5,0,.1)
r = shape.sweep(moving=["Arm"],axis=[1,0,0],distances=[0,.06,.2],minimum=.05)
assert [c["status"] for c in r["contacts"]] == ["insufficient_clearance","intersection"],r
stop.location = (2.2,.1,.05)
cube("Mate",(2.45,.2,0))
groups = {"Moving":["Arm"],"Static":["Stop","Mate"]}
rules = [dict(pair=["Stop","Mate"],mode="allow")]
a = shape.audit(full=True,check_pairs=rules,group_by=groups)
assert not a["ok"] and a["failed_pairs"] == 1 and a["accepted_overlaps"] == 1, a
outside,inside = a["contact_groups"]
assert outside["groups"] == ["Moving","Static"] and outside["undeclared"] == 1
assert inside["groups"] == ["Static","Static"] and inside["accepted"] == 1
rejected(lambda:shape.audit(full=True,group_by={"one":["Arm"],"two":["Arm"]}))
assert shape.gap("Arm","Stop")["overlap_pairs"] > 0
assert shape.section("Arm",axis="Z",at=[0])["cuts"][0]["length"] > 0
""")
