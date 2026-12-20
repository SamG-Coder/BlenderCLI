# SPDX-License-Identifier: GPL-2.0-or-later
"""Opaque geometry replacement plus a feathered Cycles privacy blur."""
import math

import bpy


def _node(tree, kind, x, y):
    node = tree.nodes.new(kind)
    node.location = (x, y)
    return node


def _input(node, key, value):
    if isinstance(value, bpy.types.NodeSocket):
        node.id_data.links.new(value, node.inputs[key])
    else:
        node.inputs[key].default_value = value
    return node


def _geometry(attribute, material, padding):
    tree = bpy.data.node_groups.new("Privacy | geometry", "GeometryNodeTree")
    for direction in ("INPUT", "OUTPUT"):
        tree.interface.new_socket(name="Geometry", in_out=direction, socket_type="NodeSocketGeometry")

    def node(kind, x, y):
        return _node(tree, "GeometryNode" + kind, x, y)

    def vector(op, a, b, x, y):
        n = _node(tree, "ShaderNodeVectorMath", x, y)
        n.operation = op
        _input(n, 0, a)
        _input(n, 3 if op == "SCALE" else 1, b)
        return n.outputs[0]

    src = _node(tree, "NodeGroupInput", -1000, 300)
    attr = node("InputNamedAttribute", -1000, 40)
    attr.data_type = "BOOLEAN"
    _input(attr, "Name", attribute)
    sep = node("SeparateGeometry", -740, 300)
    sep.domain = "POINT"
    _input(sep, "Geometry", src.outputs[0])
    _input(sep, "Selection", attr.outputs["Attribute"])
    box = node("BoundBox", -510, 410)
    _input(box, "Geometry", sep.outputs["Selection"])
    high, low = box.outputs["Max"], box.outputs["Min"]
    extent = vector("SUBTRACT", high, low, -300, 510)
    size = vector("ADD", extent, (padding * 2,) * 3, -70, 510)
    center = vector("SCALE", vector("ADD", high, low, -300, 230), 0.5, -70, 230)
    cube = node("MeshCube", 140, 510)
    _input(cube, "Size", size)
    move = node("Transform", 350, 470)
    _input(move, "Geometry", cube.outputs["Mesh"])
    _input(move, "Translation", center)
    paint = node("SetMaterial", 560, 420)
    _input(paint, "Geometry", move.outputs[0])
    _input(paint, "Material", material)
    join = node("JoinGeometry", 790, 240)
    _input(join, "Geometry", sep.outputs["Inverted"])
    _input(join, "Geometry", paint.outputs[0])
    _input(_node(tree, "NodeGroupOutput", 990, 240), 0, join.outputs[0])
    return tree


def _compositor(scene, layer, index, radius):
    tree = bpy.data.node_groups.new("Privacy | neutral blur", "CompositorNodeTree")
    tree.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    scene.compositing_node_group = tree
    scene.render.use_compositing = True
    layer.use_pass_material_index = True
    layers = _node(tree, "CompositorNodeRLayers", -820, 100)
    layers.layer = layer.name
    image = layers.outputs["Image"]
    mask = _node(tree, "CompositorNodeIDMask", -540, -110)
    _input(mask, 0, layers.outputs["Material Index"])
    _input(mask, 1, index)
    expand = _node(tree, "CompositorNodeDilateErode", -330, -110)
    _input(expand, 0, mask.outputs[0])
    _input(expand, "Size", radius)

    def blur(source, amount, x, y):
        n = _node(tree, "CompositorNodeBlur", x, y)
        _input(n, "Image", source)
        _input(n, "Size", (amount, amount))
        return n.outputs[0]

    mix = _node(tree, "ShaderNodeMix", 160, 180)
    mix.data_type = "RGBA"
    _input(mix, 0, blur(expand.outputs[0], radius * 0.65, -70, -160))
    _input(mix, 6, image)
    _input(mix, 7, blur(image, radius, -270, 240))
    _input(_node(tree, "NodeGroupOutput", 420, 180), 0, mix.outputs[2])
    return tree


