# SPDX-License-Identifier: GPL-2.0-or-later
"""Make a flexible panel with a recessed lens, bound trim and a brush strip."""

import json
from pathlib import Path
import sys

import bpy
import bl_shape as shape


def remove_template(obj):
    mesh = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)


def color(name, rgb, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1.0)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = mat.diffuse_color
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Roughness"].default_value = 0.32
    bpy.data.objects[name].data.materials.append(mat)


def build():
    left = [[0, 0, 0], [0, .5, .075], [0, 1, 0]]
    right = [[1, y, z] for _, y, z in left]
    blank = shape.make_mesh("Blank", *shape.patch(
        [left[0], right[0]], [left[-1], right[-1]], left, right, u=48, v=48))
    shape.volume("Lens", [{"center": [.5, .5, -.10], "radius": .208}], voxel=.012)
    opening = shape.aperture("Blank", "Pad", [.5, .5, .064], [.15, 0, 0], [0, .105, 0],
                             steps=14, pinch=.48, crown=.012, support="Lens", gap=.009, minimum=.002)
    remove_template(blank)
    stamp = shape.make_mesh("Stamp", *shape.patch(
        [[.14, .12, .2], [.86, .12, .2]], [[.14, .16, .2], [.86, .16, .2]],
        [[.14, .12, .2], [.14, .16, .2]], [[.86, .12, .2], [.86, .16, .2]], u=64, v=4))
    shape.conform("Pad", "Stamp", "Stripe", direction=[0, 0, -1], offset=.006, minimum=.002)
    remove_template(stamp)

    pad = bpy.data.objects["Pad"]
    band = [v.index for v in pad.data.vertices if .83 < v.co.y < .93 and .12 < v.co.x < .88]
    pad.vertex_groups.new(name="Band").add(band, 1, "REPLACE")
    fibers = shape.strands("Pad", "Brush", 260, .055, .002, group="Band", spacing=.003,
                           direction=[.12, 0, 0], bend=[.4, 0, 0], avoid=["Lens"], seed=17)
    if not fibers["complete"]:
        raise RuntimeError(fibers)
    # Calibrate a top view. The source pixel belongs to the named base, even under the stripe.
    view = {"frame": [[0, 1, 1], [1, 0, 0], [0, -1, 0]], "size": [1000, 1000]}
    rules = [{"pair": ["Pad", "Stripe"], "minimum": .002}, ["Lens", "Pad"]]
    fit = dict(objects=["Pad"], landmarks={"mark": {"object": "Pad", "pixel": [500, 860]}},
               views=[dict(view, pixels={"mark": [510, 865]})], lock_depth=True, radius=.125,
               followers="auto", check_pairs=rules, tolerance_px=.01)
    shape.solve(**fit, preview=True)
    measured = shape.solve(**fit)
    wave = dict(start=[.04, .14, .03], end=[.96, .14, .03], width=.13, wavelength=.31,
                height=.013, across=[0, 1, 0], bow=.014, variation=.52, seed=3)
    edit = dict(name="Pad", waves=[wave], followers="auto", check_pairs=rules)
    shape.folds(**edit, preview=True)
    folded = shape.folds(**edit)
    color("Pad", (.045, .19, .235))
    color("Lens", (.82, .32, .045), .62)
    color("Stripe", (.97, .62, .22), .48)
    color("Brush", (.21, .58, .56))
    audit = shape.command("shape", "audit", {"full": True, "curves": True,
                          "check_pairs": [*rules, {"pair": ["Pad", "Brush"], "mode": "allow"}]})
    if not audit["ok"]:
        raise RuntimeError((audit["issues"], audit["contacts"][:5]))
    return {"opening_vertices": len(opening["rim"]), "fibers": fibers["splines"],
            "fit_error_px": measured["measured_max_error_px"], "edited": folded["objects"],
            "visibility": shape.visibility("Lens", ["Pad"], view=view),
            "audit": audit["coverage"]}


if __name__ == "__main__":
    report = build()
    if len(sys.argv) > 1:
        target = Path(sys.argv[1]).resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(target))
    print(json.dumps(report))
