# Windows library review

The [per-library inventory](LIBRARY_INVENTORY.md) lists each shared DLL, native Python module, Windows runtime component, SDK package and code contributor from the MSVC link maps. This review covers the pinned Windows x64 SDK and the BlenderCLI 5.4 Alpha Release build on 13 December 2026.

## Measured changes

| Measurement | Before | After |
|---|---:|---:|
| Executable | 97,318,912 bytes | 91,891,712 bytes |
| Shared DLLs | 67 | 62 |
| Shared DLL bytes | 335,230,464 | 327,788,544 |
| Unique LFS content for the selected SDK files | 2,302,341,354 bytes | 896,658,120 bytes |

The SDK number counts unique file contents in a fresh dependency checkout. The Git history, regular files, transfer overhead and existing LFS cache are separate. The reduced selection configured in both the CPU and NVIDIA profiles. A fresh build of the five shader libraries and a link against the reduced SDK using previously compiled objects succeeded. A full cold build of every target with that SDK remains unverified.

Two identical Python DLL pairs share 7,243,776 bytes on a hard-link-capable volume while keeping the interpreter and application search paths. ZIP extraction generally creates separate copies. The installer leaves both files alone when contents differ or linking fails. An in-place edit of one hard link also changes its partner. Replace files when upgrading.

## Runtime decisions

| Dependency | Decision and evidence |
|---|---|
| Epoxy and SDL3 | The headless Vulkan configuration uses neither GL dispatch nor SDL audio. Enable their corresponding backends to install their runtimes. |
| Jolt | The SDK provides a CMake target without a current BlenderCLI consumer. Blender's existing Bullet path stays enabled. |
| OpenEXRUtil | No importer in this profile. Preserve OpenEXR, OpenEXRCore, Iex, Imath, IlmThread and the image codecs. |
| GMP | Keep the C runtime and C++ headers and import library. Removing the import library broke symbol resolution for diagnostic stream operators. Optimized release code has no surviving import of the C++ DLL. |
| glTF, OIDN and Intel compute | Keep all three glTF bridges and their codecs, denoiser devices and compute loaders. Python and device discovery can load these dynamically. |
| USD, OSL, Embree, FFmpeg and OpenImageIO | Keep direct imports. Making these lazy requires moving their callers behind explicit load boundaries and handling the dependencies between image, volume, material and render libraries. Removing individual files can break process startup. |
| RNA, spaces and editors | Preserve serialized screen data, operator registration, context access, gizmos needed by operators, keymaps and node property updates. Drop window drawing, cursor, layout and drop callbacks. Offscreen rendering uses separate entry points. |

The post-install audit scans ordinary and delayed Windows imports and rejects a dependency on a trimmed DLL. It cannot infer all dynamic library loads from Python or custom add-ons. Configure with `-DWITH_CLI_FULL_RUNTIME=ON` to restore all five auxiliary runtimes for an alternate SDK or plug-in. Existing install directories can contain stale files. Use a fresh staging directory for a release.

## Remapping and build cost

One verified Zstandard archive per shader library replaces 741 individually embedded sources. The preprocessed text occupied 3,982,245 bytes. Its five frames occupy 458,396 bytes, excluding metadata. The GPU retains stable unpacked text for the lifetime of its dependency dictionaries. This trades decoding and working memory during GPU initialization for smaller binaries and fewer build steps. The GPU registration table shares setup code. MSVC Release prefers size in editor space, interface and RNA libraries. The normal optimization policy remains in geometry, simulation and rendering kernels.

The default `cli/prepare.ps1` selection skips unlinked LLVM archives, DPC++ compiler executables, static Eigen BLAS/LAPACK and Ceres debug binaries. SYCL libraries, Eigen headers and runtime devices stay available. Use `.\cli\prepare.ps1 -FullSdk` before enabling LLVM or compiling oneAPI kernels. Include `-Nvidia` when OptiX headers are also needed. The existing release exclusions for debug files still apply.

## Reproduce the audit

```powershell
python cli/runtime_audit.py install --json out/dependencies.json
python checks/library_report.py out/previous install out/inventory.md --maps out/previous.map out/current.map
```

The link maps are optional. Capture each with MSVC's `/MAP` option on the final executable link. With `--sdk lib/windows_x64 out/old.txt out/new.txt`, supply two lists of SDK-relative LFS paths and a checkout containing the materialized baseline files. The report hashes each file to avoid double counting identical content.

`checks/runtime_probe.py` records operator and RNA property signatures, build options, layouts, a saved scene with a modifier and shader nodes, Boolean volumes, module imports and GLB, FBX, USD and OBJ round trips. Each rendering invocation writes decoded EXR pixels for comparison.

```powershell
.\install\blender.exe checks/runtime_probe.py out/probe
foreach ($engine in 'CYCLES_CPU','CYCLES','BLENDER_EEVEE','BLENDER_WORKBENCH') {
    .\install\blender.exe checks/runtime_probe.py out/probe $engine
}
```

The original and updated builds matched on 2,551 operator signatures, 2,413 RNA classes, 46 Boolean build options and the scene probes. The final 96 × 96 renders matched exactly, including CPU Cycles and OptiX on the test GPU. An earlier OptiX run varied by less than 0.0000005 per channel. These checks do not exercise every operator, add-on, device or scene.
