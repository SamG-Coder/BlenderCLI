<img src="cli/BlenderCLI.png" width="88" alt="BlenderCLI terminal cube">

# BlenderCLI

Run Blender Python from a terminal, build scenes in a command chain, or keep one process alive for an agent. BlenderCLI is an independent fork of [Blender 5.4 Alpha](https://projects.blender.org/blender/blender/commit/233c5ae4e04cfa9c524bfba48445c7da0dc79cd1) for Windows x64, Linux x64 and macOS on Apple Silicon. It starts headless and uses Blender's own data, modifiers, exporters and Cycles renderer.

**[Download BlenderCLI and source](https://github.com/SamG-Coder/BlenderCLI/releases/latest)** · [Agent quick start](AGENTS.md) · [Command guide](cli/README.md) · [Licenses and source](DISTRIBUTION.md)

[Explore the Fastback GT in 3D](https://samg-coder.github.io/Fastback-GT/) to see an example of camera fitting, curved panels and door clearance checks. The [viewer and model](https://github.com/SamG-Coder/Fastback-GT) are hosted separately. The CLI downloads include a smaller [surface tools example](examples/surface_tools.py) you can run locally.

## Run in a minute

Check your download against `SHA256SUMS.txt`. Extract the full package and keep its files together.

### Linux x64 and Apple Silicon

Open a terminal in the extracted directory. The Mac launcher needs the adjacent `BlenderCLI.app`. The app is ad hoc signed and has no Apple notarization. See [platform requirements and native builds](cli/PLATFORMS.md) for Linux libraries and macOS details.

```sh
./blender help
./blender examples/panel.py "out/my panel.blend"
./blender probe "out/my panel.blend"
./blender open "out/my panel.blend" validate export out/panel.glb
```

### Windows x64

Extract the entire Windows ZIP into a writable folder. Open PowerShell 7 there. No clone, standalone Python, CUDA toolkit or MCP server is required. Use a current Vulkan-capable graphics driver for GPU features. This is an unsigned preview build.

```powershell
.\blender.exe help
.\blender.exe examples\panel.py "out\my panel.blend"
.\blender.exe probe "out\my panel.blend"
.\blender.exe open "out\my panel.blend" validate export out/panel.glb
```

Put a trusted Python filename first. All subsequent arguments are passed to the script. It runs as `__main__` with access to `bpy`, `bmesh` and `mathutils`. [Read the panel script](examples/panel.py) for a small example. Direct scripts control their own output. Other commands return JSON.

```powershell
# Use one scene for an entire chain.
.\blender.exe run examples/car.py validate save out/car.blend preview out/draft.png
.\blender.exe open out/car.blend render out/final.png
.\blender.exe open out/car.blend cycles cpu render out/cpu.png

# Inspect operators and build a rounded panel directly.
.\blender.exe describe mesh.primitive_torus_add
.\blender.exe add rounded_box Panel '{"shape":{"size":[3,2,1],"radius":0.25,"segments":16}}' validate save out/rounded.blend

# Reuse the same process and scene for multiple requests.
Get-Content examples/scene.jsonl | .\blender.exe --stream
```

For interactive agents, send a UTF-8 JSON object per line to stdin, flush, and read one reply from stdout. Drain stderr separately. Close stdin to finish. Each reply includes `ok`. Check it before using the result. A normal script error exits 1. A missing direct script exits 2. A stream can continue after a failed request.

```jsonl
{"id":1,"cmd":"exec","args":["import bpy; bpy.ops.mesh.primitive_cube_add(size=2)"]}
{"id":2,"cmd":"eval","args":["bpy.context.object.name"]}
{"id":3,"cmd":"save","args":["out/cube.blend"]}
```

**Treat commands as local code execution.** Use trusted scripts and input. A worker can read, change or overwrite files with your permissions. This release has no sandbox or network listener.

## Procedural shapes

Run `shape guide '{}'` to choose a task. The [modelling guide](cli/MODELLING.md) shows how to blend organic volumes, cut a curved opening around a support, attach mesh details, vary folds, distribute strands and fit reference pixels. The recipes run in empty scenes and require no external assets.

From a build containing the [shape tools](cli/SHAPES.md), run `shape help` for general surfaces and measurements or `human help` for the original head study. Both groups work in command chains, Python files and streamed requests. The [constraint guide](cli/CONSTRAINTS.md) covers seam welding, curvature, wall thickness, proportions, calibrated images, adaptive refinement and feature loops. See [editing assemblies](cli/ASSEMBLIES.md) to fit regional shapes and keep keys, attachments and detail levels in sync. Use the matching source and installed modules together.

```powershell
.\blender.exe shape guide '{"topic":"opening"}'
.\blender.exe examples/surface_tools.py out/panel.blend
.\blender.exe human head '{"seed":17}' shape audit '{"name":"Head","intersections":true}' save out/head.blend
.\blender.exe examples/shape_study.py out/studio 17
.\blender.exe examples/shape_solve.py out/fit
```

## What to expect

- Automatic Cycles setup runs on the first render. Use `cycles scene` to keep a scene's device settings. The Windows preview includes OptiX and CUDA kernels targeting sm_120. Other devices can use CPU rendering. See [device selection](cli/CYCLES.md).
- Desktop windows, mouse-driven tools and modal workflows are unavailable. Some add-ons require a GUI. This fork is based on development code. Keep backups of production files.
- The [benchmark notes](cli/BENCHMARK.md) distinguish cold start, command latency and rendering. No city, vehicle fleet or third-party bridge installation is needed.

## Small checkout for CLI changes

Use this with an extracted Windows build to edit the command layer or run the tests without compiling. The sparse checkout measured 859 KiB of Git packs at v0.1.0. It omits native sources.

```powershell
git clone --depth 1 --single-branch --filter=blob:none --sparse https://github.com/SamG-Coder/BlenderCLI.git commands
git -C commands sparse-checkout set --no-cone '/AGENTS.md' '/cli/' '/scripts/modules/_bl_cli.py' '/scripts/modules/bl_shape/' '/checks/test_*.py' '/checks/shape_sweep.py' '/examples/shape_study.py' '/examples/shape_solve.py' '/examples/surface_tools.py' '/examples/panel.py' '/examples/car.py' '/examples/scene.jsonl' '/README.md' '/LICENSE' '/DISTRIBUTION.md' '/.gitattributes' '/.lfsconfig'
$env:BLENDERCLI_EXE = (Resolve-Path .\blender.exe).Path
python -m unittest discover -s commands/checks -p "test*.py"
```

## Build or edit

For Linux x64 or Apple Silicon, follow the [native build guide](cli/PLATFORMS.md). The commands below build the Windows release.

For a small checkout, skip automatic LFS downloads. Run the preparation step only when compiling. It fetches the required data and the pinned Windows libraries. The C++ build still compiles Blender and needs substantial RAM, disk space and time.

```powershell
$env:GIT_LFS_SKIP_SMUDGE = '1'
git clone --depth 1 --single-branch https://github.com/SamG-Coder/BlenderCLI.git
Remove-Item Env:GIT_LFS_SKIP_SMUDGE
Set-Location BlenderCLI
.\cli\prepare.ps1
.\cli\build.cmd
.\install\blender.exe examples/panel.py
```

See [build requirements, the optional NVIDIA build and faster Python-only edits](cli/README.md#build). The combined program is distributed under [GNU GPL v3](LICENSE). Individual components retain [their respective terms](https://github.com/SamG-Coder/BlenderCLI/blob/main/release/license/license.md). BlenderCLI is independent of the Blender Foundation.
