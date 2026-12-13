# SPDX-License-Identifier: GPL-2.0-or-later
"""Mesh, curve, material and collection helpers. Coordinates are in millimetres."""

import random
from math import pi

import bpy
import numpy as np
from bl_shape.geometry import profile, quads
from mathutils import Matrix, Vector

rng = np.random.default_rng(79)
arr = np.asarray
lin = np.linspace
sn, cs = np.sin, np.cos
u = random.Random(791).uniform
V = Vector


def col(n, ang=0):
    global folder, rot
    folder = bpy.data.collections.new(n)
    bpy.context.scene.collection.children.link(folder)
    rot = ang


def link(n, d, center=(0, 0, 0)):
    ob = bpy.data.objects.new(n, d)
    folder.objects.link(ob)
    ob.location = Matrix.Rotation(rot, 3, "Z") @ V(center) * 0.001
    ob.rotation_euler[2] = rot
    return ob


def rgba(c):
    if isinstance(c, str):
        c = [int(c[i : i + 2], 16) / 255 for i in range(0, 6, 2)]
        c = [((q + 0.055) / 1.055) ** 2.4 if q > 0.04045 else q / 12.92 for q in c]
    return tuple(c[:3]) + (1.0,)


def mat(name, c, rough=0.48, metal=0, *, grain=0, scale=950, tint=0, sheen=0, attr=False, sss=0, coat=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = rgba(c)
    ns = m.node_tree.nodes
    wire = m.node_tree.links.new

    def node(code, x, y):
        v = ns.new("ShaderNode" + code)
        v.location = (x, y)
        return v

    p = ns.get("Principled BSDF")
    p.location = (360, 0)
    ns.get("Material Output").location = (710, 0)

    def setp(k, v):
        p.inputs[k].default_value = v

    setp("Base Color", rgba(c))
    setp("Roughness", rough)
    setp("Metallic", metal)
    setp("Sheen Weight", sheen)
    if sss:
        setp("Subsurface Weight", sss)
        setp("Subsurface Radius", (1, 0.46, 0.23))
        setp("Subsurface Scale", 0.0028)
    if coat:
        setp("Coat Weight", coat)
        setp("Coat Roughness", 0.12)
    v = None
    if attr:
        vc = node("VertexColor", -610, 350)
        vc.layer_name = "Albedo"
        v = vc.outputs[0]
    if grain or tint:
        coord = node("TexCoord", -1060, 0)

        def noise(sc, y, detail):
            a = node("TexNoise", -810, y)
            a.inputs["Scale"].default_value = sc
            a.inputs["Detail"].default_value = detail
            a.inputs["Roughness"].default_value = 0.68
            wire(coord.outputs["Object"], a.inputs[0])
            return a.outputs[0]

        if tint:
            cv = node("ValToRGB", -540, 50)
            for i, coef in enumerate([1 - tint, 1 + 1.45 * tint]):
                el = cv.color_ramp.elements[i]
                el.position = 0.29 + 0.42 * i
                el.color = (coef, coef, coef, 1)
            wire(noise(59, 50, 5), cv.inputs[0])
            mix = node("MixRGB", -140, 130)
            mix.blend_type = "MULTIPLY"
            mix.inputs[0].default_value = 1.0
            mix.inputs[1].default_value = rgba(c)
            if v:
                wire(v, mix.inputs[1])
            wire(cv.outputs[0], mix.inputs[2])
            v = mix.outputs[0]
        if grain:
            b = node("Bump", 65, -350)
            b.inputs["Distance"].default_value = grain * 0.001
            b.inputs["Strength"].default_value = 0.46
            fine = noise(scale, -360, 2)
            if name.startswith(("Canvas", "Cotton", "Utility twill", "Twill")):
                # The weft and diagonal ribs are separate from the wear pattern.
                # Use object space so the fabric coordinates follow rigid edits.
                weave = node("TexWave", -731, -651)
                weave.wave_type = "BANDS"
                weave.bands_direction = "X" if name.startswith("Cotton") else "DIAGONAL"
                weave.inputs["Scale"].default_value = 179 if name.startswith("Cotton") else 232
                weave.inputs["Distortion"].default_value = 3.2
                weave.inputs["Detail Scale"].default_value = 0.023
                wire(coord.outputs["Object"], weave.inputs["Vector"])
                fibre = node("MixRGB", -370, -461)
                fibre.inputs[0].default_value = 0.36
                wire(fine, fibre.inputs[1])
                wire(weave.outputs[0], fibre.inputs[2])
                fine = fibre.outputs[0]
                tintmix = node("MixRGB", 36, 97)
                tintmix.blend_type = "MULTIPLY"
                tintmix.inputs[0].default_value = 0.36
                wire(v, tintmix.inputs[1])
                wire(fine, tintmix.inputs[2])
                v = tintmix.outputs[0]
                b.inputs["Strength"].default_value = 0.54
            if attr and sss:
                # Microrelief combines narrow follicle recesses with broader skin ridges.
                cells = node("TexVoronoi", -813, -664)
                cells.inputs["Scale"].default_value = 1210
                wire(coord.outputs["Object"], cells.inputs["Vector"])
                pore = node("ValToRGB", -528, -651)
                pore.color_ramp.elements[0].position = 0.034
                pore.color_ramp.elements[1].position = 0.289
                pore.color_ramp.interpolation = "EASE"
                wire(cells.outputs["Distance"], pore.inputs[0])
                grainmix = node("MixRGB", -201, -391)
                wire(fine, grainmix.inputs[1])
                wire(pore.outputs[0], grainmix.inputs[2])
                grainmix.inputs[0].default_value = 0.26
                fine = grainmix.outputs[0]
                b.inputs["Strength"].default_value = 0.64
            wire(fine, b.inputs["Height"])
            wire(b.outputs[0], p.inputs["Normal"])
    if v:
        wire(v, p.inputs["Base Color"])
    return m


def paint(o, c):
    c = arr(c).reshape(-1, 3)
    a = o.data.color_attributes.new(name="Albedo", type="FLOAT_COLOR", domain="POINT")
    a.data.foreach_set("color", np.column_stack((c, np.ones(len(c)))).astype("f").ravel())


def mesh(n, p, f, m, sub=0, flip=False, center=None, solid=0, smooth=True):
    p = arr(p).reshape(-1, 3)
    if center is None:
        center = np.mean(p, axis=0)
    d = bpy.data.meshes.new(n)
    if isinstance(f, np.ndarray):
        f = f.tolist()
    if flip:
        f = [face[::-1] for face in f]
    d.from_pydata(((p - center) * 0.001).tolist(), [], f)
    d.update()
    if smooth:
        d.polygons.foreach_set("use_smooth", np.ones(len(d.polygons), dtype=bool))
    o = link(n, d, center)
    d.materials.append(m)
    if sub:
        md = o.modifiers.new("Limit surface", "SUBSURF")
        md.levels = sub
        md.render_levels = sub
    if solid:
        md = o.modifiers.new("Fabric thickness", "SOLIDIFY")
        md.thickness = solid * 0.001
        md.offset = 0
        md.use_even_offset = False
    return o


def grid(n, p, m, wrap=True, cap=True, **kw):
    p = arr(p)
    ids = np.arange(p.size // 3).reshape(p.shape[:2])
    f = quads(ids, wrap).tolist()
    if cap:
        f.extend((ids[0, ::-1].tolist(), ids[-1].tolist()))
    return mesh(n, p, f, m, **kw)


def xyz(x, y, z):
    return np.stack(np.broadcast_arrays(x, y, z), -1)


def unit(x):
    return x / np.maximum(1.0e-10, np.linalg.norm(x, axis=-1, keepdims=True))


def ell(n, c, r, m, N=32, Q=18, M=None, **kw):
    a = lin(-pi, pi, N, endpoint=False)[None, :]
    b = lin(-1.557, 1.557, Q)[:, None]
    p = xyz(sn(a) * cs(b), -cs(a) * cs(b), sn(b)) * r
    if M is not None:
        p = p @ arr(M).T
    return grid(n, p + c, m, center=c, **kw)


def edge(n, path, m, r=0.5, loop=False, smooth=0):
    d = bpy.data.curves.new(n, "CURVE")
    d.dimensions = "3D"
    d.bevel_depth = r * 0.001
    d.bevel_resolution = 2
    d.resolution_u = 4
    d.use_fill_caps = True
    multi = isinstance(path, list) and np.ndim(path[0]) == 2
    if not multi:
        path = [path]
    center = np.mean(arr(path[0]), axis=0)
    for points in path:
        pts = arr(points)
        s = d.splines.new("NURBS" if smooth else "POLY")
        s.points.add(len(pts) - 1)
        s.points.foreach_set(
            "co", np.column_stack(((pts - center) * 0.001, np.ones(len(pts)))).astype("f").ravel()
        )
        s.use_cyclic_u = loop
        if smooth:
            s.order_u = min(len(pts), 4)
            s.use_endpoint_u = not loop
    d.materials.append(m)
    return link(n, d, center)


def fiber(n, p, r, m):
    p = arr(p)
    r = np.broadcast_to(arr(r), p.shape[:-1])
    d = bpy.data.hair_curves.new(n)
    d.add_curves([p.shape[1]] * len(p))
    center = p.mean((0, 1))
    d.attributes["position"].data.foreach_set("vector", ((p - center) * 0.001).astype("f").ravel())
    a = d.attributes.new("radius", "FLOAT", "POINT")
    a.data.foreach_set("value", (r * 0.001).astype("f").ravel())
    d.materials.append(m)
    return link(n, d, center)


def bez(p, t):
    a, b, c, d = np.moveaxis(arr(p), -2, 0)
    v = 1 - t
    return v**3 * a + 3 * t * v * v * b + 3 * t * t * v * c + t**3 * d


def lathe(n, path, m, N=32, count=24, guide=(1, 0, 0), **kw):
    # Sweep elliptical sections along a curved centreline.
    p = profile([[i, *row] for i, row in enumerate(path)], lin(0, len(path) - 1, count))
    d = unit(np.gradient(p[:, :3], axis=0))
    b = unit(np.cross(d, guide))
    a = unit(np.cross(b, d))
    phi = lin(0, 2 * pi, N, endpoint=False)[None, :, None]
    return grid(
        n,
        p[:, None, :3]
        + a[:, None] * p[:, None, 3:4] * np.cos(phi)
        + b[:, None] * p[:, None, -1:] * np.sin(phi),
        m,
        **kw,
    )


EYE = 1684
HC = arr((4, -24, EYE))
TURN = 0.148
