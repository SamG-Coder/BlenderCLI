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
& $b shape help
~~~

If the executable is missing, see [setup and builds](README.md). Run only trusted scripts. For an existing scene, read `open` and its optional `subdivision_warnings` before requesting evaluated geometry. Use `inspect` for bounds and the scene inventory.

## Choose how to work

| Task | Approach |
| --- | --- |
| Build a model | Pass the Python file first. Use `bpy`, `bmesh`, `mathutils` and `bl_shape`. All arguments after the filename go to the script. |
| Combine commands | Use `run` inside a chain, or `open` a saved file. Each new process starts with an empty scene. |
| Iterate on one scene | Keep a [`--stream` worker](cli/README.md#command-chains-and-streams) open. Match each JSON reply by `id`, check `ok` and drain stderr. A failed request can leave partial changes. |

Try the [panel example](examples/panel.py) to verify a new installation. Use a fresh output path.

~~~powershell
& $b examples/panel.py out/agent-check/panel.blend
& $b open out/agent-check/panel.blend validate shape audit '{"name":"Panel","intersections":true}'
~~~

## Build and review

- Keep each asset job focused on one design. When delegating vehicle work, give each agent one vehicle, one reference and its own output folder. Keep unrelated scenery out of the asset.
- Establish proportions and silhouettes before adding detail. Build the forms in 3D. Never paste a reference image over the mesh to simulate geometry. Name parts and place pivots so doors, wheels and other moving pieces can be edited independently.
- Choose [shape tools](cli/SHAPES.md) for construction, [constraints](cli/CONSTRAINTS.md) for dimensions, fitting and thickness, and [surface tools](cli/SURFACES.md) for curvature, reflections, seams and trimming. Measure before and after an edit. Protect intentional creases and openings.
- Before subdividing dense rings, prefer `loft(cap="auto")` or `bl_shape.quad_caps`. Run `shape preflight '{}'` before the first graph update or render. Inspect flagged faces. Test [cap repair](cli/SHAPES.md#before-subdivision) on a copy before adding bindings, keys or detail.
- With one calibrated reference and reliable starting depth, use [depth-locked landmarks](cli/CONSTRAINTS.md#fit-one-view-at-known-depth). Compare `shape silhouette` from matching views, check which objects define each edge and use `shape visibility` for openings. Identify inferred dimensions.
- For [assemblies](cli/ASSEMBLIES.md), use `paint` for colour marks, `trace` for bound trim, `folds` for fabric and `relax` for local smoothing. Preview edits with explicit clearance rules. Pass `followers="auto"` to propagate live bindings.
- Save the clean asset before adding temporary lights, cameras or backdrops. Reopen it and run `validate` and [a scene audit](cli/ASSEMBLIES.md#surface-checks) with `shape audit '{"full":true}'`. Read `result.ok`, coverage, defects and contact locations. Declare intentional joins, include tessellated curves when relevant, and recheck after changing pose. Report the scope of partial checks.
- Render a `preview` from the reference angle and another revealing angle. Inspect the images, fix visible problems and repeat. Use `render` for final output. [Cycles selects hardware automatically](cli/CYCLES.md).
- Return paths to the deliverables, the checks performed and any remaining issues. Distinguish measured results from visual judgement.

## When changing BlenderCLI itself

- Check `git status` and preserve unrelated work. Trace command handling in `scripts/modules/_bl_cli.py`, geometry in `scripts/modules/bl_shape/` and native startup in `source/creator/`.
- Reproduce a failure on a small scene. Keep general algorithms independent of asset names and dimensions. Put model-specific choices in examples. Add a regression test and update the relevant command guide.
- Follow the [fast edit loop](cli/README.md#fast-edit-loop) for Python changes. Restart the worker and test the installed modules. From the source checkout, run `python -m unittest discover -s checks -p "test_*.py"`.
