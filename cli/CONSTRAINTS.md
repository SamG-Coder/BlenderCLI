# Shape constraints and topology

Use these operations through `shape <action> '<json>'`, in a streamed request or as functions in a Python file passed directly to BlenderCLI. They share the [existing construction and audit functions](SHAPES.md). All lengths and 3D coordinates use world space in scene units. The head example uses metres. Run these commands from the source checkout with the matching install, or point `$b` at an extracted build.

```powershell
$b = '.\install\blender.exe'
& $b shape help
& $b examples/shape_solve.py out/shape/fit
& $b open out/shape/fit/fit.blend shape section '{"name":"Sphere","axis":[1,1,1],"at":[0],"loops":true}'
```

The second command generates two analytic PNG masks, fits a sphere to them and writes an editable scene plus `fit.json`. No image is applied as a material. The last command measures an oblique section through the result.

## Choose an operation

| Goal | Command | Result |
|---|---|---|
| Join two matching open parts | `shape weld` | One new evaluated mesh and seam statistics |
| Control the transition between two surfaces | `shape blend` with `continuity` set to `G2` | A new strip matching sampled transverse curvature |
| Build, preserve or limit a wall | `shape shell`, `shape thickness` | A new tagged shell, or a measured correction on existing layers |
| Enforce dimensions, proportions or anatomy | `shape solve` | Solved landmarks and a shared deformation on the input meshes |
| Fit calibrated images | `shape match`, `shape solve` with `views` | Fitted mesh positions and an image residual |
| Allocate resolution | `shape adapt`, or `error` on `loft` and `blend` | Refined topology with an error estimate |
| Route edges around a feature | `shape flow` | A new mesh with contour edges and named vertex groups |

Topology commands work on **evaluated** meshes. They bake world transforms and modifiers into a new object while leaving inputs in the scene. Hide or remove the inputs before rendering or exporting the result. Material slots, named UV layers and vertex groups are carried across. A new object has no original modifiers, skeleton, drivers or shape keys.

Deformation commands work on editable, single-user **base** meshes in Object Mode. Stage related objects together. A failed constraint or validation leaves staged positions unpublished. `solve` and `match` check for degenerate triangles and non-adjacent triangle intersections by default. Set `strict` to true for the same checks in `fit`. Thickness rules always enable them. Declare `check_pairs` for additional cross-object checks. Use `shape gap` to inspect the evaluated result after modifiers.

The [assembly guide](ASSEMBLIES.md) covers key and normal transport, optional rest joints, measured lengths, regional examples and persistent bindings. Standalone `shape thickness` also supports key transport, preview, followers and contact rules.

## Assemble a surface

```powershell
& $b add plane Left '{}' add plane Right '{"location":[2,0,0],"shape":{"x_segments":1,"y_segments":8}}' shape weld '{"objects":["Left","Right"],"name":"Panel","tolerance":0.00001}' shape audit '{"name":"Panel","intersections":true}'
```

Only boundary edges whose **two endpoints** correspond can join. The weld splits coarse edges where a finer boundary falls within tolerance, propagates consistent winding across sources, averages matched positions and weights, then checks edge incidence and vertex fans. Use `closed:true` to require zero remaining boundary edges. A point contact, ambiguous match or unattached input fails. The operation does not trim intersecting solids. For intentional contacts elsewhere on a model, `allow_existing_contacts:true` permits and counts non-adjacent triangle contacts only between unchanged interior faces of the same input. Checks at the seam and across inputs stay active.

For a smooth transition, supply the ordered seam rows and their neighbours. The nearest guide is `before` or `after`. Each corresponding column must progress from `before2` to `before`, `start`, `end`, `after` and `after2`.

```python
from bl_shape import blend, make_mesh

def row(y, z):
    return [[0, y, z], [1, y, z]]

xyz, faces = blend(start=row(0, 0), end=row(1, 1),
                   before=row(-0.3, 0), before2=row(-0.6, 0),
                   after=row(1, 1.3), after2=row(1, 1.6),
                   continuity="G2", steps=2, error=0.001)
make_mesh("Fillet", xyz, faces)
```

