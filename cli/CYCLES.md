# Cycles on the RTX 5080

## Why the original render took nearly a second

The previous comparison used an 8-sample 720 × 450 still of out/coupe.blend. Its settings selected CPU path tracing, CPU OpenImageDenoise and no persistent render data. Cycles' own scheduler log on the Ryzen 7 9800X3D showed 406 ms of sampling and 366 ms of denoising on the second CPU frame. The OptiX trace with persistent data logged 37.7 ms of total Cycles time on the second frame including 10.1 ms of denoising. These engine timings exclude final output and other Blender overhead. Raw traces are in out/cycles/cpu_debug.log and optix_debug.log.

Six consecutive renders per setting, first excluded from the median. Each timed operation is a full Blender render call, excluding application startup. Rows without output isolate work preceding image encoding. Differences between separate runs are estimates.

| Render device | Denoiser | Reuse scene | Output | Warm median (ms) |
|---|---|---|---|---:|
| CPU | OIDN on CPU | No | PNG | 862.2 |
| CPU | OIDN on CPU | No | None | 839.4 |
| CPU | Off | No | None | 398.2 |
| CPU | OIDN on CPU | Yes | PNG | 717.4 |
| OptiX | OIDN on CPU | No | PNG | 742.3 |
| OptiX | OIDN on GPU | No | PNG | 397.2 |
| OptiX | OIDN on GPU | Yes | PNG | 58.3 |
| OptiX | OIDN on GPU | Yes | None | 36.1 |
| OptiX | Off | Yes | None | 22.3 |
| OptiX | OIDN on GPU | Yes | Uncompressed PNG | 46.7 |
| OptiX | OptiX | Yes | Uncompressed PNG | 40.1 |

The default keeps the authored denoising algorithm and PNG compression. Uncompressed PNG tripled the file size. OptiX denoising changed RGB values more than running the original denoiser on the GPU. GPU OIDN differed from the CPU image by about 0.05 per channel on average on the 0–255 scale. The images are not bit-identical.

A separate client measured complete commands in a persistent process, including writing PNGs. It changed the camera lens from 62 mm to 69 mm in 1 mm steps and saved separate images. In the initial explicit OptiX comparison, the first rendering command took 555.7 ms. The seven changed renders had median latency 59.2 ms versus 868.9 ms on CPU. GPU startup and resource preparation make the first image slower. The new automatic policy uses the same settings on this machine.

To repeat with the current build, first create out/coupe.blend from examples/car.py. Run these commands from the checkout.

```powershell
.\install\blender.exe open out/coupe.blend cycles scene run checks/cycles_profile.py
py -3.12 checks/cycles_worker.py
```

The profile script requires OptiX and explicitly controls the device. The worker script compares saved settings, automatic selection and pinned OptiX. Raw results are written under out/cycles.


## Independent modeling challenge

Two independent sessions received the same generated reference image. The direct session used the BlenderCLR fork of Blender 5.4 Alpha. The other used stock Blender 5.2.1 LTS in background mode with Python. Both sessions used 1536 × 1024 Cycles CPU, 16 samples and denoising for their final images. Neither used MCP. Open [the comparison viewer](../examples/comparisons/challenge/index.html) locally.

| Measure | Direct CLI session | Normal Blender session |
|---|---:|---:|
| Session time to final image | 9m 11s | 8m 32s |
| Drafts plus full renders | 4 + 2 | 6 + 2 |
| Scene objects | 906 | 436 |
| Evaluated meshes | 575 | 188 |
| Mesh vertices | 406,637 | 235,677 |
| Mesh faces | 367,193 | 223,313 |
| Approximate projected outline overlap | 91.9% | 94.6% |
| Visual reference match, subjective | 8.5/10 | 8.5/10 |

The direct session matched the dark teal paint, roof and tinted glass well. Its hood stripe narrows too much and the front wheel opening is too tall. The stock session matched the silhouette and continuous stripe better, with brighter roof reflections and a more angular front corner. Both simplified the unseen rear and underside. Both scenes passed mesh checks. The outline measure is intersection over union of a hand-traced reference polygon and a Workbench alpha silhouette with studio geometry excluded. It includes camera framing and is approximate. A single pair of sessions cannot establish a general modeling quality advantage.

### Same code in both builds

Three timed launches per pairing after one warm-up, alternating order. Build is script execution through view-layer update. Lifetime is the entire process including startup and shutdown. The scripts differ in mesh complexity and reset behavior. Compare each row across applications.

| Script | Stock build (ms) | CLI build (ms) | Stock lifetime (ms) | CLI lifetime (ms) |
|---|---:|---:|---:|---:|
| Normal session | 824 | 797 | 1,280 | 1,134 |
| Direct session | 1,291 | 1,333 | 1,762 | 1,693 |

The direct session script spent much of its time repeatedly evaluating body curves. A separate optimized.py memoizes repeated scalar profiles, skips zero deformations and avoids assigning flat shading before smooth shading. Over five new paired trials median script time fell from 1,342 to 749 ms. The optimized and original CPU images had identical decoded RGB pixels, and the same evaluated mesh counts. These changes are separate from the original competition.

### Automatic render settings on the finished scenes

For each saved scene the baseline is one timed CPU render in its originating application. The other measurements use a fresh BlenderCLR JSONL worker opening that same scene, then rendering four PNGs with no device command. The warm figure is the median of renders two to four. Render timings exclude launching Blender and opening the file. The stock scene comparison also spans Blender versions.

| Saved scene | CPU | First auto GPU | Warm auto GPU | Mean absolute RGB difference out of 255 |
|---|---:|---:|---:|---:|
| Direct | 9.295 s | 1.182 s | 0.402 s | 0.143 |
| Normal | 9.234 s | 1.020 s | 0.351 s | 0.098 |

The same CPU renders repeated with identical pixels. The GPU advantage primarily reflects device selection and data reuse. Stock Blender can also use GPU rendering when configured. No general rendering advantage over hardware-matched stock Blender was established.

Run checks/challenge.py, checks/challenge_score.py and checks/challenge_render.py from the root to reproduce these comparisons with the local out/challenge assets. The scripts copy the example inputs to out/challenge if needed. The score script requires NumPy and Pillow. Source images, both .blend files, the two model scripts, the additional optimized script and raw timings are under out/challenge.
