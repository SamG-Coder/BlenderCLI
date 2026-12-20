# Blender CLI

This fork starts Blender in background mode. On Windows use PowerShell 7 from the checkout. On [Linux or Apple Silicon](PLATFORMS.md), use `./blender` in the extracted package, forward slashes in paths and shell redirection such as `./blender --stream < examples/scene.jsonl`.

```powershell
.\install\blender.exe .\examples\panel.py
.\install\blender.exe .\examples\panel.py "out\custom panel.blend"
```

Pass a trusted Python file as the first argument. [panel.py](../examples/panel.py) builds a rounded panel and saves it to `out/panel.blend` by default. Your script controls saving, exporting and rendering.

The script runs as `__main__` in an empty scene with Blender's embedded Python. Import `bpy`, `bmesh`, `mathutils` and modules next to your script normally. The filename is `sys.argv[0]`. Every following argument belongs to the script, including flags and words like `save`. Calling `bpy.ops.render.render()` with Cycles triggers automatic device selection.

Python `print()` writes directly to stdout. Blender logs and tracebacks go to stderr. A missing file exits with code 2, an uncaught exception exits with code 1 and `sys.exit(n)` returns the requested integer status.

## Privacy blur

Use a copy of a single-view-layer Cycles scene without an existing compositor. Mark a region with a Boolean point attribute or supply a box in the mesh's undeformed local coordinates. BlenderCLI removes the marked points from the evaluated mesh, adds an opaque replacement box that follows their deformed bounds, and feathers the area with a Gaussian compositor blur. The viewport shows the replacement. Render the scene to see the blur.

```powershell
& $b open input.blend cycles cpu privacy-blur Body '{"attribute":"Private","radius":48,"padding":0.02}' save preview.blend render preview.png
& $b open input.blend cycles cpu privacy-blur Body '{"bounds":[-1,-1,0,1,1,1]}' render preview.png
```

Set $b to the BlenderCLI executable. The bounds order is minimum X, Y, Z followed by maximum X, Y, Z. Padding expands each side in local units. Radius defaults to 48 pixels and accepts integers from 1 to 256. From a script, call `bl_privacy.apply("Body", attribute="Private", radius=48, padding=0.02)`. For a command stream, use `{"cmd":"privacy-blur","args":["Body",{"attribute":"Private"}]}`.

The command checks the current frame. Use stable topology with the region preserved through every upstream modifier. There is no automatic detection of sensitive content. Other objects, copies, reflections, other scenes, or an animated change to the modifier stack may reveal unprotected areas. Inspect the rendered sequence. The editable file retains its original data. Share only verified flattened renders.

## Command chains and streams

```powershell
$b = '.\install\blender.exe'
& $b help
& $b script 'import bpy; print(bpy.app.version_string)'
& $b exec 'x = 6' eval 'x * 7'
& $b run examples/car.py validate save out/coupe.blend export out/coupe.glb render out/coupe.png
& $b probe out/coupe.blend
& $b open out/coupe.blend eval '[o.name for o in bpy.context.scene.objects if o.type == "LIGHT"]'
& $b ops primitive_cube
& $b describe mesh.primitive_cube_add
& $b op mesh.primitive_cube_add '{"size":3}' inspect
& $b add cube Body '{}' copies Body '[{"name":"Door","location":[2,0,0]}]' validate
Get-Content examples/scene.jsonl | & $b --stream
```

## Python and automation

* `script` executes trusted Python with bpy available and returns printed text in the JSON result. This is the closest match to execute_blender_code. Its Python namespace lasts one call.
* `run`, `exec` and `eval` share one live Python namespace with `bpy` available. A function defined by a file can use variables set by later commands. For example, `run examples/surface_tools.py eval "report['fibers']"` returns the generated strand count. Use `eval` for a JSON value. Native and regular Python logs go to stderr.
* During `run` the script directory is on the import path and `sys.argv` contains the script name. Afterward `__file__` points to the last successful script. Save a module's own path at definition time if callbacks need it after another file runs. On failure, previous name bindings are restored. Changes to mutable objects, imported modules, Blender data and files can survive. A nonzero `SystemExit` reports a failed request. Use the direct file form for a separate process with script arguments. The legacy flags including `-b`, `-P`, `--python-expr` and animation rendering are also available as separate invocations.
* Each verb invocation starts in an empty factory scene. Chain multiple verbs to work on one scene. For an agent, keep a single `--stream` process open. Write one UTF-8 JSON object per line, flush and read one reply per line. Drain stderr concurrently or redirect it to a file. Close stdin to exit.
* Use `new` to reset the scene. Successful `new`, `open`, `undo` and `redo` reset the shared namespace. Never retain Python references to deleted data. Use separate processes for independent jobs.
* The process has the same file and code execution permissions as its caller. Use trusted input only. Saving and exporting can overwrite files. Neither the CLI nor the optional test bridge is a sandbox.

