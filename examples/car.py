# SPDX-License-Identifier: GPL-2.0-or-later
"""An original rear-engined coupe, in metres. Run with 'blender run examples/car.py'."""
import bpy
from math import cos, sin, pi
from mathutils import Matrix, Vector

# The benchmark selects older construction strategies for comparison.
STRATEGY = globals().get("CAR_STRATEGY", "manifold")
USE_OPERATORS = STRATEGY == "baseline"
DIRECT_DATA = STRATEGY in {"data", "manifold"}
scene = bpy.context.scene
scene.name = "Studio"
car = bpy.data.collections.new("Car")
scene.collection.children.link(car)


def material(name, rgb, metallic=0, roughness=.32, glow=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*rgb, 1)
    shader = m.node_tree.nodes.get("Principled BSDF")
    for key, value in (("Base Color", (*rgb, 1)), ("Metallic", metallic), ("Roughness", roughness),
                       ("Emission Color", (*rgb, 1)), ("Emission Strength", glow)):
        shader.inputs[key].default_value = value
    if name == "Vermilion":
        shader.inputs["Coat Weight"].default_value = .6
        shader.inputs["Coat Roughness"].default_value = .16
    return m


paint = material("Vermilion", (.92, .088, .013), .36, .24)
glass = material("Smoked glass", (.013, .036, .057), .58, .125)
trim = material("Graphite", (.014, .018, .024), .32)
rubber = material("Tire", (.013, .014, .016), 0, .58)
silver = material("Machined silver", (.68, .71, .74), .85, .2)
gold = material("Champagne", (.64, .35, .105), .75, .27)
white = material("Ivory", (.92, .84, .61), .16)
headlight = material("Headlight", (1, .91, .64), .24, .2, 2.1)
amber = material("Indicator", (1, .24, .01), .2, .19, .7)
red = material("Brake light", (.63, .012, .009), .26, .2, .4)
floor = material("Backdrop", (.21, .26, .32), 0, .52)


def finish(ob, name, mat, bevel=0):
    ob.name = name
    ob.data.name = ob.name
    if ob.name not in car.objects:
        for coll in tuple(ob.users_collection):
            coll.objects.unlink(ob)
        car.objects.link(ob)
    ob.data.materials.append(mat)
    if bevel:
        mod = ob.modifiers.new("Edge radius", 'BEVEL')
        mod.width = bevel
        mod.segments = 4
        mod.harden_normals = True
        ob.modifiers.new("Face normals", 'WEIGHTED_NORMAL')
    return ob


# Operators update the dependency graph on every invocation. Reuse the
# canonical primitive data and copy it before changing any vertices.
templates = {}


def primitive(operator, loc, **kwargs):
    key = (operator, tuple(kwargs.items()))
    if USE_OPERATORS or key not in templates:
        getattr(bpy.ops.mesh, operator)(location=loc, **kwargs)
        obj = bpy.context.object
        if not USE_OPERATORS:
            templates[key] = obj.data.copy()
    else:
        obj = bpy.data.objects.new("Part", templates[key].copy())
        obj.location = loc
        car.objects.link(obj)
    return obj


def box(name, loc, size, mat, bevel=.008, rot=(0, 0, 0)):
    ob = primitive("primitive_cube_add", loc, size=1)
    ob.data.transform(Matrix.Diagonal((*size, 1)))
    ob.rotation_euler = rot
    return finish(ob, name, mat, bevel)


def disc(name, loc, radius, depth, mat, bevel=.004, front=False):
    rot = (0, pi/2, 0) if front else (pi/2, 0, 0)
    if DIRECT_DATA:
        ob = primitive("primitive_cylinder_add", loc, vertices=64, radius=1, depth=1)
        ob.data.transform(Matrix.Diagonal((radius, radius, depth, 1)))
    else:
        ob = primitive("primitive_cylinder_add", loc, vertices=64, radius=radius, depth=depth)
    ob.rotation_euler = rot
    return finish(ob, name, mat, bevel)


