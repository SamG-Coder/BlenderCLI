# SPDX-License-Identifier: GPL-2.0-or-later
"""Explicit render staging for compatible armature meshes. Never save inside the context."""
from collections import defaultdict
from contextlib import contextmanager
import os

import bpy


def subdivision_budget(scene=None, budget_mib=None):
    """Estimate subdivision pressure on base geometry without touching the evaluated graph."""
    scene = scene or bpy.context.scene
    if budget_mib is None:
        budget_mib = int(os.getenv("BLENDERCLI_SUBDIV_MIB", "0"))
    if not isinstance(budget_mib, int) or budget_mib < 0:
        raise ValueError("Expected a non-negative subdivision budget in MiB")
    total = 0
    rows = []
    for obj in scene.objects:
        if obj.type != 'MESH' or obj.hide_render:
            continue
        corners = len(obj.data.loops)
        for mod in obj.modifiers:
            if mod.type != 'SUBSURF' or not mod.show_render or not mod.render_levels:
                continue
            faces = corners * 4 ** (mod.render_levels - 1)
            # Screening model calibrated on triangulated character meshes. Uniform
            # evaluation was ~500 B per output quad. Adaptive costs vary with valence.
            adaptive = mod.use_limit_surface and mod.subdivision_type == 'CATMULL_CLARK'
            estimate = 512 * faces
            if adaptive:
                estimate += 6144 * mod.quality * corners
            total += estimate
            rows.append((estimate, obj.name, mod.name))
            corners = faces * 4
    if budget_mib and total > budget_mib * 2**20:
        raise MemoryError(f"Subdivision estimate {total / 2**20:.1f} MiB exceeds {budget_mib} MiB. "
                          f"Largest contributor {max(rows)[1]}. Check levels and limit surface.")
    return dict(modifiers=len(rows), estimate_mib=round(total / 2**20, 2),
                largest=[name for _, name, _ in sorted(rows, reverse=True)[:8]])


def _signature(obj):
    if (obj.type != 'MESH' or obj.hide_render or obj.hide_viewport or obj.library or
            obj.data.shape_keys or obj.animation_data or obj.data.animation_data or
            obj.parent or obj.constraints or obj.children or obj.instance_type != 'NONE' or
            len(obj.users_collection) != 1 or obj.pass_index or obj.particle_systems or
            any(slot.link != 'DATA' for slot in obj.material_slots)):
        return None
    if tuple(m.type for m in obj.modifiers) not in (('ARMATURE',), ('ARMATURE', 'SUBSURF')):
        return None
    arm = obj.modifiers[0]
    if not arm.object or arm.vertex_group or arm.use_bone_envelopes or not arm.use_vertex_groups:
        return None
    # Compare settings including masks, boundary rules, levels and armature target.
    mods = tuple(tuple((p.identifier, str(getattr(m, p.identifier))) for p in m.bl_rna.properties
                       if not p.is_readonly and p.type in {'BOOLEAN', 'INT', 'FLOAT', 'ENUM', 'STRING'}
                       and not getattr(p, "is_array", False) and p.identifier != 'name') for m in obj.modifiers)
    rays = tuple(getattr(obj, "visible_" + key) for key in
                 ("camera", "diffuse", "glossy", "transmission", "volume_scatter", "shadow"))
    attrs = tuple(sorted((a.name, a.domain, a.data_type) for a in obj.data.attributes if not a.is_internal))
    return (obj.users_collection[0], arm.object, mods, obj.matrix_world.copy().freeze(), rays,
            obj.is_holdout, obj.is_shadow_catcher, attrs)


@contextmanager
def render_batches(names=None, *, vertex_limit=40_000, budget_mib=None):
    """Join temporary copies with Blender's native mesh join. Original meshes stay independent."""
    if bpy.context.mode != 'OBJECT' or not isinstance(vertex_limit, int) or vertex_limit < 1:
        raise ValueError("Use Object mode and a positive vertex limit")
    scene = bpy.context.scene
    report = subdivision_budget(scene, budget_mib)
    if names is None:
        names = []
        identity_pass = any(layer.use_pass_object_index or layer.use_pass_cryptomatte_object
                            for layer in scene.view_layers if layer.use)
        if not identity_pass and os.getenv("BLENDERCLI_ANIMATION", "1") == "1":
            for obj in scene.objects:
                if obj.type != 'MESH' or not obj.modifiers or obj.modifiers[0].type != 'ARMATURE':
                    continue
                # Generated space and object-specific inputs can change when joining.
                if any(mat and mat.node_tree and any(
                        node.type in {'GROUP', 'OBJECT_INFO', 'TEX_COORD', 'SCRIPT'} or
                        (node.type == 'ATTRIBUTE' and node.attribute_type != 'GEOMETRY') or
                        (node.type.startswith('TEX_') and 'Vector' in node.inputs
                         and not node.inputs['Vector'].is_linked)
                        for node in mat.node_tree.nodes) for mat in obj.data.materials):
                    continue
                names.append(obj.name)
    names = list(names)
    if len(set(names)) != len(names):
        raise ValueError("Duplicate batch member")
    bpy.context.view_layer.update()
    groups = defaultdict(list)
    for name in names:
        obj = scene.objects[name]
        if obj.visible_get() and (key := _signature(obj)) is not None:
            groups[key].append(obj)
    batches = []
    for objects in groups.values():
        part, size = [], 0
        for obj in objects:
            if size + len(obj.data.vertices) > vertex_limit:
                if len(part) > 1:
                    batches.append(part)
                part, size = [], 0
            part.append(obj)
            size += len(obj.data.vertices)
        if len(part) > 1:
            batches.append(part)
    hidden, copies, meshes = [], [], []
    try:
        for part in batches:
            tmp = []
            for source in part:
                dup = source.copy()
                copies.append(dup)
                if not tmp:
                    dup.data = source.data.copy()
                    meshes.append(dup.data)
                source.users_collection[0].objects.link(dup)
                tmp.append(dup)
            with bpy.context.temp_override(active_object=tmp[0], object=tmp[0],
                                           selected_objects=tmp, selected_editable_objects=tmp):
                if 'FINISHED' not in bpy.ops.object.join():
                    raise RuntimeError("Render mesh join failed")
            for source in part:
                hidden.append(source)
                source.hide_render = True
        yield dict(report, batches=len(batches), sources=len(hidden))
    finally:
        for source in hidden:
            source.hide_render = False
        for dup in copies:
            try:
                bpy.data.objects.remove(dup, do_unlink=True)
            except ReferenceError:
                pass  # Consumed by native join.
        for mesh in meshes:
            if not mesh.users:
                bpy.data.meshes.remove(mesh)