```jsonl
{"id":1,"cmd":"script","args":["import bpy; bpy.ops.mesh.primitive_cube_add(size=2); print(bpy.context.object.name)"]}
{"id":2,"cmd":"exec","args":["obj = bpy.context.object; obj.location.x = 5"]}
{"id":3,"cmd":"eval","args":["list(obj.location)"]}
{"id":4,"cmd":"save","args":["out/block.blend"]}
```

Commands report `ok`, plus `result` or `error`. Chains stop on error. Syntax errors exit 2 and execution errors exit 1. A stream continues after ordinary errors and exits 1 if any request failed. Changes before errors may persist.

## Procedural modelling

Start with [task recipes](MODELLING.md) for blended volumes, openings, projected details, directional folds, surface strands and measured landmarks. The installed `shape guide` returns runnable stream requests for each topic.

Use [the shape command guide](SHAPES.md) for lofts, patches, tangent guides, landmark fitting, section measurements, topology checks and independent head generation. The [assembly guide](ASSEMBLIES.md) covers shape keys, rig adjustments, measured lengths, regional models and lower-detail meshes. The [surface editing guide](SURFACES.md) covers reflection and curvature optimisation, matching seams, trimming and calibrated normals. The [constraint guide](CONSTRAINTS.md) covers multi-view fitting, curvature, welding, thickness, proportions and topology. See [the modelling review](MODELLING_REVIEW.md) for what the checks can detect.

```powershell
& $b shape guide '{}'
& $b shape guide '{"topic":"fabric"}'
& $b shape help
& $b human help
& $b human head '{"seed":4}' shape audit '{"name":"Head","intersections":true}' save out/head.blend
```

### Applying a single Boolean

When the active mesh has one visible Boolean modifier, BlenderCLI can reuse
the result already computed by the dependency graph. To opt in from Python,
pass the modifier name on the active object.

```python
bpy.ops.object.modifier_apply(modifier="Hole", reuse_evaluated_boolean=True)
```

The option defaults to false and leaves the selected Boolean solver unchanged.
It requires a native build with this operator option. Modifier stacks, parented
objects, hidden modifiers and multi-object applications use the regular path.
The operator copies the evaluated result before changing the original mesh.

## Curves, surfaces and fillets

`help` lists direct shape defaults under `shapes` and maps additional names to registered Blender operators under `operator_shapes`. For operator shapes, use `describe` to find options and pass them inside `shape`. Use Object Mode for named creation. The CLI restores the previous active object and selection. For intentional changes to an edit mesh, use `op`.

```powershell
& $b describe mesh.primitive_torus_add
& $b add torus Rim '{"shape":{"major_radius":1,"minor_radius":0.15}}' validate
& $b add bezier_curve Trim '{}' set 'data.objects["Trim"].data.bevel_depth' 0.02 inspect
& $b add nurbs_surface Panel '{}' inspect
& $b add rounded_box Panel '{"shape":{"size":[3,2,1],"radius":0.15,"segments":8}}' add cylinder Cut '{"shape":{"radius1":0.4,"radius2":0.4,"depth":2}}' modifier Panel BOOLEAN '{"operation":"DIFFERENCE","object":"Cut"}' validate
```

The rounded box bakes all three dimensions before beveling so the edge radius stays circular. For a custom curved panel, a continuous grid of vertices and faces can be supplied to `add mesh` or built with Python. Object pointer properties accept object names. Pointer properties can also refer to RNA paths using `{"$ref":"data.objects[\"Cut\"]"}`. Blender checks the target type. Mesh validation accepts wire circles and vertex-only meshes. It does not verify curve or surface shapes.

## Review and revise a scene

For iterative work use one `--stream` process. Each successful request reports elapsed milliseconds in `ms`, excluding response serialization and process startup. Check the reply's `ok` and `id` before reading an image. The following requests assume the example car has been saved.