In G2 mode a circle through each set of three guide points estimates a unit tangent T and curvature vector K. The quintic interpolant uses derivatives vT and v²K at each end, with v equal to chord length times `tension`. Straight guides give zero curvature. This controls transverse curves at the rails. It cannot certify a whole surface network or arbitrary mixed derivatives. Use `shape weld` separately to attach the strip. The default G1 mode retains the original cubic and single-guide API. `error` bisects parameter intervals where quarter, middle or three-quarter samples depart from linear interpolation beyond the requested distance.

## Preserve thickness

```powershell
& $b add plane Panel '{"shape":{"x_segments":10,"y_segments":10}}' shape shell '{"source":"Panel","thickness":0.1}' shape fit '{"objects":["Shell"],"source":[[0,0,0.1]],"target":[[0,0,-0.03]],"radius":1.2,"thickness":[{"shell":"Shell","minimum":0.095,"maximum":0.12}]}' shape audit '{"name":"Shell","intersections":true}'
```

`shell` offsets toward the interior and tags its two sides in the integer point attribute `bl_shape_side`. The default offset tolerance is 2% with a floor of 1e-7. Sharp or concave inputs can fail. The wall check measures signed distance at every moving vertex and triangle centroid. It uses local projections on free vertices and rejects crossing triangles.

When a rule specifies a `minimum` above tolerance, the solver also checks distances between triangle features. It adds barycentric samples at close edge or face interiors and repeats projection until the checks pass or the iteration budget runs out. The report counts these as `clearance_samples_added`. Maximum and preserved distances remain sampled. Check the evaluated result again after modifiers, key changes or posing.

For separate layers pass a rule such as `{"base":"Skin","surface":"Shirt","minimum":0.003,"maximum":0.015,"side":1}`. A positive side follows base normals. Use -1 for the opposite side. Replace the bounds with `"preserve":true` for the initial distance of each sample. The default projection tolerance is 1e-5 with 40 iterations. Each moving layer has one rule. Chains run from inside to outside and cycles fail. A base outside `objects` stays fixed.

- During `fit`, `solve`, `match`, `resize`, `morph`, `relax` or `folds`, provide the list as `thickness`. The final result must still satisfy the edit's limits.
- To correct a layer by itself, use `shape thickness '{"objects":["Shirt"],"rules":[{"base":"Skin","surface":"Shirt","minimum":0.003}]}'`.

## Constrain anatomy or mechanical dimensions

```python
from bl_shape.constraints import solve_points

positions, report = solve_points(
    {"root":[0,0,0], "middle":[1,0,0], "tip":[2,0,0]},
    pins=["root"], targets={"tip":[1.6,0,0]},
    chains=[{"points":["root","middle","tip"], "pole":[0,0,1],
             "minimum_angle":90, "maximum_angle":120}])
print(report["landmarks"]["middle"])  # [0.8, 0, 0.6] within rounding
```

`solve_points` requires only NumPy. `shape solve` also accepts `objects`, `radius` and `landmarks` to apply the result through the same compact field as `shape fit`. A landmark is a world point or a base-mesh reference like `{"object":"Panel","vertex":60}`. Pin a name at its original point with `pins`, or fix an explicit new position with `targets`. A chain preserves successive segment lengths. A two-link chain can take a world-space pole to select a bend side. Its included joint angle is 180 degrees when straight.

Each entry in `constraints` has a `kind`, ordered `points` names and optional positive `weight`. Use a target `value`, an interval with `minimum` and/or `maximum`, or omit these fields to preserve the rest measurement. Planes and reflections instead take a normal and optional offset.

| Kind | Measurement |
|---|---|
| `distance` | Length between two points |
| `angle` | Degrees at the middle of three points |
| `ratio` | Distance from point 1 to 2 divided by that from 3 to 4 |
| `perimeter` | Length of a closed polygon through at least three landmarks |
| `plane` | One point constrained by unit normal n and n·p = offset |
| `symmetry` | Two points reflected across that plane |

```powershell
& $b human head shape solve '{"objects":["Head","Head.Eye.L","Head.Eye.R"],"landmarks":{"left":[0.032,-0.08,0],"right":[-0.032,-0.08,0]},"targets":{"left":[0.034,-0.08,0]},"constraints":[{"kind":"symmetry","points":["left","right"],"normal":[1,0,0]}],"radius":0.055}' shape gap '{"source":"Head","target":"Head.Eye.L"}'
```

