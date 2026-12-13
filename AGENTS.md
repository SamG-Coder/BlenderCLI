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

If the executable is missing, see [setup and builds](README.md). For an existing scene, start with `& $b open path/to/input.blend inspect`. Run only trusted scripts.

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
- For [assemblies](cli/ASSEMBLIES.md), identify the driving meshes, keys, armatures and followers. Preview the edit with explicit contact pairs. Check measurements and seams again on the saved result.
- Save the clean asset before adding temporary studio lights, cameras or backdrops. Reopen the saved file, run `validate` and inspect relevant meshes with `shape audit`. Check dimensions, intersections, intended openings and moving-part clearance.
- Render a `preview` from the reference angle and another revealing angle. Inspect the images, fix visible problems and repeat. Use `render` for final output. [Cycles selects hardware automatically](cli/CYCLES.md).
- Return paths to the deliverables, the checks performed and any remaining issues. Distinguish measured results from visual judgement.

## When changing BlenderCLI itself

- Check `git status` and preserve unrelated work. Trace command handling in `scripts/modules/_bl_cli.py`, geometry in `scripts/modules/bl_shape/` and native startup in `source/creator/`.
- Reproduce a failure on a small scene. Keep general algorithms independent of asset names and dimensions. Put model-specific choices in examples. Add a regression test and update the relevant command guide.
- Follow the [fast edit loop](cli/README.md#fast-edit-loop) for Python changes. Restart the worker and test the installed modules. From the source checkout, run `python -m unittest discover -s checks -p "test_*.py"`.