```jsonl
{"id":1,"cmd":"open","args":["out/coupe.blend"]}
{"id":2,"cmd":"checkpoint","args":["Original"]}
{"id":3,"cmd":"set","args":["scene.camera.data.lens",55]}
{"id":4,"cmd":"checkpoint","args":["Wider"]}
{"id":5,"cmd":"preview","args":["out/wider.png"]}
{"id":6,"cmd":"undo"}
{"id":7,"cmd":"preview","args":["out/original.png"]}
{"id":8,"cmd":"redo"}
{"id":9,"cmd":"render","args":["out/final.png"]}
```

* `preview` targets a long edge of at most 960 pixels within Blender's percentage limits. It limits Cycles and EEVEE to at most four samples. A temporary file replaces the target only after rendering succeeds. Output path, percentage and sample count are restored, including on failure. The normal Cycles hardware policy still applies.
* `checkpoint` saves the current state in Blender's in-memory undo history. Push one before and another after each revision you might revisit. Blender limits the number and size of history entries. Checkpoint labels are descriptions, not lookup keys.
* `undo` and `redo` move between recorded steps. They clear the Python namespace because Blender may discard referenced data. They do not roll back file writes. Use `save` for a durable copy, especially before leaving the worker or opening a different file.

## Automatic Cycles hardware setup

Open a Cycles scene and run `render` directly. Setup is automatic for verbs and streams including Python calling `bpy.ops.render.render()`. The first Cycles render checks device and driver compatibility. BlenderCLI tries OptiX, Metal, CUDA, HIP and oneAPI in order when compiled in, then CPU. It enables GPU OpenImageDenoise on supported selected devices and persistent render data. Samples, image size, denoiser algorithm and bounce settings stay as authored. Other engines keep their own settings.

The selected device metadata is cached once per worker process. A fresh process checks again. Keeping a `--stream` worker alive also retains GPU resources when Cycles can reuse them. Device names and the selected backend appear in the JSON render reply. GPU discovery is lazy so non-rendering jobs avoid that cost. GPU selection is based on reported compatibility. Out-of-memory errors and driver failures during rendering still need handling by the caller.

```powershell
& $b open out/coupe.blend render out/frame.png
& $b open out/coupe.blend cycles auto
& $b open out/coupe.blend cycles cpu render out/cpu.png
& $b open out/coupe.blend cycles scene render out/authored.png
```

`cycles auto` forces immediate detection and selects Cycles. A named backend such as `cycles optix` requires a compatible device. `cycles cpu` pins CPU rendering. These choices apply until changed or the process exits. `cycles scene` disables automatic changes from then on. Use it before the first render for manual settings or strict scene reproduction. It does not undo previous changes. Hardware setup updates the in-memory scene, so a subsequent save can store those scene settings. User preferences are not written to disk. Persistent data can increase retained memory. Legacy flags such as `-b` and `-P` preserve upstream device selection.

See [Cycles timings and car comparison](CYCLES.md).

## Animation rendering

See [persistent animation rendering](ANIMATION.md) for default OptiX refits, render-only mesh batches, subdivision budgeting and native timing traces.

## Scope

The C++ entry point owns dispatch and the standalone `probe` file index. Other verbs use Blender's embedded Python. Use `help` for signatures and shape parameters. `add`, `copies`, `edit`, `modifier`, `material`, `aim` and `key` use named data directly. Copies share the source's data. `get` and `set` use RNA paths starting with scene, context or data. `validate` checks temporary evaluated meshes for empty geometry and invalid data. It does not establish watertightness or artistic quality. GLB export applies modifiers. Use `op` for custom export settings.

Operator discovery includes context-dependent tools. `op` calls EXEC_DEFAULT. A stream request may specify an existing editor type in its optional `area` field. Background mode cannot supply interactive windows, pointer gestures or modal workflows. Mixed editor code, screen data and some menu hooks remain for operator, file and add-on compatibility. The desktop loop, platform window backends, shell integrations, player and splash assets were stripped. Windows uses Vulkan for offscreen graphics. Third-party add-ons expecting desktop UI may fail. Full Blender parity has not been established.

The benchmark-only MCP adapter exposes execute_blender_code. Scene inspection and camera rendering are available through CLI verbs. The CLI does not implement Blender MCP's live viewport app, remote generation, asset search services or telemetry.

