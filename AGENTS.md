# BlenderCLI agent guide

BlenderCLI runs Blender headlessly. Use the local executable directly. It has Blender's Python API, modelling tools and renderer in one process.

## Before starting

1. Identify the deliverable. For a **3D model**, build editable geometry and save a `.blend` with its source script. A render shows the result. If the user only wants an image, deliver the image.
2. Inspect the supplied files and references. Identify the subject, scale, orientation, moving parts and features to preserve. Keep the user's names. Work on a copy of existing scenes and put new output under `out/<job>/` unless directed otherwise.
3. Check the installed build before choosing commands. On Linux or Apple Silicon run `./blender help` and `./blender shape help` in the extracted directory. See [native setup](cli/PLATFORMS.md). On Windows run this in PowerShell 7 from the checkout or extracted package.

~~~powershell
$b = if ($env:BLENDERCLI_EXE) { $env:BLENDERCLI_EXE }
     elseif (Test-Path .\install\blender.exe) { '.\install\blender.exe' }
     else { '.\blender.exe' }
& $b help
& $b shape guide '{}'
& $b shape help
~~~

If the executable is missing, see [setup and builds](README.md). Run only trusted scripts. For an existing scene, read `open` and its optional `subdivision_warnings` before requesting evaluated geometry. Use `inspect` for bounds and the scene inventory.

## Requested privacy blur

