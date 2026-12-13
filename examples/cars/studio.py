# SPDX-License-Identifier: GPL-2.0-or-later
"""Validate one vehicle, save the bare model, then light a disposable preview."""
import argparse
from datetime import datetime, timezone
import json
from math import atan2, cos, pi, sin
from pathlib import Path
import sys
from time import perf_counter

import bpy
from mathutils import Vector
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
JOBS = ("sedan", "coupe", "suv", "roadster", "taxi", "pickup", "cargo_van",
        "compact", "crossover", "midsize", "minivan", "box_truck", "huracan")


def audit(job=None, points=None):
    """Measure evaluated geometry, including linked parts and live modifiers."""
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    totals = dict(objects=0, vertices=0, triangles=0, materials=len(bpy.data.materials))
    mins = []
    maxs = []
    violations = []
    for ob in scene.objects:
        if ob.type == "EMPTY" and ob.instance_type == "NONE":
            continue
        if ob.type not in {"MESH", "CURVE", "SURFACE", "FONT"}:
            violations.append(f"{ob.name}: {ob.type}")
            continue
        ev = ob.evaluated_get(graph)
        mesh = ev.to_mesh()
        try:
            count = len(mesh.vertices)
            if not count:
                continue
            xyz = np.empty(3*count, dtype=np.float32)
            mesh.vertices.foreach_get("co", xyz)
            matrix = np.array(ev.matrix_world)
            world = xyz.reshape((-1,3)) @ matrix[:3,:3].T + matrix[:3,3]
            if not np.isfinite(world).all():
                violations.append(f"{ob.name}: nonfinite vertices")
                continue
            mins.append(world.min(axis=0))
            maxs.append(world.max(axis=0))
            if points is not None:
                points.append(world.astype(np.float32))
            totals["objects"] += 1
            totals["vertices"] += count
            totals["triangles"] += len(mesh.loop_triangles)
        finally:
            ev.to_mesh_clear()
    if violations or not mins:
        raise ValueError(f"Car geometry only. Violations {violations[:10]}, meshes {len(mins)}")
    low = np.min(mins,axis=0)
    high = np.max(maxs,axis=0)
    dims = high-low
    max_l,max_w,max_h = {"box_truck":(9.5,3.45,4.6), "cargo_van":(7.3,3.15,3.45),
                         "pickup":(6.6,3.,2.6)}.get(job,(6.2,2.85,2.6))
    if not (3.3<dims[0]<max_l and 1.55<dims[1]<max_w and 1.05<dims[2]<max_h
            and abs(low[2])<.06 and max(abs((high+low)[:2]))<1.1):
        raise ValueError(f"Expected a single centered car in meters on z=0. Bounds {low}, {high}")
    totals.update(min_m=low.astype(float).round(5).tolist(), max_m=high.astype(float).round(5).tolist(),
                  dimensions_m=dims.astype(float).round(5).tolist())
    return totals