## Build

See the [native build guide](PLATFORMS.md) for Linux x64 and Apple Silicon. In a Mac virtual machine, automatic Cycles selection skips paravirtual Metal devices that can stall during rendering. Physical Apple GPUs remain eligible. Offscreen Metal drawing for EEVEE and Workbench is independent of the Cycles policy.

See the [Windows library review](LIBRARIES.md) and [per-library inventory](LIBRARY_INVENTORY.md) for the default SDK selection, optional runtimes and dependency checks.

Use 64-bit Windows, Visual Studio with Desktop development with C++, Windows SDK and Ninja, CMake, Git LFS and PowerShell 7. A system Python 3.11+ runs packaging and black-box tests. The release configuration was tested with Visual Studio 2026. The default build retains the modeling tools and CPU Cycles, skipping NVIDIA kernel compilation and SDK setup. It does not need a separate installed Blender.

```powershell
# From the checkout or extracted BlenderCLI source ZIP
.\cli\prepare.ps1
$env:BLENDERCLI_JOBS = '8'
.\cli\build.cmd
python -m unittest discover -s checks -p "test*.py"
```

The builder uses Ninja, unity compilation and precompiled headers. It defaults to 12 jobs. Reduce the count on machines with limited memory. Keep the build directory between edits. Changing profiles reconfigures it. The Windows libraries are substantial even after excluding debug binaries. The ordinary checkout excludes large upstream test fixtures and comparison scenes through `.lfsconfig`. Fetch them explicitly with `git lfs pull --include="tests/**,examples/comparisons/**" --exclude=""` when needed.

For the NVIDIA preview build, install a compatible CUDA toolkit (tested with 13.3). Preparation also downloads the tagged OptiX headers. Check NVIDIA's licensing terms for your environment. Set the target to match your CUDA architecture.

```powershell
.\cli\prepare.ps1 -Nvidia
$env:BLENDERCLI_ARCH = 'sm_120'
.\cli\build.cmd nvidia
python -m unittest discover -s checks -p "test*.py"
```

### Fast edit loop

If only the embedded Python commands have changed, reuse an extracted build of the same revision. No C++ build or library checkout is needed. Close any worker you intend to update first. Set the destination below to your extracted build.

```powershell
$runtime = Resolve-Path .\install
Copy-Item scripts/modules/_bl_cli.py "$runtime/5.4/scripts/modules/_bl_cli.py"
Copy-Item -Recurse -Force scripts/modules/bl_shape "$runtime/5.4/scripts/modules/"
$env:BLENDERCLI_EXE = "$runtime/blender.exe"
python -m unittest discover -s checks -p "test*.py"
```

### Release checks

For a new Windows native build, run the tests and then `python cli/package.py v0.4.0` with the intended release tag. This packages the CMake install manifest and the corresponding tracked source. The source ZIP requires all build assets to be materialized.

For a command-only release, use `python cli/package.py v0.4.0 --source-only` to produce the source ZIP. Run the following on each target host with Python 3.11 or later in a checkout containing commit `99dbfe65`. The example uses the original [Linux x64 archive](https://github.com/SamG-Coder/BlenderCLI/releases/tag/v0.3.0). Supply the corresponding Windows ZIP or Apple Silicon tarball on those hosts.

```sh
python3 cli/refresh_runtime.py v0.4.0 BlenderCLI-v0.3.0-linux-x64.tar.xz out/BlenderCLI-v0.4.0
```

The packager checks the base archive against a pinned SHA-256 and refuses changes outside the supported files. The comparison commit includes the Metal changes already present in the v0.3.0 Mac executable. On macOS the packager updates the bundle version and applies an ad hoc signature. Use a fresh native build for changes to compiled code. The [Mac workflow](https://github.com/SamG-Coder/BlenderCLI/blob/main/.github/workflows/macos-refresh.yml) can run this step on an Apple Silicon host.

Extract each runtime in a new directory. Check its revision, repeat the [native tests](PLATFORMS.md) with `BLENDERCLI_EXE` set to the extracted executable, and run the surface example, GLB export and a render. Publish the verified runtimes, corresponding source ZIP and a combined `SHA256SUMS.txt` together. See [distribution notes](../DISTRIBUTION.md) and [measurements](BENCHMARK.md).