For a requested tracking blur, use [privacy-blur](cli/README.md#privacy-blur) on a separate preview scene. Check the marked mesh and coverage across poses and cameras, then inspect the rendered output. Editable files retain the underlying mesh.

## Default animation workflow

Use the installed BlenderCLI build and keep the entire sequence in one process. Use persistent Cycles data and OptiX where available. Leave BLENDERCLI_ANIMATION unset for the native refit default. Use 0 only for diagnostics or an explicit compatibility run. Preserve authored image quality.

For animation scripts, wrap the frame loop once in `with bl_animation.render_batches() as plan:` for compatible skinned parts. Keep the original blend intact and never save inside that context. Use explicit safe members if the scene has object-dependent shading or passes. Avoid joining objects that must keep separate identities. Run `bl_animation.subdivision_budget()` before evaluating a dense scene and inspect limit-surface costs. Never silently reduce the authored subdivision levels.

Compare warm identical poses with the same denoiser when testing performance. Check first, mid-stride and last frames for artifacts and decode the final video. See [animation rendering](cli/ANIMATION.md) for fallback cases, memory estimates and timing traces.

## Use the engine before writing geometry helpers

For modelling jobs, start with `shape guide '{}'` on every platform. Choose the relevant rows below. Run the matching recipe once in a **separate empty process** or inspect its steps if you already tested this installation. Then use the relevant operations on the actual asset. A demo run alone does not check the asset.

| When you need | Guide topic | Use on the model | Check before continuing |
| --- | --- | --- | --- |
| Joined organic volumes, fingers, pipes, rounded cuts | `organic` | `volume` for blended masses, `loft` for sections, `blend` for matching rails | Count components and open edges. Inspect a cross-section |
| Sockets, eyelids, nostrils, vents or fitted inserts | `opening` | `aperture` on an existing mesh with optional backing, `trim` for a parameterized patch | Measure `gap` and `visibility` from two angles |
| Freckles, nails, stitching, badges or trim | `detail` | `paint` for pigment, `trace` for lines, `conform` for raised geometry | Test a driver edit with `followers="auto"` and clearance rules |
| Local drape and compression | `fabric` | `folds` with `waves`, `guides` or measured `strain` | Check resolution, slope, garment clearance and fold direction |
| Hair, fur, grass, fibers or bristles | `strands` | `strands` with a seed, density group and named obstacles | Read `complete` and rejection counts. Audit tessellated curves |
| Camera pose and lens | `calibration` | `calibrate` from named world points and corresponding pixels in each view | Reserve independent `check_pixels`. Inspect the largest errors and inferred depths before editing |
| Proportions and a photo match | `landmarks` | `solve` for dimensions or `match` for outlines and named mesh points together | Inspect each view and `measured_max_error_px` on the staged geometry |
| Shaped panels and angular openings | `panels` | `network` for intersecting curves, `aperture(outline=...)` for a cut on a mesh, `optimize` and `align` for reflections | Check the guide crossings, rim and reflected angles at the seams |
| Moving parts and clearances | `motion` | `sweep` a rotating assembly or slider, then `audit` with `group_by` | Include intermediate positions, report sampling and review each failed interface |
| Quality and cost | `checks` | `preflight`, `bounds`, `silhouette`, `audit` | Reopen the saved file and check coverage |

~~~powershell
& $b shape guide '{"topic":"opening"}'
~~~

The result contains runnable stream requests. In a disposable BlenderCLI Python file you can execute the same recipe directly.

~~~python
import bl_shape as shape

for request in shape.guide("opening")["commands"]:
    result = shape.command(request["cmd"], *request["args"])
    print(result)
~~~

Read [the operation guide](cli/MODELLING.md) for inputs, coordinate systems and limits. [The complete example](examples/surface_tools.py) combines these operations, measures the result and saves a reusable scene. Check `shape help` for the installed actions on older builds.

Use the public operation before implementing equivalent geometry or a solver in the job script. When an operation cannot express the design, keep the custom code local and record the missing capability or the failed input. Keep a short log in the job folder with the operations used, measured values before and after edits, and any unresolved failures. Include that evidence in the handoff.

## Choose how to work

| Task | Approach |
| --- | --- |
| Build a model | Pass the Python file first. Use `bpy`, `bmesh`, `mathutils` and `bl_shape`. All arguments after the filename go to the script. |
| Combine commands | `run`, `exec` and `eval` share one namespace. Define functions once in a file, then call them directly. `script` is isolated. `new`, `open`, `undo` and `redo` clear names. |
| Iterate on one scene | Keep a [`--stream` worker](cli/README.md#command-chains-and-streams) open. Match each JSON reply by `id`, check `ok` and drain stderr. A failed request can leave partial changes. |

Try the [panel example](examples/panel.py) to verify a new installation. Use a fresh output path.

~~~powershell
& $b examples/panel.py out/agent-check/panel.blend
& $b open out/agent-check/panel.blend validate shape audit '{"name":"Panel","intersections":true}'
~~~

## Build and review

- Keep each asset job focused on one design. When delegating vehicle work, give each agent one vehicle, one reference and its own output folder. If the user asks for multiple views, keep them together with the same agent and vehicle. Keep unrelated scenery out of the asset.
- Establish proportions and silhouettes before adding detail. Build the forms in 3D. Never paste a reference image over the mesh to simulate geometry. Name parts and place pivots so doors, wheels and other moving pieces can be edited independently.
- Use [shape tools](cli/SHAPES.md) for construction, [constraints](cli/CONSTRAINTS.md) for fitting and thickness, and [surface tools](cli/SURFACES.md) for curvature, reflections and seams. Protect intentional creases and openings.
- Before subdividing dense rings, prefer `loft(cap="auto")` or `bl_shape.quad_caps`. Run `shape preflight '{}'` before the first graph update or render. Inspect flagged faces. Test [cap repair](cli/SHAPES.md#before-subdivision) on a copy before adding bindings, keys or detail.
- With one calibrated reference and reliable starting depth, use [depth-locked landmarks](cli/CONSTRAINTS.md#fit-one-view-at-known-depth). Compare `shape silhouette` from matching views, check which objects define each edge and use `shape visibility` for openings. Identify inferred dimensions.
- For [several views](cli/CONSTRAINTS.md#calibrate-perspective-views), spread known points across the subject and in depth. Use the same world frame. Inspect held-out errors separately from fit errors. Revisit uncertain correspondences before deforming the model. A low residual on one part says little about the rest.
- Call `bl_shape.audit`, `bl_shape.gap` and `bl_shape.section` directly from modelling scripts. Grouping a contact never authorizes it. Check intermediate poses with [sweep](cli/ASSEMBLIES.md#check-moving-parts) even when both end poses pass.
- For [assemblies](cli/ASSEMBLIES.md), finish topology changes before binding details. Preview edits with explicit clearance rules. Pass `followers="auto"` to propagate live bindings. Check the actual saved pose from more than one viewpoint.
- Save the clean asset before adding temporary lights, cameras or backdrops. Reopen it and run `validate` and [a scene audit](cli/ASSEMBLIES.md#surface-checks) with `shape audit '{"full":true}'`. Read `result.ok`, coverage, defects and contact locations. Declare intentional joins, include tessellated curves when relevant, and recheck after changing pose. Report the scope of partial checks.
- Render a `preview` from the reference angle and another revealing angle. Inspect the images, fix visible problems and repeat. Use `render` for final output. [Cycles selects hardware automatically](cli/CYCLES.md).
- Return paths to the deliverables, the checks performed and any remaining issues. Distinguish measured results from visual judgement.

## When changing BlenderCLI itself

- Check `git status` and preserve unrelated work. Trace command handling in `scripts/modules/_bl_cli.py`, geometry in `scripts/modules/bl_shape/` and native startup in `source/creator/`.
- Reproduce a failure on a small scene. Keep general algorithms independent of asset names and dimensions. Put model-specific choices in examples. Add a regression test and update the relevant command guide.
- Follow the [fast edit loop](cli/README.md#fast-edit-loop) for Python changes. Restart the worker and test the installed modules. From the source checkout, run `python -m unittest discover -s checks -p "test_*.py"`.