def line(name, coords, mat, width=.008, cyclic=False):
    curve = bpy.data.curves.new(name, 'CURVE')
    curve.dimensions = '3D'
    curve.bevel_depth = width
    curve.bevel_resolution = 3
    spline = curve.splines.new('POLY')
    spline.points.add(len(coords) - 1)
    for point, co in zip(spline.points, coords):
        point.co = (*co, 1)
    spline.use_cyclic_u = cyclic
    ob = bpy.data.objects.new(name, curve)
    car.objects.link(ob)
    return finish(ob, name, mat)


def mesh(name, verts, faces, mat, bevel=0):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    ob = bpy.data.objects.new(name, data)
    car.objects.link(ob)
    return finish(ob, name, mat, bevel)


def loft(name, sections, mat, bevel=0):
    # Sections ordered rear to front, points CCW in the YZ plane.
    n = len(sections[0])
    verts = [v for section in sections for v in section]
    faces = [tuple(reversed(range(n))), tuple(range(len(verts)-n, len(verts)))]
    for i in range(len(sections)-1):
        for j in range(n):
            a, b = n*i+j, n*i+(j+1)%n
            faces.append((a, b, b+n, a+n))
    return mesh(name, verts, faces, mat, bevel)


sections = [(-2.19, .82, .87), (-1.95, .94, .94), (-1.43, .99, .98),
            (-.85, .93, .93), (.76, .91, .88), (1.36, .98, .9),
            (1.8, .95, .83), (2.22, .84, .716)]
def section(x):
    for a, b in zip(sections, sections[1:]):
        if a[0] <= x <= b[0]:
            t = (x-a[0])/(b[0]-a[0])
            return (a[1]*(1-t)+b[1]*t, a[2]*(1-t)+b[2]*t)
    raise ValueError(x)


def side_point(x, z, side, offset=.005):
    w, h = section(x)
    profile = [(.203, w-.11), (.36, w-.018), (h-.13, w), (h-.035,w-.045), (h,w-.19)]
    for (low, a), (high,b) in zip(profile, profile[1:]):
        if low <= z <= high:
            return (x, side*(a+(b-a)*(z-low)/(high-low)+offset), z)
    raise ValueError((x,z))


rings = []
for x, w, h in sections:
    half = [(w-.11, .203), (w-.018, .36), (w, h-.13), (w-.045, h-.035), (w-.19, h)]
    rings.append([(x, y, z) for y, z in half + [(-y, z) for y, z in reversed(half)]])
body = loft("Body", rings, paint)
for x in (-1.39, 1.37):
    cutter = disc("Arch tool", (x, 0, .355), .412, 2.7, trim, 0)
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
    bpy.context.view_layer.objects.active = body
    body.select_set(True)
    boolean = body.modifiers.new("Wheel wells", "BOOLEAN")
    boolean.operation = 'DIFFERENCE'
    # The loft and both cutters are closed solids. Other meshes may need EXACT.
    boolean.solver = 'MANIFOLD' if STRATEGY == "manifold" else 'EXACT'
    boolean.object = cutter
    bpy.ops.object.modifier_apply(modifier=boolean.name)
    bpy.data.objects.remove(cutter, do_unlink=True)
bevel = body.modifiers.new("Rolled sheet", 'BEVEL')
bevel.width, bevel.segments = .023, 4
body.modifiers.new("Face normals", 'WEIGHTED_NORMAL')
box("Chassis", (0, 0, .275), (3.69, 1.31, .22), trim, .04)

# Tapered glasshouse, painted roof and swept pillars.
cabin = [(-1.61, .79, .966), (-.74, .725, 1.352), (-.44, .72, 1.39),
         (.25, .713, 1.375), (.405, .725, 1.338), (1.12, .815, .894)]
loft("Glazing", [[(x, w+.018, .84), (x, w, h-.049), (x, w-.068, h),
                  (x, -w+.068, h), (x, -w, h-.049), (x, -w-.018, .84)]
                 for x, w, h in cabin], glass, .026)
