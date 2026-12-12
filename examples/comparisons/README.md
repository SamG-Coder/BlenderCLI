# Vehicle modeling comparisons

Two independent sessions modeled each generated reference using original geometry. One used BlenderCLI's direct CLI. The other used stock Blender 5.2.1 LTS through background Python. Both aimed for the same 1536 × 1024 camera view with 16 Cycles samples and denoising. These are visual models. The hidden surfaces are inferred from one image.

## Coupe

| Reference | BlenderCLI | Normal Blender |
|---|---|---|
| ![Photographic reference](challenge/reference.png) | ![Direct result](challenge/direct/final.png) | ![Normal result](challenge/normal/final.png) |

Open [the slider](challenge/index.html) locally. Download the [direct scene](challenge/direct/car.blend) or [normal scene](challenge/normal/car.blend). See [the original comparison](../../cli/CYCLES.md).

## How to reproduce

Use a Git LFS checkout with both Blender builds installed. Run from the root with a system Python and set STOCK_BLENDER if stock Blender is outside D:/Blender. Use NumPy and Pillow for pixel and outline measurements. The hardware comparison requires a compatible OptiX device. Substitute `challenge` for `offroad` to run the coupe.

```powershell
py -3.12 checks/challenge.py offroad
py -3.14 checks/challenge_score.py offroad
py -3.12 checks/challenge_render.py offroad
py -3.12 checks/gpu_match.py offroad
py -3.14 checks/compare_pixels.py offroad
py -3.12 checks/iterations.py offroad
```

The programs copy missing inputs from this directory into `out/<case>` and write results there. Existing working copies take priority. The saved reports here record the original experiments. Hardware, Blender version, shader caches and background load affect timing.

* `challenge.py` times reconstruction in three fresh processes per pairing after one warm-up. It also renders each native silhouette using Workbench, excluding studio geometry. The outline score uses the intersection and union of those pixels and an approximate hand-traced polygon.
* `challenge_render.py` measures timed render calls for each saved scene on the original build with CPU settings, then compares them with a new automatic CLI worker. Times exclude scene loading.
* `gpu_match.py` runs the same generator in both builds, configuring OptiX, GPU OpenImageDenoise and persistent scene data manually in stock Blender. The CLI selects them automatically. Warm medians use frames two to four.
* `iterations.py` changes the camera lens and previews three images in a live worker. It repeats the changes while rebuilding first, then checks undo and redo.
