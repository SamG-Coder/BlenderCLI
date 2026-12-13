# BlenderCLI Windows library inventory

This comparison covers BlenderCLI Release x64. The executable changes from 97,318,912 to 91,891,712 bytes. For the build settings, tests and known limits see [the review](LIBRARIES.md).

## Shared DLLs

The consumer column shows an example importer from PE import and delay-import tables, or the runtime loader for plug-ins. A missing importer alone never authorizes removal. The full adjacency list is available from runtime_audit.py with --json.

| DLL | Before B | After B | Dependency | Example consumer | Purpose or reason |
|---|---:|---:|---|---|---|
| aom.dll | 9,915,392 | 9,915,392 | Transitive | avcodec-62.dll | AV1 codec |
| avcodec-62.dll | 36,504,576 | 36,504,576 | Direct | blender.exe | Audio and video codecs |
| avdevice-62.dll | 77,312 | 77,312 | Direct | blender.exe | FFmpeg devices |
| avfilter-11.dll | 4,280,832 | 4,280,832 | Transitive | avdevice-62.dll | FFmpeg filters |
| avformat-62.dll | 2,551,296 | 2,551,296 | Direct | blender.exe | Media containers |
| avutil-60.dll | 1,003,008 | 1,003,008 | Direct | blender.exe | FFmpeg utilities |
| bf_intern_draco_bridge.dll | 43,008 | 43,008 | glTF plug-in | io_scene_gltf2 | glTF compression |
| bf_intern_ktx_bridge.dll | 15,360 | 15,360 | glTF plug-in | io_scene_gltf2 | glTF compression |
| bf_intern_meshopt_bridge.dll | 11,264 | 11,264 | glTF plug-in | io_scene_gltf2 | glTF compression |
| ceres.dll | 4,957,696 | 4,957,696 | Direct | blender.exe | Tracking and nonlinear solves |
| draco.dll | 4,254,208 | 4,254,208 | glTF plug-in | io_scene_gltf2 | glTF compression |
| embree4.dll | 26,929,152 | 26,929,152 | Direct | blender.exe | Ray tracing |
| epoxy-0.dll | 698,880 | 0 | Omit | None found | OpenGL dispatch. Retain when the OpenGL backend is enabled. |
| gmp-10.dll | 1,165,824 | 1,165,824 | Direct | blender.exe | Exact geometry |
| Iex.dll | 290,304 | 290,304 | Direct | blender.exe | EXR exceptions |
| IlmThread.dll | 46,080 | 46,080 | Transitive | openexr.dll | EXR threading |
| imath.dll | 338,432 | 338,432 | Direct | blender.exe | Image and scene math |
| jolt.dll | 3,879,424 | 0 | Omit | None found | SDK includes Jolt. No consumer of the Jolt target in this build. |
| ktx.dll | 2,049,536 | 2,049,536 | glTF plug-in | io_scene_gltf2 | glTF compression |
| libgmpxx.dll | 26,624 | 0 | Omit | None found | Unused GMP C++ runtime. Exact arithmetic still imports the GMP C library. |
| MaterialXCore.dll | 1,017,344 | 1,017,344 | Direct | blender.exe | MaterialX core |
| MaterialXFormat.dll | 173,056 | 173,056 | Direct | blender.exe | MaterialX format |
| MaterialXGenGlsl.dll | 414,208 | 414,208 | Transitive | materialxrenderglsl.dll | MaterialX genglsl |
| MaterialXGenMdl.dll | 410,112 | 410,112 | Python dependency | pymaterialxgenmdl.pyd | MaterialX genmdl |
| MaterialXGenMsl.dll | 313,856 | 313,856 | Python dependency | pymaterialxgenmsl.pyd | MaterialX genmsl |
| MaterialXGenOsl.dll | 165,888 | 165,888 | Python dependency | pymaterialxgenosl.pyd | MaterialX genosl |
| MaterialXGenShader.dll | 896,000 | 896,000 | Transitive | materialxgenglsl.dll | MaterialX genshader |
| MaterialXRender.dll | 619,520 | 619,520 | Transitive | materialxrenderglsl.dll | MaterialX render |
| MaterialXRenderGlsl.dll | 425,472 | 425,472 | Python dependency | pymaterialxrenderglsl.pyd | MaterialX renderglsl |
| MaterialXRenderHw.dll | 20,992 | 20,992 | Python dependency | materialxrenderglsl.dll | MaterialX renderhw |
| MaterialXRenderOsl.dll | 115,200 | 115,200 | Python dependency | pymaterialxrenderosl.pyd | MaterialX renderosl |
| meshoptimizer.dll | 175,616 | 175,616 | glTF plug-in | io_scene_gltf2 | glTF compression |
| OpenAL32.dll | 1,124,352 | 1,124,352 | Direct | blender.exe | Audio device |
| opencolorio_2_5.dll | 5,101,568 | 5,101,568 | Direct | blender.exe | Color management |
| OpenEXR.dll | 850,432 | 850,432 | Direct | blender.exe | EXR image I/O |
| OpenEXRCore.dll | 361,472 | 361,472 | Transitive | openexr.dll | EXR data |
| OpenEXRUtil.dll | 157,184 | 0 | Omit | None found | Unused EXR tools. Keep OpenEXR, OpenEXRCore, Iex, IlmThread and Imath. |
| OpenImageDenoise.dll | 165,376 | 165,376 | Direct | blender.exe | Image denoising API |
| OpenImageDenoise_core.dll | 46,941,696 | 46,941,696 | Transitive | openimagedenoise.dll | Denoiser core and weights |
| OpenImageDenoise_device_cpu.dll | 651,776 | 651,776 | Denoiser / compute loader | OIDN or SYCL loader | Denoising on CPU |
| OpenImageDenoise_device_cuda.dll | 3,240,448 | 3,240,448 | Denoiser / compute loader | OIDN or SYCL loader | Denoising on CUDA |
| OpenImageDenoise_device_hip.dll | 14,461,952 | 14,461,952 | Denoiser / compute loader | OIDN or SYCL loader | Denoising on HIP |
| OpenImageDenoise_device_sycl.dll | 873,472 | 873,472 | Denoiser / compute loader | OIDN or SYCL loader | Denoising on SYCL |
| openimageio.dll | 8,526,336 | 8,526,336 | Direct | blender.exe | Image I/O |
| openimageio_util.dll | 769,024 | 769,024 | Direct | blender.exe | Image I/O support |
| openjph.0.25.dll | 342,528 | 342,528 | Transitive | openexrcore.dll | JPEG 2000 / EXR |
| opentime.dll | 39,936 | 39,936 | Python dependency | _opentime.cp313-win_amd64.pyd | Timeline time values |
| opentimelineio.dll | 763,904 | 763,904 | Direct | blender.exe | Timeline interchange |
| openvdb.dll | 3,622,912 | 3,622,912 | Direct | blender.exe | Sparse volumes |
| oslcomp.dll | 25,617,920 | 25,617,920 | Direct | blender.exe | OSL compiler |
| oslexec.dll | 48,250,880 | 48,250,880 | Direct | blender.exe | OSL evaluation |
| oslnoise.dll | 37,888 | 37,888 | Transitive | oslexec.dll | OSL noise |
| oslquery.dll | 143,872 | 143,872 | Direct | blender.exe | OSL shader metadata |
| SDL3.dll | 2,679,808 | 0 | Omit | None found | SDL audio/window backend. Retain when SDL is enabled. |
| shaderc_shared.dll | 4,825,600 | 4,825,600 | Direct | blender.exe | Vulkan shader compilation |
| sndfile.dll | 1,862,144 | 1,862,144 | Direct | blender.exe | Audio files |
| swresample-6.dll | 124,928 | 124,928 | Transitive | avcodec-62.dll | Audio resampling |
| swscale-9.dll | 1,044,992 | 1,044,992 | Direct | blender.exe | Video scaling |
| sycl9.dll | 3,407,360 | 3,407,360 | Transitive | embree4.dll | Embree and Intel compute |
| tbb12.dll | 346,112 | 346,112 | Direct | blender.exe | Parallel execution |
| tbbmalloc.dll | 113,664 | 113,664 | Direct | blender.exe | Parallel allocator |
| tbbmalloc_proxy.dll | 30,720 | 30,720 | Direct | blender.exe | Allocator interposition |
| ur_adapter_level_zero_v2.dll | 980,480 | 980,480 | Denoiser / compute loader | OIDN or SYCL loader | Intel Unified Runtime |
| ur_loader.dll | 1,096,192 | 1,096,192 | Denoiser / compute loader | OIDN or SYCL loader | Intel Unified Runtime |
| ur_win_proxy_loader.dll | 32,256 | 32,256 | Transitive | sycl9.dll | Intel Unified Runtime |
| usd_ms.dll | 52,137,984 | 52,137,984 | Direct | blender.exe | USD and Hydra |
| vulkan-1.dll | 717,824 | 717,824 | Transitive | usd_ms.dll | Vulkan loader |