loft("Roof", [[(x, w, h-.03), (x, w-.04, h+.008), (x, 0, h+.031),
               (x, -w+.04, h+.008), (x, -w, h-.03)]
              for x, w, h in cabin[1:5]], paint, .012)
for side in (-1, 1):
    line("Rain rail", [(x, side*w, h-.033) for x, w, h in cabin], paint, .031)
    line("A pillar", [(.394, side*.728, 1.302), (1.12, side*.822, .876)], paint, .028)
    line("Quarter pillar", [(-.59, side*.73, 1.332), (-.69, side*.753, .929)], trim, .036)
    line("Window sill", [(-1.6, side*.82, .953), (-.75, side*.82, .921),
                         (.78, side*.836, .875), (1.1, side*.84, .89)], rubber, .017)
    quarter = [(-1.68, side*.838, .935), (-.748, side*.735, 1.366),
               (-.53, side*.737, 1.36), (-1.12, side*.847, .921)]
    panel = mesh("Sail panel", quarter, [(0, 1, 2, 3)], paint)
    panel.modifiers.new("Skin", "SOLIDIFY").thickness = .025
    box("Sill", (0, side*.899, .229), (2.02, .113, .107), trim, .025)
    for level, width in ((.327,.021),(.384,.006)):
        line("Pinstripe", [side_point(-.966+i*.048, level, side, .008)
                           for i in range(41)], white, width)
    outline = [(-.675,.88), (-.74,.795), (-.78,.61), (-.755,.455), (-.7,.409),
               (.697,.409), (.766,.461), (.802,.612), (.789,.748), (.744,.854)]
    seam = []
    for (xa,za),(xb,zb) in zip(outline,outline[1:]):
        for i in range(16):
            t = i/16
            seam.append(side_point(xa*(1-t)+xb*t,za*(1-t)+zb*t,side,.002))
    line("Door seam",seam,trim,.004)
    box("Door handle", (-.575, side*.935, .762), (.19, .03, .039), trim, .014)
    line("Mirror stalk", [(.697, side*.83, .913), (.677, side*1.004, .987)], trim, .025)
    box("Mirror", (.672, side*1.051, 1.004), (.139, .21, .097), paint, .042)
    box("Mirror glass", (.6, side*1.05, 1.005), (.008, .155, .065), silver, .003)
    for x in (-1.39, 1.37):
        z = .355
        y = lambda depth: side*depth
        tire = disc("Tire", (x, y(.867), z), .355, .253, rubber, .039)
        disc("Rim", (x, y(.981), z), .251, .041, silver, .009)
        disc("Wheel recess", (x, y(1.004), z), .224, .013, trim)
        disc("Hub", (x, y(1.02), z), .081, .048, gold)
        disc("Center cap", (x, y(1.047), z), .041, .012, trim)
        for i in range(10):
            a = i*pi/5
            box("Spoke", (x+.143*cos(a), y(1.017), z+.143*sin(a)),
                (.178, .029, .038), gold, .009, (0, -a, 0))
        for i in range(5):
            a = i*2*pi/5
            disc("Lug", (x+.058*cos(a), y(1.047), z+.058*sin(a)), .009, .011, silver, .002)
        for radius, width, depth, mat in ((.28,.004,.993,rubber),(.229,.009,1.018,silver),(.316,.003,.992,rubber)):
            line("Wheel ring", [(x+radius*cos(i*pi/48),y(depth),z+radius*sin(i*pi/48))
                               for i in range(96)], mat, width, True)
        line("Arch trim", [side_point(x+.413*cos(a),z+.413*sin(a),side)
                          for a in [-.32+i*(pi+.64)/48 for i in range(49)]], trim, .013)