The solver minimizes local measurement residuals with damped Gauss–Newton steps after eliminating pins. Angle, ratio and image residuals are scaled into length units. `max_error` is the largest weighted residual component, with default `tolerance` 1e-5 and 60 iterations. A requested tolerance may be impossible. The 512-landmark limit is for the small dense system, independent of the mesh vertex count.

To link related measurements automatically, supply `prior={"samples":[example_a,example_b,...],"noise":0.03}` in Python. Each example is a dictionary of all the same named positions in the same pose, coordinate frame and units. The solver estimates regularized covariance C. For a fixed displacement on observed coordinates o it initializes free coordinates f by solving Δx_f = C_fo C_oo⁻¹ Δx_o. The conditional covariance also scales subsequent free updates. The prior supports 2–2048 examples and up to 128 landmarks. Results depend on those examples and the chosen constraints. No population model or anatomy dataset ships with the command.

## Fit one view at known depth

See [reference fitting](MODELLING.md#fit-measurements-from-a-reference) for source pixels, weighted vertices, group centres, fractional constraints and the measured `tolerance_px` check.

Use `shape solve` with `lock_depth=true` and one calibrated view when the starting mesh supplies reliable depth. Each observed landmark stays on its initial constant-depth plane within solver tolerance. The field moves neighbouring vertices smoothly. Unseen regions still depend on the starting geometry.

~~~powershell
$view = '{"objects":["Sheet"],"landmarks":{"centre":{"object":"Sheet","vertex":60}},"radius":0.8,"lock_depth":true,"views":[{"matrix":[[0.5,0,0,0.5],[0,-0.5,0,0.5],[0,0,0,1]],"size":[800,400],"pixels":{"centre":[420,200]}}],"preview":true}'
& $b add plane Sheet '{"shape":{"x_segments":10,"y_segments":10}}' shape solve $view
~~~

Use `pixels` with `size=[width,height]` and a top-left origin, or `points` with normalized coordinates. With `size`, the solver derives the camera aspect and returns `max_image_error_px` at the solved landmarks. The solver tolerance remains in scene units. Check the rendered view separately. Leave `lock_depth` off for multi-view reconstruction.

## Calibrate perspective views

`shape calibrate` fits one pinhole camera per view from shared 3D landmarks. Use a consistent world frame and pixels measured from the top left. You can supply literal world coordinates, `{"object":"Pivot"}` for an evaluated origin, or [base mesh anchors](MODELLING.md#fit-measurements-from-a-reference) with known indices, weights or groups.

~~~python
import bl_shape as s

example = s.SHAPES["calibrate"]
fit = s.calibrate(**example, cameras=["ViewA", "ViewB"], tolerance_px=.5)
for view, report in zip(fit["views"], fit["reports"]):
    print(view["matrix"], report["focal_px"], report["errors_px"])
~~~

- Each of 1–32 views needs `size=[width,height]` and `pixels={name:[x,y], ...}`. Different cameras can see different subsets. Use at least six non-coplanar points spread over the image and in depth for automatic initialization. The model assumes square pixels, zero skew and no lens distortion. The principal point defaults to the image centre. Set `principal=[cx,cy]` for a shifted crop.
- A view's `focal_px` fixes the focal length. If it is unknown, the fit estimates it. For a near-planar set or a poor initial fit, pass `initial={"eye":[0,0,-5],"target":[0,0,0],"up":[0,-1,0],"focal_px":600}`. The focal length **inside** `initial` seeds a free lens. A seeded solve needs at least four points. Fix the lens if depth and focal length are ambiguous.
- `robust_px` sets the pixel scale of a Cauchy loss. Inspect `beyond_robust_scale` and all per-point errors. `tolerance_px` here limits unweighted radial RMS per camera. Supply `check_pixels` with separate named observations to measure points withheld from the fit. Inspect `check_errors_px` independently. High errors can indicate misplaced points, an inconsistent model or incompatible images.
- The normalized projection matrices work without creating scene objects. Optional `cameras` creates one Blender camera per view after the fits pass. Use the corresponding resolution and square pixels when rendering. The active camera and render settings stay unchanged.

## Fit multiple images

Use two or more independently oriented views. Each view takes a Blender `camera` name, an orthographic `frame` or a 3 × 4 `matrix`. For homogeneous image coordinates (a,b,w) = P[x,y,z,1]ᵀ, the normalized point is (a/w,b/w) with positive w and top-left origin. The front and side matrices in [the example](../examples/shape_solve.py) cover four scene units horizontally and vertically.

- `match` accepts a local `image` per view. Use foreground alpha or `"channel":"luma"` with a threshold in (0,1), default 0.5. Alternatively pass `size:[width,height]` and normalized `contour` points. A mask uses 24 rows by default. An explicit contour uses just its envelope unless `profile_rows` is positive, in which case the contour must be ordered around the boundary.
- For each view, projected support in 64 directions measures the outer outline. Scanlines also compare the left and right intersections at corresponding fractions of image foreground height. This catches inward curves. Holes, occluded details and gaps between disjoint pieces can be invisible to this metric.
- The solver distributes 32 field centres by farthest-point sampling and adjusts their coefficients by regularized least squares with a line search. Options include `controls`, `directions`, `radius`, `regularization`, world-space `pins`, `iterations` and `tolerance` in combined RMS pixels. The result includes the maximum error and RMS for each view. A sampled determinant at or below 0.01 rejects a candidate.
- Add `landmarks={"ridge":{"object":"Panel","vertex":40}}` to `match` and `pixels={"ridge":[520,500]}` to each view where the point is observed. Use a vertex, weighted vertices, a vertex group or a starting surface hit. Supply either a contour or a mask for every view. A supplied `size` must agree with the mask.
- `landmark_weight` scales the squared contribution of the named observations relative to the outline (default 1). `tolerance` still limits combined unweighted RMS. Set `tolerance_px` for a separate maximum radial error on **each** landmark. Inspect `reprojection` and `measured_max_error_px` on the staged mesh after thickness constraints, including on a preview.
- For landmarks without silhouettes use `solve`. Its `points` map holds normalized coordinates and `pixels` holds pixel coordinates. Identify correspondences and any inferred depths explicitly. The tools cannot segment an unlabelled photograph or recover hidden structures.

## Refine and inspect topology

```powershell
& $b add sphere Ball '{"shape":{"u_segments":24,"v_segments":12}}' shape adapt '{"source":"Ball","error":0.005,"passes":3,"budget":50000}' shape audit '{"name":"Refined"}'
& $b human head shape flow '{"source":"Head","group":"Orbit.L","ridge":true,"offsets":[0.0012,0.0024]}' shape audit '{"name":"Flow","intersections":true}'
```

`adapt` estimates sagitta as L tan(θ/4)/2 for chord length L and the larger of endpoint normal variation and edge dihedral θ. An optional `max_length` also triggers subdivision. Opposite-edge propagation keeps regular quad strips connected when `quads` is true. By default refinement leaves the existing surface in place. `smooth` in [0,1] allows Blender to move new samples. Check `remaining_edges` and `converged` after the pass limit. Exceeding the vertex budget fails without creating the output. Refinement cannot recover missing sculpted detail.

`flow` follows mesh distances from one feature or a set of features. Choose one of `group`, `seeds` in world space, evaluated vertex indices in `vertices` or a minimum dihedral in degrees in `crease`. Without these it starts at the strongest local dihedral variation. It propagates distances along edges and virtual quad diagonals, cuts the requested increasing `offsets` and connects the crossings. Each result has a vertex group, length, component count and closure flag. A cut sufficiently close to a vertex reuses it to avoid thin triangles. The `max_snap` field records the largest such offset adjustment. Use `closed:false` for contours allowed to end on open boundaries. Ambiguous branches fail. The output can contain triangles and n-gons at transitions. This is a local edge-routing operation.

For a group that includes a feature and its surrounding transition, set `ridge:true`. Starting at the longest simple group boundary, BlenderCLI follows nested quad strips and chooses the ring with the largest length-weighted mean dihedral angle. Offsets run outwards from that ring. This mode needs a separating ring and a region with regular strips. The returned `ridge` records its depth, edge count and mean angle. Omit this option to offset the entire selected area.

`section` takes an X, Y or Z axis or an arbitrary 3D normal. Values in `at` are offsets from the origin along the normalized direction. With `loops:true` it also traces closed contours by mesh edge identity. Each loop has an area, perimeter, centre, spans and RMS errors of Fourier reconstructions with 1, 4 and 8 harmonics at 256 equally spaced arclength samples. The first harmonic traces an ellipse. The errors can guide a decision to add more stations or local feature loops. Open and branched cuts are counted separately in `unresolved_components`.