## Interpreter, extensions, launchers and runtime support

These native files retain their installed paths. The Python DLL copies can share physical storage on a hard-link-capable filesystem. Third-party add-on directories are outside this comparison.

| File | Bytes | Action |
|---|---:|---|
| 5.4/python/DLLs/_asyncio.pyd | 60,416 | Keep importable Python module |
| 5.4/python/DLLs/_bz2.pyd | 80,896 | Keep importable Python module |
| 5.4/python/DLLs/_ctypes.pyd | 130,048 | Keep importable Python module |
| 5.4/python/DLLs/_decimal.pyd | 335,872 | Keep importable Python module |
| 5.4/python/DLLs/_elementtree.pyd | 131,072 | Keep importable Python module |
| 5.4/python/DLLs/_hashlib.pyd | 51,200 | Keep importable Python module |
| 5.4/python/DLLs/_lzma.pyd | 156,160 | Keep importable Python module |
| 5.4/python/DLLs/_multiprocessing.pyd | 23,552 | Keep importable Python module |
| 5.4/python/DLLs/_overlapped.pyd | 44,032 | Keep importable Python module |
| 5.4/python/DLLs/_queue.pyd | 20,992 | Keep importable Python module |
| 5.4/python/DLLs/_socket.pyd | 74,240 | Keep importable Python module |
| 5.4/python/DLLs/_sqlite3.pyd | 108,544 | Keep importable Python module |
| 5.4/python/DLLs/_ssl.pyd | 173,056 | Keep importable Python module |
| 5.4/python/DLLs/_uuid.pyd | 13,824 | Keep importable Python module |
| 5.4/python/DLLs/_wmi.pyd | 25,600 | Keep importable Python module |
| 5.4/python/DLLs/_zoneinfo.pyd | 36,864 | Keep importable Python module |
| 5.4/python/DLLs/libcrypto-3.dll | 6,500,352 | Keep runtime support |
| 5.4/python/DLLs/libffi-8.dll | 48,640 | Keep runtime support |
| 5.4/python/DLLs/libssl-3.dll | 1,578,496 | Keep runtime support |
| 5.4/python/DLLs/pyexpat.pyd | 210,944 | Keep importable Python module |
| 5.4/python/DLLs/select.pyd | 18,944 | Keep importable Python module |
| 5.4/python/DLLs/sqlite3.dll | 1,572,864 | Keep runtime support |
| 5.4/python/DLLs/unicodedata.pyd | 696,832 | Keep importable Python module |
| 5.4/python/DLLs/winsound.pyd | 17,920 | Keep importable Python module |
| 5.4/python/bin/python.exe | 91,648 | Keep interpreter, packaging or environment launcher |
| 5.4/python/bin/python3.dll | 58,368 | Share identical storage |
| 5.4/python/bin/python313.dll | 7,185,408 | Share identical storage |
| 5.4/python/lib/site-packages/Cython/Compiler/Code.cp313-win_amd64.pyd | 888,320 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/Compiler/FlowControl.cp313-win_amd64.pyd | 458,240 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/Compiler/FusedNode.cp313-win_amd64.pyd | 302,592 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/Compiler/Parsing.cp313-win_amd64.pyd | 762,880 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/Compiler/Scanning.cp313-win_amd64.pyd | 225,280 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/Compiler/Visitor.cp313-win_amd64.pyd | 241,664 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/Plex/Actions.cp313-win_amd64.pyd | 51,200 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/Plex/DFA.cp313-win_amd64.pyd | 79,872 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/Plex/Machines.cp313-win_amd64.pyd | 110,080 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/Plex/Scanners.cp313-win_amd64.pyd | 78,336 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/Plex/Transitions.cp313-win_amd64.pyd | 86,016 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/Runtime/refnanny.cp313-win_amd64.pyd | 58,880 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/StringIOTree.cp313-win_amd64.pyd | 59,392 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/Tempita/_tempita.cp313-win_amd64.pyd | 364,032 | Keep importable Python module |
| 5.4/python/lib/site-packages/Cython/Utils.cp313-win_amd64.pyd | 263,168 | Keep importable Python module |
| 5.4/python/lib/site-packages/MaterialX/PyMaterialXCore.pyd | 1,337,344 | Keep importable Python module |
| 5.4/python/lib/site-packages/MaterialX/PyMaterialXFormat.pyd | 323,072 | Keep importable Python module |
| 5.4/python/lib/site-packages/MaterialX/PyMaterialXGenGlsl.pyd | 209,920 | Keep importable Python module |
| 5.4/python/lib/site-packages/MaterialX/PyMaterialXGenMdl.pyd | 178,176 | Keep importable Python module |
| 5.4/python/lib/site-packages/MaterialX/PyMaterialXGenMsl.pyd | 199,168 | Keep importable Python module |
| 5.4/python/lib/site-packages/MaterialX/PyMaterialXGenOsl.pyd | 189,440 | Keep importable Python module |
| 5.4/python/lib/site-packages/MaterialX/PyMaterialXGenShader.pyd | 499,200 | Keep importable Python module |
| 5.4/python/lib/site-packages/MaterialX/PyMaterialXRender.pyd | 501,248 | Keep importable Python module |
| 5.4/python/lib/site-packages/MaterialX/PyMaterialXRenderGlsl.pyd | 321,536 | Keep importable Python module |
| 5.4/python/lib/site-packages/MaterialX/PyMaterialXRenderOsl.pyd | 218,624 | Keep importable Python module |
| 5.4/python/lib/site-packages/OpenEXR.cp313-win_amd64.pyd | 645,632 | Keep importable Python module |
| 5.4/python/lib/site-packages/OpenImageIO/OpenImageIO.pyd | 1,458,688 | Keep importable Python module |
| 5.4/python/lib/site-packages/PyOpenColorIO/PyOpenColorIO.pyd | 2,449,408 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/_core/_multiarray_tests.cp313-win_amd64.pyd | 63,488 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/_core/_multiarray_umath.cp313-win_amd64.pyd | 4,492,800 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/_core/_operand_flag_tests.cp313-win_amd64.pyd | 12,288 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/_core/_rational_tests.cp313-win_amd64.pyd | 39,936 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/_core/_simd.cp313-win_amd64.pyd | 2,410,496 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/_core/_struct_ufunc_tests.cp313-win_amd64.pyd | 14,336 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/_core/_umath_tests.cp313-win_amd64.pyd | 34,304 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/fft/_pocketfft_umath.cp313-win_amd64.pyd | 276,480 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/linalg/_umath_linalg.cp313-win_amd64.pyd | 1,460,224 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/linalg/lapack_lite.cp313-win_amd64.pyd | 286,720 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/random/_bounded_integers.cp313-win_amd64.pyd | 225,280 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/random/_common.cp313-win_amd64.pyd | 177,152 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/random/_generator.cp313-win_amd64.pyd | 753,152 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/random/_mt19937.cp313-win_amd64.pyd | 89,088 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/random/_pcg64.cp313-win_amd64.pyd | 96,768 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/random/_philox.cp313-win_amd64.pyd | 83,456 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/random/_sfc64.cp313-win_amd64.pyd | 60,928 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/random/bit_generator.cp313-win_amd64.pyd | 174,592 | Keep importable Python module |
| 5.4/python/lib/site-packages/numpy/random/mtrand.cp313-win_amd64.pyd | 636,928 | Keep importable Python module |
| 5.4/python/lib/site-packages/opentimelineio/_opentime.cp313-win_amd64.pyd | 279,552 | Keep importable Python module |
| 5.4/python/lib/site-packages/opentimelineio/_otio.cp313-win_amd64.pyd | 813,568 | Keep importable Python module |
| 5.4/python/lib/site-packages/openvdb.cp313-win_amd64.pyd | 5,740,032 | Keep importable Python module |
| 5.4/python/lib/site-packages/oslquery/oslquery.cp313-win_amd64.pyd | 214,528 | Keep importable Python module |
| 5.4/python/lib/site-packages/pip/_vendor/distlib/t32.exe | 97,792 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/pip/_vendor/distlib/t64-arm.exe | 182,784 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/pip/_vendor/distlib/t64.exe | 108,032 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/pip/_vendor/distlib/w32.exe | 91,648 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/pip/_vendor/distlib/w64-arm.exe | 168,448 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/pip/_vendor/distlib/w64.exe | 101,888 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/pxr/Ar/_ar.pyd | 240,640 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/CameraUtil/_cameraUtil.pyd | 103,936 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/ExecIr/_execIr.pyd | 178,688 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/GeomUtil/_geomUtil.pyd | 76,288 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/Gf/_gf.pyd | 2,825,216 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/Glf/_glf.pyd | 132,096 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/Kind/_kind.pyd | 61,952 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/Pcp/_pcp.pyd | 678,912 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/Plug/_plug.pyd | 259,072 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/PxOsd/_pxOsd.pyd | 161,280 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/Sdf/_sdf.pyd | 4,401,152 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/Sdr/_sdr.pyd | 581,120 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/Tf/_tf.pyd | 914,432 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/Trace/_trace.pyd | 212,480 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/Ts/_ts.pyd | 376,320 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/Usd/_usd.pyd | 2,207,744 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdAppUtils/_usdAppUtils.pyd | 65,024 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdGeom/_usdGeom.pyd | 1,455,104 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdHydra/_usdHydra.pyd | 121,856 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdImagingGL/_usdImagingGL.pyd | 232,448 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdLod/_usdLod.pyd | 298,496 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdLux/_usdLux.pyd | 662,528 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdMedia/_usdMedia.pyd | 135,168 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdMtlx/_usdMtlx.pyd | 94,208 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdPhysics/_usdPhysics.pyd | 1,956,864 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdProc/_usdProc.pyd | 64,000 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdProfiles/_usdProfiles.pyd | 156,160 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdRender/_usdRender.pyd | 160,256 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdRi/_usdRi.pyd | 211,968 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdSemantics/_usdSemantics.pyd | 117,760 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdShade/_usdShade.pyd | 771,072 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdSkel/_usdSkel.pyd | 631,296 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdUI/_usdUI.pyd | 287,232 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdUtils/_usdUtils.pyd | 342,528 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdValidation/_usdValidation.pyd | 384,512 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/UsdVol/_usdVol.pyd | 546,816 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/Vt/_vt.pyd | 6,068,736 | Keep importable Python module |
| 5.4/python/lib/site-packages/pxr/Work/_work.pyd | 21,504 | Keep importable Python module |
| 5.4/python/lib/site-packages/setuptools/cli-32.exe | 11,776 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/setuptools/cli-64.exe | 14,336 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/setuptools/cli-arm64.exe | 13,824 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/setuptools/cli.exe | 11,776 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/setuptools/gui-32.exe | 11,776 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/setuptools/gui-64.exe | 14,336 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/setuptools/gui-arm64.exe | 13,824 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/setuptools/gui.exe | 11,776 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/site-packages/zstandard/backend_c.cp313-win_amd64.pyd | 571,904 | Keep importable Python module |
| 5.4/python/lib/venv/scripts/nt/venvlauncher.exe | 239,104 | Keep interpreter, packaging or environment launcher |
| 5.4/python/lib/venv/scripts/nt/venvwlauncher.exe | 234,496 | Keep interpreter, packaging or environment launcher |
| blender.crt/api-ms-win-core-console-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-console-l1-2-0.dll | 23,024 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-datetime-l1-1-0.dll | 23,024 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-debug-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-errorhandling-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-fibers-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-fibers-l1-1-1.dll | 23,024 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-file-l1-1-0.dll | 27,080 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-file-l1-2-0.dll | 23,024 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-file-l2-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-handle-l1-1-0.dll | 23,024 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-heap-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-interlocked-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-kernel32-legacy-l1-1-1.dll | 23,024 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-libraryloader-l1-1-0.dll | 23,024 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-localization-l1-2-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-memory-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-namedpipe-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-processenvironment-l1-1-0.dll | 23,024 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-processthreads-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-processthreads-l1-1-1.dll | 23,024 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-profile-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-rtlsupport-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-string-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-synch-l1-1-0.dll | 23,024 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-synch-l1-2-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-sysinfo-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-sysinfo-l1-2-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-timezone-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-core-util-l1-1-0.dll | 23,024 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-conio-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-convert-l1-1-0.dll | 27,080 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-environment-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-filesystem-l1-1-0.dll | 23,024 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-heap-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-locale-l1-1-0.dll | 23,024 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-math-l1-1-0.dll | 31,176 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-multibyte-l1-1-0.dll | 31,176 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-private-l1-1-0.dll | 76,272 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-process-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-runtime-l1-1-0.dll | 27,080 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-stdio-l1-1-0.dll | 27,120 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-string-l1-1-0.dll | 27,080 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-time-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/api-ms-win-crt-utility-l1-1-0.dll | 22,984 | Keep Windows runtime and compatibility forwarding |
| blender.crt/concrt140.dll | 374,200 | Keep Windows runtime and compatibility forwarding |
| blender.crt/msvcp140.dll | 643,512 | Keep Windows runtime and compatibility forwarding |
| blender.crt/msvcp140_1.dll | 35,768 | Keep Windows runtime and compatibility forwarding |
| blender.crt/msvcp140_2.dll | 274,872 | Keep Windows runtime and compatibility forwarding |
| blender.crt/msvcp140_atomic_wait.dll | 57,792 | Keep Windows runtime and compatibility forwarding |
| blender.crt/msvcp140_codecvt_ids.dll | 31,160 | Keep Windows runtime and compatibility forwarding |
| blender.crt/vcruntime140.dll | 178,616 | Keep Windows runtime and compatibility forwarding |
| blender.crt/vcruntime140_1.dll | 50,112 | Keep Windows runtime and compatibility forwarding |
| blender_cpu_check.dll | 14,848 | Keep runtime support |
| python3.dll | 58,368 | Share identical storage |
| python313.dll | 7,185,408 | Share identical storage |
| ucrtbase.dll | 1,378,760 | Keep Windows runtime and compatibility forwarding |