def apply(name, *, attribute=None, bounds=None, radius=48, padding=0.0):
    """Use a Boolean point attribute or local rest box [xmin,ymin,zmin,xmax,ymax,zmax]."""
    scene = bpy.context.scene
    obj = scene.objects.get(name)
    if not obj or obj.type != "MESH" or obj.mode != "OBJECT":
        raise ValueError("Choose a mesh in Object mode")
    if scene.render.engine != "CYCLES" or len(scene.view_layers) != 1:
        raise ValueError("Privacy blur requires a single Cycles view layer")
    if scene.compositing_node_group is not None:
        raise ValueError("Preserve the existing compositor. Use a clean preview copy")
    if type(radius) is not int or not 1 <= radius <= 256:
        raise ValueError("Radius must be 1 to 256 pixels")
    if not math.isfinite(padding) or padding < 0:
        raise ValueError("Use nonnegative finite padding")
    if (attribute is None) == (bounds is None):
        raise ValueError("Supply either attribute or bounds")
    mesh = obj.data
    if bounds is not None:
        if len(bounds) != 6 or not all(math.isfinite(v) for v in bounds):
            raise ValueError("Expected six finite bounds")
        if mesh.users != 1:
            raise ValueError("Make the mesh single-user before creating a region")
        selected = [all(bounds[i] <= v.co[i] <= bounds[i+3] for i in range(3))
                    for v in mesh.vertices]
    else:
        attr = mesh.attributes.get(attribute)
        if not attr or attr.domain != "POINT" or attr.data_type != "BOOLEAN":
            raise ValueError("Expected a Boolean point attribute")
        selected = [v.value for v in attr.data]
    if not any(selected):
        raise ValueError("Empty privacy region")
    if any(m.name == "Privacy blur" for m in obj.modifiers):
        raise ValueError("A privacy modifier is already present")
    taken = {mat.pass_index for mat in bpy.data.materials}
    index = next(i for i in range(32767, 0, -1) if i not in taken)
    layer = scene.view_layers[0]
    previous = (layer.use_pass_material_index, scene.render.use_compositing)
    created = mod = geometry = material = None
    try:
        if bounds is not None:
            created = mesh.attributes.new("Privacy region", "BOOLEAN", "POINT")
            created.data.foreach_set("value", selected)
            attribute = created.name
        material = bpy.data.materials.new("Privacy | opaque")
        material.pass_index = index
        material.diffuse_color = (0.10, 0.10, 0.10, 1.0)
        material.use_nodes = True
        shader = material.node_tree.nodes.get("Principled BSDF")
        shader.inputs["Base Color"].default_value = material.diffuse_color
        shader.inputs["Roughness"].default_value = 1.0
        # Upstream modifiers must carry the mask to the current frame.
        obj.update_tag()
        evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
        source = evaluated.attributes.get(attribute)
        if (not source or source.domain != "POINT" or source.data_type != "BOOLEAN"
                or not any(v.value for v in source.data)):
            raise ValueError("The evaluated mesh has no marked vertices")
        geometry = _geometry(attribute, material, padding)
        mod = obj.modifiers.new("Privacy blur", "NODES")
        mod.node_group = geometry
        _compositor(scene, layer, index, radius)
        obj.update_tag()
        graph = bpy.context.evaluated_depsgraph_get()
        result = obj.evaluated_get(graph).data
        region = result.attributes.get(attribute)
        slots = {i for i, mat in enumerate(result.materials) if mat and mat.original == material}
        if (not slots or sum(poly.material_index in slots for poly in result.polygons) != 6
                or (region and any(v.value for v in region.data))):
            raise RuntimeError("Could not verify the privacy cover on the evaluated mesh")
    except Exception:
        if mod:
            obj.modifiers.remove(mod)
        if geometry:
            bpy.data.node_groups.remove(geometry)
        if material:
            bpy.data.materials.remove(material)
        if created:
            mesh.attributes.remove(created)
        tree = scene.compositing_node_group
        if tree:
            scene.compositing_node_group = None
            bpy.data.node_groups.remove(tree)
        layer.use_pass_material_index, scene.render.use_compositing = previous
        raise
    return dict(object=name, attribute=attribute, selected=sum(selected), radius=radius,
                padding=padding, editable_source=True)
