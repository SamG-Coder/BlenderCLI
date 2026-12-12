# Blender CLI

This fork starts Blender in background mode. On Windows use PowerShell 7 from the checkout.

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
* `exec` and `eval` share variables within the same process. Both have bpy available. Use eval for a JSON value. Native and regular Python logs go to stderr. Import modules like bmesh and mathutils normally.
* `run` executes a Python file as __main__. The legacy flags including `-b`, `-P`, `--python-expr` and animation rendering are also available as separate invocations.
* Each verb invocation starts in an empty factory scene. Chain multiple verbs to work on one scene. For an agent, keep a single `--stream` process open. Write one UTF-8 JSON object per line, flush and read one reply per line. Drain stderr concurrently or redirect it to a file. Close stdin to exit.
* Use `new` to reset the scene. Both `new` and `open` reset the exec/eval namespace. Never retain Python references to deleted data. Use separate processes for independent jobs.
* The process has the same file and code execution permissions as its caller. Use trusted input only. Saving and exporting can overwrite files. Neither the CLI nor the optional test bridge is a sandbox.

```jsonl
{"id":1,"cmd":"script","args":["import bpy; bpy.ops.mesh.primitive_cube_add(size=2); print(bpy.context.object.name)"]}
{"id":2,"cmd":"exec","args":["obj = bpy.context.object; obj.location.x = 5"]}
{"id":3,"cmd":"eval","args":["list(obj.location)"]}
{"id":4,"cmd":"save","args":["out/block.blend"]}
```

Commands report `ok`, plus `result` or `error`. Chains stop on error. Syntax errors exit 2 and execution errors exit 1. A stream continues after ordinary errors and exits 1 if any request failed. Changes before errors may persist.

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

Open a Cycles scene and run `render` directly. Setup is automatic for verbs and streams including Python calling `bpy.ops.render.render()`. The first Cycles render checks device and driver compatibility. BlenderCLR tries OptiX, Metal, CUDA, HIP and oneAPI in order when compiled in, then CPU. It enables GPU OpenImageDenoise on supported selected devices and persistent render data. Samples, image size, denoiser algorithm and bounce settings stay as authored. Other engines keep their own settings.

The selected device metadata is cached once per worker process. A fresh process checks again. Keeping a `--stream` worker alive also retains GPU resources when Cycles can reuse them. Device names and the selected backend appear in the JSON render reply. GPU discovery is lazy so non-rendering jobs avoid that cost. GPU selection is based on reported compatibility. Out-of-memory errors and driver failures during rendering still need handling by the caller.

```powershell
& $b open out/coupe.blend render out/frame.png
& $b open out/coupe.blend cycles auto
& $b open out/coupe.blend cycles cpu render out/cpu.png
& $b open out/coupe.blend cycles scene render out/authored.png
```

`cycles auto` forces immediate detection and selects Cycles. A named backend such as `cycles optix` requires a compatible device. `cycles cpu` pins CPU rendering. These choices apply until changed or the process exits. `cycles scene` disables automatic changes from then on. Use it before the first render for manual settings or strict scene reproduction. It does not undo previous changes. Hardware setup updates the in-memory scene, so a subsequent save can store those scene settings. User preferences are not written to disk. Persistent data can increase retained memory. Legacy flags such as `-b` and `-P` preserve upstream device selection.

See [Cycles timings and car comparison](CYCLES.md).

## Scope

The C++ entry point owns dispatch and the standalone `probe` file index. Other verbs use Blender's embedded Python. Use `help` for signatures and shape parameters. `add`, `copies`, `edit`, `modifier`, `material`, `aim` and `key` use named data directly. Copies share the source's data. `get` and `set` use RNA paths starting with scene, context or data. `validate` checks temporary evaluated meshes for empty geometry and invalid data. It does not establish watertightness or artistic quality. GLB export applies modifiers. Use `op` for custom export settings.

Operator discovery includes context-dependent tools. `op` calls EXEC_DEFAULT. A stream request may specify an existing editor type in its optional `area` field. Background mode cannot supply interactive windows, pointer gestures or modal workflows. Mixed editor code, screen data and some menu hooks remain for operator, file and add-on compatibility. The desktop loop, platform window backends, shell integrations, player and splash assets were stripped. Windows uses Vulkan for offscreen graphics. Third-party add-ons expecting desktop UI may fail. Full Blender parity has not been established.

The benchmark-only MCP adapter exposes execute_blender_code. Scene inspection and camera rendering are available through CLI verbs. The CLI does not implement Blender MCP's live viewport app, remote generation, asset search services or telemetry.

## Build

This checkout already has dependencies and an installed executable. Run `cli\build.cmd` in a Windows x64 checkout with Visual Studio C++ tools, Ninja, CMake, Git LFS, CUDA and the OptiX headers. The supplied build targets sm_120 on an RTX 5080. Change the CUDA architecture in the build script for other GPUs. From a fresh checkout, fetch the required assets and release libraries first.

```powershell
git lfs pull --include="assets/**,release/datafiles/**,release/windows/**,scripts/startup/**"
$env:GIT_LFS_SKIP_SMUDGE = '1'
git submodule update --init --depth 1 lib/windows_x64
Remove-Item Env:GIT_LFS_SKIP_SMUDGE
git -C lib/windows_x64 lfs pull --exclude="**/*.pdb,**/*_d.lib,**/*_d.dll,**/*_debug.lib,**/*_debug.dll,llvm/**/Debug/**"
git clone --depth 1 --branch v9.1.0 https://github.com/NVIDIA/optix-dev.git out/optix
.\cli\build.cmd
py -3.12 checks/test_cli.py
```

The build uses unity compilation, precompiled headers and 12 parallel jobs. When only the embedded command module changes, copy scripts/modules/_bl_cli.py to install/5.4/scripts/modules/ and restart the worker. See [measurements](BENCHMARK.md) for the timing breakdown.