## Windows SDK selection

Unique LFS payload by SHA-256 changes from 2,302,341,354 to 896,658,120 bytes. Directory sizes below count each checkout path. Network overhead and files outside LFS are excluded.

| Package | Before B | After B | Selection |
|---|---:|---:|---|
| abseil | 19,880,140 | 19,880,140 | Unchanged |
| alembic | 44,059,210 | 44,059,210 | Unchanged |
| aom | 9,942,716 | 9,942,716 | Unchanged |
| brotli | 258,232 | 258,232 | Unchanged |
| ceres | 33,031,416 | 5,094,748 | Skip the debug DLL and import library. |
| dpcpp | 494,905,370 | 34,126,874 | Skip compiler executables. Keep SYCL and Unified Runtime for Embree and denoising. |
| draco | 23,550,044 | 23,550,044 | Unchanged |
| eigen | 184,026,126 | 3,159,234 | Use headers. Skip unlinked static BLAS and LAPACK archives. |
| embree | 30,784,727 | 30,784,727 | Unchanged |
| epoxy | 1,372,334 | 1,372,334 | Unchanged |
| ffmpeg | 46,417,992 | 46,417,992 | Unchanged |
| fftw3 | 4,945,964 | 4,945,964 | Unchanged |
| fmt | 2,106,578 | 2,106,578 | Unchanged |
| freetype | 2,203,396 | 2,203,396 | Unchanged |
| Fribidi | 181,846 | 181,846 | Unchanged |
| gmp | 1,320,596 | 1,320,596 | Unchanged |
| harfbuzz | 20,450,618 | 20,450,618 | Unchanged |
| haru | 1,804,094 | 1,804,094 | Unchanged |
| hiprt | 1,173,252 | 1,173,252 | Unchanged |
| imath | 359,794 | 359,794 | Unchanged |
| jolt | 7,250,600 | 7,250,600 | Unchanged |
| jpeg | 793,830 | 793,830 | Unchanged |
| ktx | 2,096,476 | 2,096,476 | Unchanged |
| level-zero | 4,070,424 | 4,070,424 | Unchanged |
| llvm | 845,625,658 | 3,217,408 | Skip standalone static toolchain archives. WITH_LLVM is off. |
| manifold | 60,961,794 | 60,961,794 | Unchanged |
| MaterialX | 32,584,168 | 32,584,168 | Unchanged |
| meshoptimizer | 198,842 | 198,842 | Unchanged |
| openal | 1,161,914 | 1,161,914 | Unchanged |
| opencolorio | 30,516,914 | 30,516,914 | Unchanged |
| openexr | 7,051,034 | 7,051,034 | Unchanged |
| openimagedenoise | 66,756,622 | 66,756,622 | Unchanged |
| OpenImageIO | 19,591,956 | 19,591,956 | Unchanged |
| openjpeg | 889,560 | 889,560 | Unchanged |
| openjph | 1,099,706 | 1,099,706 | Unchanged |
| openpgl | 20,279,382 | 20,279,382 | Unchanged |
| opensubdiv | 11,335,662 | 11,335,662 | Unchanged |
| opentimelineio | 7,794,384 | 7,794,384 | Unchanged |
| openvdb | 24,682,294 | 24,682,294 | Unchanged |
| osl | 80,517,992 | 80,517,992 | Unchanged |
| png | 655,690 | 655,690 | Unchanged |
| potrace | 315,392 | 315,392 | Unchanged |
| pthreads | 190,332 | 190,332 | Unchanged |
| pugixml | 747,108 | 747,108 | Unchanged |
| pystring | 409,120 | 409,120 | Unchanged |
| python | 66,649,883 | 66,649,883 | Unchanged |
| rubberband | 5,920,034 | 5,920,034 | Unchanged |
| sdl | 2,963,380 | 2,963,380 | Unchanged |
| shaderc | 4,841,932 | 4,841,932 | Unchanged |
| sndfile | 1,871,556 | 1,871,556 | Unchanged |
| tbb | 596,824 | 596,824 | Unchanged |
| thorvg | 2,163,026 | 2,163,026 | Unchanged |
| tracy | 983,868 | 983,868 | Unchanged |
| usd | 158,241,658 | 158,241,658 | Unchanged |
| vulkan | 783,978 | 783,978 | Unchanged |
| webp | 2,145,634 | 2,145,634 | Unchanged |
| xml2 | 4,226,664 | 4,226,664 | Unchanged |
| xr_openxr_sdk | 9,411,200 | 9,411,200 | Unchanged |
| zlib | 197,806 | 197,806 | Unchanged |
| zstd | 1,534,114 | 1,534,114 | Unchanged |

