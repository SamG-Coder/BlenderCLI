# SPDX-License-Identifier: GPL-2.0-or-later
"""Run inside BlenderCLI via test_triangle_audit.py."""
import random

import bpy
from mathutils.bvhtree import BVHTree


def check(tree, faces):
    expected = sorted((i, j) for i, j in tree.overlap(tree)
                      if i < j and set(faces[i]).isdisjoint(faces[j]))
    actual = sorted(tree.overlap_nonadjacent())
    if expected != actual:
        raise AssertionError((expected[:10], actual[:10]))
    return actual


vertices = [(-1, -1, 0), (1, -1, 0), (0, 1, 0),
            (0, 0, -1), (0, 0, 1), (0.8, 0.3, 0)]
crossing = [(0, 1, 2), (3, 4, 5)]
for faces in [[], crossing[:1], crossing, [(0, 1, 2), (0, 3, 4)]]:
    hits = check(BVHTree.FromPolygons(vertices, faces, all_triangles=True), faces)
    if hits != ([(0, 1)] if faces == crossing else []):
        raise AssertionError(hits)

mesh = bpy.data.meshes.new("Crossing triangles")
mesh.from_pydata(vertices, [], crossing)
obj = bpy.data.objects.new("Test mesh", mesh)
bpy.context.scene.collection.objects.link(obj)
tree = BVHTree.FromObject(obj, bpy.context.evaluated_depsgraph_get())
if check(tree, crossing) != [(0, 1)]:
    raise AssertionError("Failed to detect crossing in evaluated mesh")

quad = BVHTree.FromPolygons(vertices, [(0, 1, 2, 3)])
try:
    quad.overlap_nonadjacent()
except ValueError:
    pass
else:
    raise AssertionError("Expected non-identity triangle mapping to be rejected")

rng = random.Random(511)
for _ in range(100):
    points = [tuple(rng.uniform(-1, 1) for _ in range(3)) for i in range(160)]
    faces = [rng.sample(range(len(points)), 3) for i in range(100)]
    check(BVHTree.FromPolygons(points, faces, all_triangles=True), faces)
