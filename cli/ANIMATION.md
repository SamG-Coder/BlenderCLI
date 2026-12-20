# Persistent animation rendering

These options target sequences rendered in one Blender process. Native refitting defaults to on for eligible renders. Diagnostics and memory rejection default to off. The ordinary command-line renderer, stream and Python scripts share the Cycles changes. Rebuild and install the executable and scripts together. A fresh process is required for native updates.

## Quick start

In PowerShell, with a compatible OptiX installation and an existing animated scene, run the following in a dedicated shell.

```powershell
$env:BLENDERCLI_RENDER_TRACE = '1'
& ./install/blender.exe open scene.blend cycles OPTIX frame 1 render first.png frame 2 render second.png
```

Persistent background Cycles renders with a single OptiX device use updateable acceleration structures by default. Mixed devices, previews, motion blur and nonpersistent renders use the normal policy. The dynamic path applies even to the first eligible render. Building for updates may cost more memory and change traversal speed. Set BLENDERCLI_ANIMATION to 0 before starting the process to force the static background policy and disable automatic batch selection.

Cycles still processes the evaluated mesh. The sync step compares the triangle index arrays exactly before clearing socket flags. On qualifying ordinary triangle meshes the existing indices are retained, and the geometry manager can refit the per-mesh acceleration structure. Connectivity changes, vertex-count changes, primitive offset changes and pre-existing rebuild requests can force a fresh build. True displacement, Cycles subdivision and motion geometry do not use this triangle shortcut. A Blender subdivision modifier that outputs an ordinary evaluated triangle surface can qualify.

## Measuring a run

* Set BLENDERCLI_RENDER_TRACE to emit CLI_CYCLES and CLI_BVH records to stderr. Records include frame, selected device, dynamic mode, sync time, session time, BVH task count, candidate refits and BVH pool time. Pool time is included in the session. The candidate count is measured before device work. Use the Cycles debug log and count OptiX BLAS refit lines for dispatched updates.
* Set BLENDERCLI_SUBDIV_TRACE for verbose CLI_SUBDIV records showing whether the evaluator already existed, the refinement mode, level and coarse face count. OpenSubdiv already validates settings and connectivity before reuse. This trace can be very large.
* Remove the trace variables to disable logging. Compare identical poses, samples, denoisers, resolution and devices. Time first-frame preparation separately. Validate pixels as well as timing.

## Limit subdivision pressure

Set BLENDERCLI_SUBDIV_MIB to a positive whole number to reject an estimated excess before the CLI render verb or the batching helper. Zero disables rejection. In a direct Python script, call bl_animation.subdivision_budget() before requesting evaluated geometry. It returns the number of modifiers, an aggregate estimate and the largest contributors. It raises MemoryError when the requested budget is exceeded. It never silently changes the authored levels.

This is a screening estimate for subdivision alone. It assumes 512 bytes per output quad plus an adaptive allowance of 6144 bytes per input corner per quality level, calibrated on dense triangulated character assets. Valence, modifier inputs, visibility overrides, UV layers, other scene allocations and driver allocations can change actual usage substantially. It does not reserve memory, enforce a process limit or protect a graph evaluated before the check. It counts non-render-hidden mesh objects conservatively even inside hidden collections. Reducing limit surface quality or switching to ordinary subdivision can change shape. Inspect the result.

## Temporary render batches

Wrap the sequence once to batch compatible skinned meshes. Pass an explicit list of names to restrict it to known independent parts. The Python helper calls Blender's native mesh join and removes the temporary objects on exit. The original geometry and rig remain editable. Run in Object mode.

```python
import bpy
import bl_animation

scene = bpy.context.scene
scene.render.use_persistent_data = True
with bl_animation.render_batches() as plan:
    print(plan)
    for frame in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(frame)
        scene.render.filepath = f"//walk/{frame:04d}.png"
        bpy.ops.render.render(write_still=True)
```

Batching runs inside this context only. Automatic selection skips object index and object cryptomatte passes and screens for common object-dependent shader inputs. An explicit list overrides these automatic exclusions. The helper skips unsupported stacks and checks collection, transform, rig, modifier settings and attribute signatures. Use explicit objects whose shading and behaviour are independent of object identity. Generated coordinates, object info, random values, object masks, light linking, per-object passes, custom drivers and external references may change under joining. Avoid these objects. Do not edit, save, undo, swap scenes or reload files inside the context. Temporary copies cost memory and preparation time. Use the native refit switch alone if these tradeoffs are unacceptable.

Run the unittest discovery command in AGENTS.md against the installed binary with BLENDERCLI_EXE set to its absolute path. Set BLENDERCLI_TEST_OPTIX=1 on supported hardware for the deformation, connectivity and motion-blur regression test.

## Check an evaluated triangle mesh

BlenderCLI v0.5.0 adds an optional self-intersection query. Build the tree after setting the frame so the query includes evaluated modifiers. Use an all-triangle mesh with one triangle per face in face order.

```python
import bpy
from mathutils.bvhtree import BVHTree

obj = bpy.context.active_object
graph = bpy.context.evaluated_depsgraph_get()
tree = BVHTree.FromObject(obj, graph)
pairs = sorted(tree.overlap_nonadjacent())
```

Each intersecting pair appears once with the lower index first. Triangles sharing even one vertex are excluded. Nonidentity triangle-to-face mappings raise ValueError. This query checks a snapshot and can miss contact between frames. Keep using `overlap(other_tree)` for different objects or when shared-vertex contact matters.

For repeated checks, `FromObject` avoids converting all vertices and faces to Python lists. A separate playback file can also save memory when large hidden meshes have no dependencies on the visible result. Preserve the complete source, check drivers and modifiers, and compare the evaluated geometry before using a reduced file. BlenderCLI does not remove hidden meshes automatically.