## Linked code

This table estimates .text bytes by distance to the next distinct symbol in the same MSVC code segment. Shared symbols are attributed to the first owner. Padding, compiler folding and import thunks affect attribution. These are neither archive sizes nor independent savings. The table includes system imports and standalone objects with code.

| Library or object | Before B | After B | Action |
|---|---:|---:|---|
| absl_base | 1,264 | 1,264 | Keep linked contribution. No verified independent removal. |
| absl_city | 1,424 | 1,424 | Keep linked contribution. No verified independent removal. |
| absl_examine_stack | 560 | 560 | Keep linked contribution. No verified independent removal. |
| absl_hash | 144 | 144 | Keep linked contribution. No verified independent removal. |
| absl_int128 | 896 | 896 | Keep linked contribution. No verified independent removal. |
| absl_kernel_timeout_internal | 304 | 304 | Keep linked contribution. No verified independent removal. |
| absl_log_globals | 784 | 784 | Keep linked contribution. No verified independent removal. |
| absl_log_internal_check_op | 1,168 | 1,184 | Keep linked contribution. No verified independent removal. |
| absl_log_internal_format | 1,392 | 1,392 | Keep linked contribution. No verified independent removal. |
| absl_log_internal_globals | 192 | 192 | Keep linked contribution. No verified independent removal. |
| absl_log_internal_log_sink_set | 1,824 | 1,824 | Keep linked contribution. No verified independent removal. |
| absl_log_internal_message | 5,264 | 5,264 | Keep linked contribution. No verified independent removal. |
| absl_log_internal_proto | 1,648 | 1,648 | Keep linked contribution. No verified independent removal. |
| absl_malloc_internal | 3,056 | 3,056 | Keep linked contribution. No verified independent removal. |
| absl_raw_logging_internal | 688 | 688 | Keep linked contribution. No verified independent removal. |
| absl_spinlock_wait | 352 | 352 | Keep linked contribution. No verified independent removal. |
| absl_stacktrace | 256 | 256 | Keep linked contribution. No verified independent removal. |
| absl_str_format_internal | 20,016 | 19,872 | Keep linked contribution. No verified independent removal. |
| absl_strerror | 960 | 960 | Keep linked contribution. No verified independent removal. |
| absl_strings | 560 | 560 | Keep linked contribution. No verified independent removal. |
| absl_strings_internal | 352 | 352 | Keep linked contribution. No verified independent removal. |
| absl_symbolize | 208 | 208 | Keep linked contribution. No verified independent removal. |
| absl_synchronization | 8,720 | 8,720 | Keep linked contribution. No verified independent removal. |
| absl_throw_delegate | 224 | 224 | Keep linked contribution. No verified independent removal. |
| absl_time | 7,648 | 7,648 | Keep linked contribution. No verified independent removal. |
| absl_time_zone | 10,224 | 10,224 | Keep linked contribution. No verified independent removal. |
| Alembic | 479,792 | 479,738 | Keep linked contribution. No verified independent removal. |
| audaspace | 244,751 | 244,880 | Keep linked contribution. No verified independent removal. |
| audaspace-py | 55,376 | 55,370 | Keep linked contribution. No verified independent removal. |
| avcodec | 156 | 156 | Keep linked contribution. No verified independent removal. |
| avdevice | 12 | 12 | Keep linked contribution. No verified independent removal. |
| avformat | 156 | 156 | Keep linked contribution. No verified independent removal. |
| avutil | 304 | 304 | Keep linked contribution. No verified independent removal. |
| bf_animrig | 103,984 | 102,304 | Keep core implementation. No verified window-only boundary. |
| bf_asset_system | 98,848 | 98,976 | Keep core implementation. No verified window-only boundary. |
| bf_blenfont | 43,712 | 43,472 | Keep core implementation. No verified window-only boundary. |
| bf_blenkernel | 9,117,774 | 9,111,216 | Keep core implementation. No verified window-only boundary. |
| bf_blenlib | 1,346,032 | 1,344,912 | Keep core implementation. No verified window-only boundary. |
| bf_blenloader | 618,944 | 619,024 | Keep reflection, file schema and compatibility. |
| bf_blenloader_core | 1,312 | 1,312 | Keep reflection, file schema and compatibility. |
| bf_blentranslation | 25,408 | 25,408 | Keep core implementation. No verified window-only boundary. |
| bf_bmesh | 745,008 | 745,008 | Keep core implementation. No verified window-only boundary. |
| bf_compositor | 388,640 | 389,937 | Keep render paths. |
| bf_depsgraph | 284,640 | 284,624 | Keep core implementation. No verified window-only boundary. |
| bf_dna | 40,240 | 40,256 | Keep reflection, file schema and compatibility. |
| bf_draw | 1,762,976 | 1,759,616 | Keep render paths. |
| bf_editor_animation | 388,656 | 349,692 | Keep editing operations and Python operator implementations. |
| bf_editor_armature | 190,336 | 191,248 | Keep editing operations and Python operator implementations. |
| bf_editor_asset | 121,104 | 120,508 | Keep editing operations and Python operator implementations. |
| bf_editor_curve | 149,984 | 149,984 | Keep editing operations and Python operator implementations. |
| bf_editor_curves | 168,960 | 168,976 | Keep editing operations and Python operator implementations. |
| bf_editor_geometry | 62,768 | 62,868 | Keep editing operations and Python operator implementations. |
| bf_editor_gizmo_library | 45,808 | 45,808 | Keep RNA, registration and operator dependencies. Audit callbacks individually. |
| bf_editor_gpencil_legacy | 35,488 | 34,896 | Keep editing operations and Python operator implementations. |
| bf_editor_grease_pencil | 490,304 | 490,280 | Keep editing operations and Python operator implementations. |
| bf_editor_id_management | 3,424 | 3,424 | Keep editing operations and Python operator implementations. |
| bf_editor_interface | 1,009,840 | 873,872 | Keep RNA, registration and operator dependencies. Audit callbacks individually. |
| bf_editor_io | 81,472 | 81,472 | Keep editing operations and Python operator implementations. |
| bf_editor_lattice | 11,440 | 11,440 | Keep editing operations and Python operator implementations. |
| bf_editor_mask | 51,584 | 45,648 | Keep editing operations and Python operator implementations. |
| bf_editor_mesh | 474,928 | 475,180 | Keep editing operations and Python operator implementations. |
| bf_editor_metaball | 9,968 | 9,968 | Keep editing operations and Python operator implementations. |
| bf_editor_object | 444,560 | 444,224 | Keep editing operations and Python operator implementations. |
| bf_editor_physics | 93,344 | 93,344 | Keep editing operations and Python operator implementations. |
| bf_editor_pointcloud | 21,312 | 21,312 | Keep editing operations and Python operator implementations. |
| bf_editor_render | 82,272 | 82,256 | Keep editing operations and Python operator implementations. |
| bf_editor_scene | 14,048 | 14,048 | Keep editing operations and Python operator implementations. |
| bf_editor_screen | 178,400 | 172,140 | Keep RNA, registration and operator dependencies. Audit callbacks individually. |
| bf_editor_sculpt_paint | 1,959,856 | 1,960,044 | Keep editing operations and Python operator implementations. |
| bf_editor_sound | 8,864 | 8,864 | Keep editing operations and Python operator implementations. |
| bf_editor_space_action | 57,568 | 42,845 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_api | 1,360 | 1,196 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_buttons | 37,920 | 31,559 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_clip | 120,128 | 80,728 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_console | 15,760 | 12,544 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_file | 140,112 | 97,333 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_graph | 115,776 | 88,437 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_image | 95,792 | 80,660 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_info | 23,312 | 21,144 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_nla | 53,216 | 38,244 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_node | 403,568 | 252,276 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_outliner | 223,760 | 167,853 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_project | 18,176 | 16,104 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_script | 1,632 | 1,600 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_sequencer | 253,344 | 160,164 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_spreadsheet | 159,520 | 114,589 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_statusbar | 1,280 | 1,228 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_text | 67,408 | 48,552 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_topbar | 4,352 | 3,992 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_userpref | 21,504 | 18,385 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_space_view3d | 388,656 | 329,563 | Keep space data, contexts and operators. Omit window callbacks. |
| bf_editor_transform | 452,896 | 451,550 | Keep editing operations and Python operator implementations. |
| bf_editor_undo | 12,368 | 12,368 | Keep editing operations and Python operator implementations. |
| bf_editor_util | 42,112 | 36,112 | Keep editing operations and Python operator implementations. |
| bf_editor_uvedit | 236,688 | 235,904 | Keep editing operations and Python operator implementations. |
| bf_freestyle | 556,848 | 556,886 | Keep render paths. |
| bf_functions | 511,744 | 511,760 | Keep core implementation. No verified window-only boundary. |
| bf_geometry | 1,612,984 | 1,612,516 | Keep core implementation. No verified window-only boundary. |
| bf_gpu | 5,098,304 | 4,614,864 | Keep Vulkan and offscreen execution. Share registration code. |
| bf_ikplugin | 34,416 | 34,416 | Keep core implementation. No verified window-only boundary. |
| bf_imbuf | 282,672 | 281,872 | Keep core implementation. No verified window-only boundary. |
| bf_imbuf_cineon | 14,128 | 14,128 | Keep core implementation. No verified window-only boundary. |
| bf_imbuf_movie | 53,952 | 53,952 | Keep core implementation. No verified window-only boundary. |
| bf_imbuf_opencolorio | 74,736 | 72,816 | Keep core implementation. No verified window-only boundary. |
| bf_imbuf_openexr | 51,568 | 51,536 | Keep core implementation. No verified window-only boundary. |
| bf_imbuf_openimageio | 10,960 | 10,960 | Keep core implementation. No verified window-only boundary. |
| bf_intern_clog | 7,776 | 7,776 | Keep core implementation. No verified window-only boundary. |
| bf_intern_cycles | 373,904 | 374,000 | Keep core implementation. No verified window-only boundary. |
| bf_intern_dualcon | 60,304 | 60,304 | Keep core implementation. No verified window-only boundary. |
| bf_intern_eigen | 128,608 | 128,608 | Keep core implementation. No verified window-only boundary. |
| bf_intern_ghost | 36,480 | 36,476 | Keep core implementation. No verified window-only boundary. |
| bf_intern_guardedalloc | 12,240 | 12,240 | Keep core implementation. No verified window-only boundary. |
| bf_intern_iksolver | 63,600 | 63,600 | Keep core implementation. No verified window-only boundary. |
| bf_intern_itasc | 147,568 | 147,568 | Keep core implementation. No verified window-only boundary. |
| bf_intern_libmv | 765,485 | 765,485 | Keep core implementation. No verified window-only boundary. |
| bf_intern_mantaflow | 163,120 | 163,040 | Keep core implementation. No verified window-only boundary. |
| bf_intern_memutil | 3,824 | 3,824 | Keep core implementation. No verified window-only boundary. |
| bf_intern_opensubdiv | 42,240 | 42,240 | Keep core implementation. No verified window-only boundary. |
| bf_intern_openvdb | 16 | 16 | Keep core implementation. No verified window-only boundary. |
| bf_intern_quadriflow | 11,024 | 11,024 | Keep core implementation. No verified window-only boundary. |
| bf_intern_rigidbody | 21,840 | 21,832 | Keep core implementation. No verified window-only boundary. |
| bf_intern_sky | 23,264 | 23,264 | Keep core implementation. No verified window-only boundary. |
| bf_intern_slim | 123,120 | 123,120 | Keep core implementation. No verified window-only boundary. |
| bf_intern_uriconvert | 288 | 288 | Keep core implementation. No verified window-only boundary. |
| bf_intern_utfconv | 2,288 | 2,288 | Keep core implementation. No verified window-only boundary. |
| bf_io_alembic | 603,056 | 603,056 | Keep format support. Candidate for a lazy importer/exporter boundary. |
| bf_io_common | 40,112 | 40,128 | Keep format support. Candidate for a lazy importer/exporter boundary. |
| bf_io_csv | 10,688 | 10,688 | Keep format support. Candidate for a lazy importer/exporter boundary. |
| bf_io_fbx | 114,224 | 114,240 | Keep format support. Candidate for a lazy importer/exporter boundary. |
| bf_io_grease_pencil | 52,208 | 51,920 | Keep format support. Candidate for a lazy importer/exporter boundary. |
| bf_io_otio | 120,224 | 120,252 | Keep format support. Candidate for a lazy importer/exporter boundary. |
| bf_io_ply | 77,440 | 77,456 | Keep format support. Candidate for a lazy importer/exporter boundary. |
| bf_io_spz | 19,536 | 19,536 | Keep format support. Candidate for a lazy importer/exporter boundary. |
| bf_io_stl | 30,720 | 30,720 | Keep format support. Candidate for a lazy importer/exporter boundary. |
| bf_io_usd | 832,352 | 832,096 | Keep format support. Candidate for a lazy importer/exporter boundary. |
| bf_io_wavefront_obj | 125,664 | 125,644 | Keep format support. Candidate for a lazy importer/exporter boundary. |
| bf_modifiers | 1,467,344 | 1,467,504 | Keep core implementation. No verified window-only boundary. |
| bf_nodes | 760,080 | 764,255 | Keep node declarations and execution. |
| bf_nodes_composite | 706,544 | 706,496 | Keep node declarations and execution. |
| bf_nodes_compositor_generated | 448 | 448 | Keep node declarations and execution. |
| bf_nodes_function | 614,016 | 614,128 | Keep node declarations and execution. |
| bf_nodes_functions_generated | 288 | 288 | Keep node declarations and execution. |
| bf_nodes_geometry | 3,133,728 | 3,132,848 | Keep node declarations and execution. |
| bf_nodes_geometry_generated | 1,504 | 1,504 | Keep node declarations and execution. |
| bf_nodes_shader | 713,712 | 714,384 | Keep node declarations and execution. |
| bf_nodes_texture | 30,944 | 30,932 | Keep node declarations and execution. |
| bf_python | 212,928 | 212,920 | Keep Python interface. |
| bf_python_bmesh | 63,840 | 63,840 | Keep Python interface. |
| bf_python_ext | 57,552 | 57,552 | Keep Python interface. |
| bf_python_gpu | 46,240 | 46,272 | Keep Python interface. |
| bf_python_mathutils | 113,728 | 113,704 | Keep Python interface. |
| bf_render | 137,424 | 136,976 | Keep render paths. |
| bf_render_hydra | 69,568 | 69,568 | Keep core implementation. No verified window-only boundary. |
| bf_rna | 2,126,320 | 1,903,281 | Keep reflection, file schema and compatibility. |
| bf_sequencer | 336,688 | 316,640 | Keep core implementation. No verified window-only boundary. |
| bf_shader_fx | 9,552 | 9,552 | Keep core implementation. No verified window-only boundary. |
| bf_simulation | 60,720 | 60,720 | Keep core implementation. No verified window-only boundary. |
| bf_windowmanager | 304,110 | 304,078 | Keep RNA, registration and operator dependencies. Audit callbacks individually. |
| blender_cpu_check | 18 | 18 | Keep linked contribution. No verified independent removal. |
| brotlicommon-static | 1,072 | 1,072 | Keep linked contribution. No verified independent removal. |
| brotlidec-static | 26,688 | 26,688 | Keep linked contribution. No verified independent removal. |
| ceres | 131 | 131 | Keep linked contribution. No verified independent removal. |
| comsupp | 392 | 392 | Keep linked contribution. No verified independent removal. |
| creator.cc.obj | 2,160 | 2,160 | Keep linked contribution. No verified independent removal. |
| creator_args.cc.obj | 29,584 | 29,744 | Keep linked contribution. No verified independent removal. |
| creator_signals.cc.obj | 3,262 | 3,262 | Keep linked contribution. No verified independent removal. |
| cycles_bvh | 128,366 | 128,414 | Keep render paths. |
| cycles_device | 229,056 | 229,024 | Keep render paths. |
| cycles_graph | 15,376 | 15,376 | Keep render paths. |
| cycles_integrator | 188,048 | 188,048 | Keep render paths. |
| cycles_kernel_cpu | 2,595,456 | 2,595,456 | Keep render paths. |
| cycles_kernel_osl | 130,656 | 130,656 | Keep render paths. |
| cycles_scene | 1,365,376 | 1,365,616 | Keep render paths. |
| cycles_session | 99,952 | 99,952 | Keep render paths. |
| cycles_subd | 137,808 | 137,808 | Keep render paths. |
| cycles_util | 658,257 | 658,257 | Keep render paths. |
| extern_bullet | 517,821 | 517,825 | Keep external algorithm or platform adapter. |
| extern_cuew | 9,872 | 9,872 | Keep external algorithm or platform adapter. |
| extern_curve_fit_nd | 66,208 | 66,208 | Keep external algorithm or platform adapter. |
| extern_gflags | 18,404 | 18,404 | Keep external algorithm or platform adapter. |
| extern_glog | 26,556 | 26,556 | Keep external algorithm or platform adapter. |
| extern_hipew | 6,096 | 6,096 | Keep external algorithm or platform adapter. |
| extern_mantaflow | 3,863,264 | 3,863,312 | Keep external algorithm or platform adapter. |
| extern_md4c | 41,840 | 41,840 | Keep external algorithm or platform adapter. |
| extern_quadriflow | 312,784 | 312,784 | Keep external algorithm or platform adapter. |
| extern_rangetree | 3,037 | 3,037 | Keep external algorithm or platform adapter. |
| extern_ufbx | 227,760 | 227,760 | Keep external algorithm or platform adapter. |
| extern_volk | 13,760 | 13,760 | Keep external algorithm or platform adapter. |
| extern_vulkan_memory_allocator | 47,568 | 47,552 | Keep external algorithm or platform adapter. |
| extern_wcwidth | 272 | 272 | Keep external algorithm or platform adapter. |
| extern_xxhash | 24,976 | 24,976 | Keep external algorithm or platform adapter. |
| fftw3 | 825,032 | 825,032 | Keep linked contribution. No verified independent removal. |
| fftw3f | 788,704 | 788,704 | Keep linked contribution. No verified independent removal. |
| fftw3f_threads | 9,696 | 9,696 | Keep linked contribution. No verified independent removal. |
| fmt | 53,411 | 53,315 | Keep linked contribution. No verified independent removal. |
| freetype2ST | 447,648 | 447,648 | Keep linked contribution. No verified independent removal. |
| hpdf | 42,304 | 42,304 | Keep linked contribution. No verified independent removal. |
| Iex | 30 | 30 | Keep linked contribution. No verified independent removal. |
| kernel32 | 30 | 30 | Keep linked contribution. No verified independent removal. |
| libjpeg | 242,640 | 242,640 | Keep linked contribution. No verified independent removal. |
| libpng | 25,280 | 25,280 | Keep linked contribution. No verified independent removal. |
| libthorvg-1 | 227,680 | 227,672 | Keep linked contribution. No verified independent removal. |
| libwebp | 117,520 | 117,520 | Keep linked contribution. No verified independent removal. |
| libz_st | 36,560 | 36,560 | Keep linked contribution. No verified independent removal. |
| manifold | 734,688 | 734,688 | Keep linked contribution. No verified independent removal. |
| MaterialXCore | 291 | 291 | Keep linked contribution. No verified independent removal. |
| Mpr | 15 | 15 | Keep linked contribution. No verified independent removal. |
| msvcprt | 27,293 | 27,293 | Keep linked contribution. No verified independent removal. |
| MSVCRT | 14,544 | 14,528 | Keep linked contribution. No verified independent removal. |
| OpenColorIO | 162 | 162 | Keep linked contribution. No verified independent removal. |
| OpenEXR | 84 | 84 | Keep linked contribution. No verified independent removal. |
| OpenImageDenoise | 197 | 197 | Keep linked contribution. No verified independent removal. |
| OpenImageIO | 18 | 18 | Keep linked contribution. No verified independent removal. |
| OpenImageIO_Util | 60 | 60 | Keep linked contribution. No verified independent removal. |
| openjp2 | 280,944 | 280,944 | Keep linked contribution. No verified independent removal. |
| openpgl | 510,206 | 510,206 | Keep linked contribution. No verified independent removal. |
| openvdb | 379 | 379 | Keep linked contribution. No verified independent removal. |
| osdCPU | 270,816 | 270,816 | Keep linked contribution. No verified independent removal. |
| osdGPU | 721 | 721 | Keep linked contribution. No verified independent removal. |
| oslcomp | 6 | 6 | Keep linked contribution. No verified independent removal. |
| oslexec | 108 | 108 | Keep linked contribution. No verified independent removal. |
| potrace | 23,680 | 23,680 | Keep linked contribution. No verified independent removal. |
| pthreadVC3 | 17,422 | 17,422 | Keep linked contribution. No verified independent removal. |
| pugixml | 15,168 | 15,168 | Keep linked contribution. No verified independent removal. |
| rubberband-static | 177,296 | 177,296 | Keep linked contribution. No verified independent removal. |
| shaderc_shared | 115 | 115 | Keep linked contribution. No verified independent removal. |
| shell32 | 18 | 18 | Keep linked contribution. No verified independent removal. |
| sndfile | 45 | 45 | Keep linked contribution. No verified independent removal. |
| swscale | 48 | 48 | Keep linked contribution. No verified independent removal. |
| tbb12 | 268 | 268 | Keep linked contribution. No verified independent removal. |
| tbbmalloc | 19 | 19 | Keep linked contribution. No verified independent removal. |
| tbbmalloc_proxy | 6 | 6 | Keep linked contribution. No verified independent removal. |
| ucrt | 494 | 494 | Keep linked contribution. No verified independent removal. |
| usd_ms | 2,112 | 2,112 | Keep linked contribution. No verified independent removal. |
| vcruntime | 144 | 144 | Keep linked contribution. No verified independent removal. |
| version | 18 | 18 | Keep linked contribution. No verified independent removal. |
| zstd_static | 383,936 | 383,936 | Keep linked contribution. No verified independent removal. |