def aim(ob, target):
    ob.rotation_euler = (Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()


def setup(scene, width, samples):
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x = width
    scene.render.resolution_y = round(width*.625)
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGB'
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 8
    scene.cycles.glossy_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.transmission_bounces = 7
    scene.cycles.sample_clamp_indirect = 5
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    scene.view_settings.exposure = -.48
    scene.world = bpy.data.worlds.new('Soft horizon')
    tree = scene.world.node_tree
    bg = tree.nodes.get('Background')
    v = tree.nodes.new("ShaderNodeTexCoord")
    sep = tree.nodes.new("ShaderNodeSeparateXYZ")
    tree.links.new(v.outputs['Generated'],sep.inputs[0])
    remap = tree.nodes.new("ShaderNodeMapRange")
    remap.inputs["From Min"].default_value=-1
    tree.links.new(sep.outputs["Z"],remap.inputs[0])
    ramp=tree.nodes.new("ShaderNodeValToRGB")
    tree.links.new(remap.outputs[0],ramp.inputs[0])
    ra = ramp.color_ramp
    ra.elements.remove(ra.elements[-1])
    for i,(at,rgb) in enumerate([(0,(.07,.08,.105)),(.495,(.205,.26,.34)),
                                   (.51,(.78,.91,1.15)),(.56,(1.35,1.52,1.8)),
                                   (.58,(.045,.054,.064)),(.69,(.098,.099,.105)),
                                   (.715,(.44,.49,.55)),(1,(.12,.13,.15))]):
        e=ra.elements[0] if not i else ra.elements.new(at)
        e.position=at
        e.color=(*rgb,1)
    tree.links.new(ramp.outputs[0],bg.inputs[0])
    bg.inputs[1].default_value=.62

    # This rig is created after saving and is never written into the car file.
    # Bend the back of the floor up behind the vehicle to avoid a horizon seam.
    sweep = [(-40,0)] + [(5+4*sin(a),4-4*cos(a)) for i in range(65)
                         for a in [pi*i/128]] + [(9,40)]
    mesh=bpy.data.meshes.new('Cyclorama')
    mesh.from_pydata([(x,y,z-.002) for y,z in sweep for x in (-50,50)],[],
                     [(i,i+1,i+3,i+2) for i in range(0,len(sweep)*2-2,2)])
    for f in mesh.polygons:
        f.use_smooth=True
    backdrop = bpy.data.objects.new('Cyclorama',mesh)
    scene.collection.objects.link(backdrop)
    backdrop.visible_shadow=False
    backdrop.visible_glossy=False
    backdrop.visible_diffuse=False
    m = bpy.data.materials.new("Graphite studio floor")
    bs = m.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(.22,.235,.26,1)
    bs.inputs["Roughness"].default_value=.43
    mesh.materials.append(m)
    for i,(loc,target,w,h,power,rgb) in enumerate([
            ((0,-2.4,6.4),(0,0,.3),7.6,3.2,975,(1,.955,.9)),
            ((4.3,3.6,4.3),(0,0,.7),5.3,2.4,890,(1,.87,.72)),
            ((-3.2,2.7,4.7),(-.6,0,.7),6.1,1.12,1250,(.72,.85,1)),
            ((-.5,-6,2.4),(0,0,.9),7,.68,355,(.74,.84,1)),
            ((6,-.6,1.7),(1.5,0,.6),2.6,1.5,215,(1,.98,.91)),
            ((-5,-.5,2),(-1.5,0,.6),3.2,2.1,335,(1,.93,.84))]):
        data = bpy.data.lights.new(f"Strip {i}",'AREA')
        data.shape='RECTANGLE'
        data.size,data.size_y = w,h
        data.energy,data.color=power,rgb
        light = bpy.data.objects.new(data.name,data)
        scene.collection.objects.link(light)
        light.location = loc
        aim(light,target)
    cam=bpy.data.objects.new("Proof",bpy.data.cameras.new("Proof"))
    scene.collection.objects.link(cam)
    scene.camera=cam
    return cam,backdrop


def finish(job):
    if job not in JOBS:
        raise ValueError(job)
    p = argparse.ArgumentParser()
    p.add_argument("--final",action="store_true")
    p.add_argument("--views",nargs="*",choices=["front","side","rear","nose","tail","detail","top"],
                   default=["front","side","rear"])
    p.add_argument("--samples",type=int)
    args = p.parse_args()
    parts=[] if args.views else None
    report = audit(job,parts)
    scene=bpy.context.scene
    scene.name=job.title()
    scene.unit_settings.system='METRIC'
    output=ROOT/'out'/'cars'/job
    output.mkdir(parents=True,exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    dest=output/f"{job}.blend"
    # Keep UVs, modifiers, object names and materials editable. No preview objects yet.
    if 'FINISHED' not in bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True):
        raise RuntimeError(f"Unable to save {dest}")
    report["job"]=job
    report["created_utc"]=datetime.now(timezone.utc).isoformat()
    report["blend_bytes"]=dest.stat().st_size
    print(json.dumps(report),flush=True)
    if not args.views:
        (output/"report.json").write_text(json.dumps(report,indent=2),encoding="utf8")
        return
    points=np.concatenate(parts)
    parts.clear()
    length,width,height=report["dimensions_m"]
    scale=length/4.75
    cam,backdrop=setup(scene,1920 if args.final else 960,args.samples or (32 if args.final else 8))
    report["render_seconds"]={}
    report["frame_margin"]={}
    poses={"front":((7.7,-6.05,1.81),61), "side":((0,-11.9,1.31),72),
           "rear":((-6.85,7.05,2.05),59), "nose":((7.6,0,1.24),66),
           "tail":((-7.6,0,1.9),66),"detail":((4.27,-3.25,1.39),62),
           "top":((0,0,11.8),68)}
    for label in args.views:
        start=perf_counter()
        loc,cam.data.lens=poses[label]
        backdrop.rotation_euler.z=atan2(loc[0],-loc[1])
        cam.location=Vector(loc)*scale
        aim(cam,(0,0,height*.49) if label!='detail' else (length*.375,-width*.24,height*.4))
        if label!='detail':
            # Fit actual geometry to the perspective frustum, including mirrors, antennas
            # and tires. The close-up is deliberately cropped.
            rotation=np.array(cam.rotation_euler.to_matrix(),dtype=np.float32)
            xyz=(points-np.array(cam.location,dtype=np.float32)) @ rotation
            if xyz[:,2].max()>=0:
                raise ValueError(f"{label} camera inside vehicle")
            uv=xyz[:,:2]/-xyz[:,2:3]
            fill=max(abs(uv[:,0]).max(),abs(uv[:,1]).max()/.625)/cam.data.sensor_width
            cam.data.lens=min(cam.data.lens,float(.445/fill))
            report["frame_margin"][label]=round(float(.5-fill*cam.data.lens),4)
        scene.render.filepath=str(output/(label+".png"))
        if 'FINISHED' not in bpy.ops.render.render(write_still=True):
            raise RuntimeError(f"Render failed {label}")
        report["render_seconds"][label]=round(perf_counter()-start,3)
    report["width"]=scene.render.resolution_x
    report["samples"]=scene.cycles.samples
    report["device"]=scene.cycles.device
    (output/"report.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    print(json.dumps(report),flush=True)