box("Grille", (2.222, 0, .522), (.085, 1.619, .255), trim, .039)
box("Front splitter", (2.141, 0, .207), (.358, 1.831, .075), trim, .027)
box("Intake", (2.226, 0, .309), (.042, 1.073, .106), rubber, .013)
for k in range(4):
    box("Grille slat", (2.272, 0, .437+.053*k), (.024, .648, .011), silver, .004)
for s in (-1, 1):
    for y in (.459, .68):
        disc("Bezel", (2.269, s*y, .528), .105, .038, silver, .005, True)
        disc("Lamp", (2.291, s*y, .528), .085, .017, headlight, .006, True)
    box("Signal", (2.224, s*.687, .322), (.05, .221, .057), amber)
    box("Rear light", (-2.196, s*.518, .655), (.036, .513, .135), red)
    disc("Tailpipe", (-2.184, s*.643, .222), .064, .206, silver, .007, True)
    disc("Exhaust", (-2.29, s*.643, .222), .05, .01, trim, .003, True)
    for i in range(5):
        x = 1.21+.069*i
        height = section(x)[1]
        slope = (section(x-.01)[1]-section(x+.01)[1])/.02
        box("Hood vent", (x, s*.485, height+.003), (.041,.297,.013), trim, .005, (0,slope,0))
    box("Spoiler post", (-1.96, s*.585, 1.004), (.094, .057, .198), trim)
box("Spoiler", (-1.983, 0, 1.103), (.235, 1.915, .06), paint, .026, (0,.108,0))
for i in range(7):
    box("Engine louvre", (-.838-.094*i,0,1.329-.0417*i), (.075,1.351,.027), trim, .009,(0,-.41,0))

for template in templates.values():
    bpy.data.meshes.remove(template)
templates.clear()

# Studio floor, area lights and a long lens.
def studio_object(kind, loc):
    if not DIRECT_DATA:
        if kind == "Ground":
            bpy.ops.mesh.primitive_plane_add(size=200, location=loc)
        elif kind == "Area":
            bpy.ops.object.light_add(type="AREA", location=loc)
        else:
            bpy.ops.object.camera_add(location=loc)
        ob = bpy.context.object
        if kind == "Ground":
            ob.name = kind
        return ob
    if kind == "Ground":
        data = bpy.data.meshes.new(kind)
        data.from_pydata([(-100,-100,0), (100,-100,0), (100,100,0), (-100,100,0)], [], [(0,1,2,3)])
    elif kind == "Area":
        data = bpy.data.lights.new(kind, "AREA")
    else:
        data = bpy.data.cameras.new(kind)
    ob = bpy.data.objects.new(kind, data)
    scene.collection.objects.link(ob)
    ob.location = loc
    return ob


studio_object("Ground", (0,0,-.002)).data.materials.append(floor)
scene.world = bpy.data.worlds.new("Studio sky")
scene.world.color = (.23, .28, .38)


def point_at(ob, point):
    ob.rotation_euler = (Vector(point)-ob.location).to_track_quat('-Z', 'Y').to_euler()


for loc, power, size, color in [((3,-4,6),690,4.2,(1,.91,.8)),
                                 ((-4,2,4),760,3.5,(.78,.88,1)),
                                 ((-2,5,4),470,2.5,(1,.95,.9))]:
    light = studio_object("Area", loc)
    light.data.energy, light.data.shape, light.data.size = power, 'DISK', size
    light.data.color = color
    point_at(light,(0,0,.5))
scene.camera = studio_object("Camera", (6.1,-8.25,3.56))
scene.camera.data.lens = 62
point_at(scene.camera,(.05,0,.62))
scene.render.engine = 'CYCLES'
scene.cycles.samples = 16
scene.cycles.use_denoising = True
scene.render.resolution_x, scene.render.resolution_y = 1200, 750
scene.render.resolution_percentage = 100
scene.view_settings.look = 'AgX - Medium High Contrast'
if DIRECT_DATA:
    bpy.context.view_layer.update()
    for obj in bpy.context.selected_objects:
        obj.select_set(False)
else:
    bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.context.view_layer.update()
