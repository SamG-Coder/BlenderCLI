# Editing assemblies

Use these tools when an edit to one mesh must also update its shape keys, an attachment, a rig or a lower-detail mesh. All coordinates and lengths are in world-space scene units. Work in Object Mode on editable single-user base meshes. Save a separate copy before changing a production rig.

## Try it on an original example

The [sleeve example](../examples/assembly.py) builds two aligned examples, fits a third sleeve to a measured circumference, then changes a second measurement. A separate trim band follows the surface. The lower-detail mesh is hidden for viewing. Both remain editable in the saved file. The example writes its measurements and error report to `assembly.json`.

~~~powershell
$b = '.\install\blender.exe'
& $b examples/assembly.py out/assembly
& $b open out/assembly/assembly.blend validate shape tape '{"name":"Sleeve","label":"middle"}'
& $b open out/assembly/assembly.blend shape resize '{"name":"Sleeve","targets":{"middle":6.8,"lower":5.32},"radius":0.8,"followers":["Band","Sleeve.Low"],"check_pairs":[["Sleeve","Band"]],"preview":true}'
~~~

After reviewing the preview, repeat the command without `"preview":true` and append `save out/assembly/edited.blend`. Verify the saved file with `shape tape` and `shape gap`. Each new process needs the file opened again. In a stream, objects stay in memory between requests.

## Choose how to drive an edit

| Goal | Operation | Inputs |
|---|---|---|
| Move known points together | `fit` | Original and target positions, radius, optional fixed positions and rigid core |
| Maintain relationships between landmarks | `solve` | Named landmarks and [constraints](CONSTRAINTS.md) |
| Fit calibrated projections | `match` | Views, observations and error tolerance |
| Set an actual path length or circumference | `tape`, then `resize` | Named measurements and desired lengths |
| Fit a shape family or blend patches | `morph` | Corresponding examples, explicit modes or regional transforms |
| Attach a separate mesh | `bind`, then `transfer` | Source mesh and follower |
| Reduce triangle count while protecting a join | `lod` | Source, new mesh name and desired triangle ratio |

These operations share the `shape` command, its stream interface and Python functions under `bl_shape`. They require no character package, external service or training data. Statistical fitting uses meshes you provide.

## Move several parts together

For a local insert, choose a core that contains the part and a larger support radius that reaches the surrounding material. Apply the same field to both. For example, this Python call assumes the named objects already exist in the scene.

~~~python
import bl_shape

options = dict(
    objects=["Insert", "Surround"],
    source=[[0, 0, 0]],
    target=[[0.002, 0, 0]],
    radius=0.040,
    core_radius=0.020,
    check_pairs=[["Insert", "Surround"]],
    strict=True,
)
report = bl_shape.fit(**options, preview=True)
~~~

With zero core radius the displacement is a sum of compact Wendland functions. For a centre at distance `d`, let `r = d / radius`. The weight is `max(1 − r, 0)⁴ (1 + 4r)`. Solve the interpolation system once for the coefficient vectors. With a positive core radius, every point inside the core gets exactly the handle translation. Cores, including pins and mirrored copies, must be disjoint. The outer falloffs may overlap.

In the transition set `t = (d − core_radius) / (radius − core_radius)` and `s(t) = t³ (10 − 15t + 6t²)`. Each weight is the odds `s(1 − t) / s(t)` divided by one plus the sum of all active odds. The remaining weight retains the original position. The value and first two derivatives match at either end. This is a rigid translation inside each core. Rotating an individual region is available through `morph`.

The [native field](../source/blender/blenlib/BLI_math_radial_field.hh) evaluates positions and analytic spatial derivatives. The [Python binding](../source/blender/python/mathutils/mathutils_geometry.cc) exposes `mathutils.geometry.radial_field` on contiguous native float64 arrays of shape `(N, 3)`. Prefer `bl_shape.LandmarkField` for validation, interpolation and a NumPy fallback outside Blender. Its `jacobian(xyz)` returns one matrix per sample, with outputs in rows and inputs in columns. The field checks determinants at centres, slope samples and affected mesh vertices. Folds between samples remain possible.

## Measure and resize

~~~python
bl_shape.tape("Part", "section", axis=[0, 0, 1], at=0.12, near=[0.2, 0, 0.12], recut=True)
bl_shape.tape("Part", "span", path=[8, 19, 27], closed=False)
before = bl_shape.tape("Part", "span")
result = bl_shape.resize(
    "Part", {"section": 0.42, "span": 0.13}, radius=0.15,
    controls=16, pins=[[0, 0, 0]], tolerance=1e-5, preview=True,
)
~~~

- A path is an ordered list of base-mesh vertex indices or world points projected to source triangles. Segments join the samples directly. Add points to capture bends. The path closes by default.
- A plane has normalized axis `n` and offset `at` in `n · x = at`. Use X, Y, Z or a vector. By default the largest closed section is selected. Supply `near` to choose the closest loop centre instead. Open or branched components cannot define a circumference.
- By default the material points follow the original triangles. With `recut=true` the tool slices the edited surface again in the fixed world plane, using the original centre or `near` as a guide. Check the selected loop after large motions, especially when several limbs intersect the same plane.
- Define a label once and read it by name. Use `replace=true` to redefine it. Stored paths and bindings survive saving and reopening a Blender file. A changed polygon or vertex layout requires a new binding.

`resize` places `controls` handles along each path at equal arclength, with 12 by default. The residual uses all sampled segments. For a sliding plane intersection on edge `e`, the point derivative includes the projection `I − e nᵀ / (n · e)`. The solver projects out fixed positions, solves a least-norm update and reduces the step if the error grows or sampled geometry folds. All targets share a field. Include additional meshes in `objects` for the same deformation. Use 3–128 controls per tape and at most 512 total controls and pins.

The default iteration limit is 15. The final check uses Blender's stored precision and fresh triangulation for planar sections. An infeasible target or a residual above `tolerance` (default `1e-5`) aborts the edit.

## Fit regional shapes

~~~python
report = bl_shape.morph(
    "Part",
    regions=[
        {"group": "Front", "examples": ["VariantA", "VariantB", "VariantC"], "components": 2},
        {"group": "Side", "modes": ["Wider"], "coefficients": [0.25]},
    ],
    landmarks=[{"vertex": 8, "target": [0.21, 0, 0.12], "weight": 2}],
    targets={"section": 0.42},
    overlap=0.01, tolerance=0.001, preview=True,
)
~~~

Supply aligned meshes in a common world frame, with corresponding vertex and polygon indices. Matching topology alone cannot establish anatomical or semantic correspondence. Each region can cover the whole mesh or use a vertex `group` and a positive `weight`.

- `examples` uses at least two corresponding shapes. The [array solver](../scripts/modules/bl_shape/regions.py) diagonalizes the centred sample Gram matrix. It keeps up to `components` independent axes. One coefficient unit is one sample standard deviation. A collection with no variation in the region is rejected.
- `modes` uses each mesh's difference from the current neutral mesh as a column. One coefficient unit selects the full displacement for that column. Use either examples or modes in a region. A region with neither can still apply a fixed transform.
- `residual` accepts two corresponding mesh names, for example `["Smooth", "Detailed"]`. The difference from the first to the second is added to the region before its transform. This retains a fixed detail independently of the fitted coefficients.
- `scale` is a positive scalar. `rotation` uses XYZ Euler radians. `pivot` defaults to the weighted centre of the neutral region. `translation` is applied last. These are supplied transforms. The solver estimates the coefficients.
- Weights above a combined value of one are normalized per vertex. Below one the neutral mesh supplies the missing contribution. A vertex with no influence stays fixed.

For each region the prediction is a mean plus the mode matrix times its coefficient vector, followed by the optional transform. The fit minimizes squared landmark and length residuals. Landmark weights multiply the residual before squaring. `regularization` penalizes changes from the supplied coefficients, defaulting to `1e-10`. `overlap` penalizes the weighted squared distances between regional predictions and the blended surface. It defaults to zero. The solver performs up to 20 Gauss–Newton steps with a line search.

Check `coefficients`, `max_error`, `lengths` and `overlap_energy`. Supply `tolerance` to reject a fit that misses any unweighted length or position goal. Omitting it accepts a least-squares approximation. The model is limited to 128 regions, 256 total modes and 32 million scalar entries in its combined basis and mean. Reuse an unchanged neutral mesh for repeatable independent edits. A single example cannot define a population model.

## Attachments and detail levels

~~~python
bl_shape.bind("Part", "Trim", max_distance=0.01, pins=[[0, 8]])
bl_shape.lod("Part", "Part.Low", ratio=0.25)
bl_shape.transfer(["Trim", "Part.Low"], check_pairs=[["Part", "Trim"]])
~~~

`bind` records a source object reference, triangle indices, barycentric coordinates and tangent-frame offsets on the follower. It leaves coordinates unchanged. A pin is a pair of follower and source vertex indices. It snaps to the source vertex on transfer. `max_distance` limits the initial distance including pins. Use `replace=true` to overwrite a binding.

`lod` runs Blender's quadric collapse on a temporary copy of the base mesh. The result is a separate, bound object. By default every open boundary vertex must survive in place and every boundary edge must still connect the same vertices. An ambiguous or changed seam fails the operation. Use `lock_boundary=false` only when a boundary may move. Inspect the returned `achieved_ratio` because locked vertices can limit simplification. Matching upper and lower seams must already be aligned. Check both directions after editing. The operation does not create a complete lower-resolution animation rig.

Pass all required bound dependants in `followers` to include them in the same edit. Alternatively call `transfer` after changing the base mesh in another tool. The dependency graph orders the listed meshes, including chains. Cycles and direct edits to the same follower are rejected. Bindings update on an explicit operation. There is no background handler or per-frame update.

## Check the evaluated assembly

`inspect` includes scene-wide `bounds` and per-object world bounds. Use `shape bounds` to restrict `objects` or add `size_limits`. Each X, Y or Z interval is inclusive. The report names the low and high object on each axis. `details=true` adds each object's world bounds and its dimensions along scaled local axes. Empty geometry is reported separately.

The measurements use evaluated mesh vertices, tessellated curves, surfaces and text, and transformed hair control points. Set `strand_radius=true` to include the ellipsoids formed by transforming each point's radius. Missing radius attributes contribute zero. These are geometric measurements of scene objects. Renderer hair interpolation, shader displacement and unrealized instances can give different extents.

~~~powershell
& $b add cube Body '{}' shape bounds '{"size_limits":{"Z":[1.95,2.05]}}' shape silhouette '{"rows":[0.25,{"at":0.5,"label":"middle","width":1},0.75]}'
& $b add cube Body '{}' add cube Cover '{"location":[1,-3,0]}' shape visibility '{"name":"Body","occluders":["Cover"]}'
~~~

- `shape silhouette` measures each row from the top of the selected geometry (0) to the bottom (1). Width is divided by projected height. A positive `delta` means wider than the reference. The report names the objects defining each edge. Empty rows give a null width. Use `half_band=0.004` to include the outline within 0.4% of the height on either side of a row.
- To compare with a mask, pass `image` and rows without target widths. Use `channel="alpha"` or `"luma"` and a `threshold` between zero and one. The mask supplies the image size. Only the outer envelope is measured. Hair uses straight segments between control points.
- `shape visibility` samples rays across a target surface's projected box. It reports the visible fraction of samples hitting the target, the visible centre and first blockers. The example covers half the target. Use `resolution=[128,128]` for smaller features. Only named occluders count. Surfaces are opaque, including glass. Materials, lights, hair strands and camera clipping distances are ignored.
- Both tools default to a front view along +Y with Z up. For a calibrated view pass `"view":{"camera":"Lens","size":[1600,1200]}`. Omit `size` with a mask. A normalized 3 by 4 projection `matrix` can replace `camera`. Pixel coordinates start at the upper left. Visibility samples the part inside the frame. The silhouette includes off-frame geometry. Match viewpoint and pose before interpreting a difference.

### Surface checks

Before delivery use `shape audit '{"full":true}'` for all scene meshes, self-intersections and all mesh pairs. This mode rejects a restricted `name` or `objects` list. Read `coverage.checked_meshes`, `coverage.scene_meshes`, `coverage.omitted_examples` and `self_intersections_checked` alongside `result.ok`. A scoped audit can pass while other objects contain defects. Include `curves=true` to check tessellated curve, surface and text geometry. Hair strands contribute to bounds only.

`shape audit` with `name` returns a single mesh or tessellated surface report. Omit `name` for the assembly report. Supply `objects` to limit the scope, or omit it to measure all supported scene objects. The assembly report accepts the same `size_limits` and `strand_radius` options as bounds.

~~~python
from bl_shape.audit import audit

report = audit(
    objects=["Housing", "Lip", "Insert"],
    intersections=True,
    check_pairs=[
        {"pair": ["Housing", "Lip"], "mode": "join"},
        {"pair": ["Lip", "Insert"], "minimum": 0.002},
    ],
)
if not report["ok"]:
    print(report["bounds"], report["issues"], report["contacts"])
~~~

Check the inner `result.ok` in CLI responses. A completed audit can report defects even when the command itself succeeded. Mesh diagnostics include degenerate faces, loose geometry, winding and non-manifold edges. Open boundaries can be intentional. Use `details=true` for per-surface reports. Add `curves=true` to diagnose tessellated curves, text and surfaces alongside meshes. Named pair checks always use the specified surfaces. Hair contributes to bounds only.

`intersections=true` checks non-adjacent triangles **within** each surface. Use `check_pairs` for crossings **between** surfaces. Each pair is unordered. Reversed duplicates run once and contradictory rules fail. `all_pairs=true` adds a clear rule for every remaining pair among checked surfaces. This can be expensive. Clear pairs are omitted from the all-pairs output unless `details=true`.

| Rule | Acceptance condition |
| --- | --- |
| `["A","B"]` or `{"pair":["A","B"],"mode":"clear"}` | No detected triangle crossings. Add a positive `minimum` to require clearance in world units. |
| `{"pair":["A","B"],"mode":"join"}` | At least one detected triangle crossing. This checks an intentional overlap and leaves topology alone. |
| `{"pair":["A","B"],"mode":"allow"}` | Report crossings and accept either result. |

Use `{"within":["A","B","C"],"mode":"allow"}` for every pair in one group or `{"between":[["A","B"],["C","D"]],"minimum":0.002}` to check all four interfaces between two groups. The same rules work on staged edits. Only allow overlaps you have verified as intentional. The summary counts `accepted_overlaps` and `undeclared_overlaps` separately. Explicit clearance and join rules are checked even for disjoint bounding boxes. `pairs_checked` includes pairs proven clear by bounds.

A crossing report gives triangle indices and a world-space example. A clearance failure gives two closest feature points on a violating pair. The distance is an example below the threshold. Use `shape gap` for vertex-to-surface statistics. These tests check surfaces and cannot establish solid containment, a watertight join or exact coplanar contact. Recheck evaluated geometry after pose or modifier changes.

Use `group_by="collection"`, `group_by="parent"` or a mapping such as `{"Left":["A","B"],"Right":["C"]}` with `full`, `all_pairs` or explicit `check_pairs`. Each entry in `contact_groups` summarizes an interface with counts of failed, accepted and undeclared contacts plus up to three example pairs. Missing labels are null. The full pair results remain available in `contacts`. Grouping leaves every clearance rule in force.

## Check moving parts

Run `shape guide '{"topic":"motion"}'` for a complete slider example. For an existing hinge use the pivot's local axis and angles in degrees relative to the current pose.

~~~python
import bl_shape as s

report = s.sweep(pivot="Hinge", axis=[0, 0, 1],
                 angles=list(range(0, 91, 5)), minimum=.002)
print(report["samples"], report["contacts"])
if not report["ok"]:
    raise ValueError("Review collisions before publishing the assembly")
~~~

With a named pivot, its geometric descendants and the pivot itself if geometric move together. Supply `moving` to choose specific objects. For a world-space rotation, pass a pivot point and an explicit moving list. For a translation use `distances` in scene units in place of `angles`. Without a named pivot the axis is in world space. `obstacles` defaults to the remaining scene surfaces.

The check reads evaluated faces once, transforms copies rigidly and leaves the frame and object matrices unchanged. It tests each moving surface against the stationary set. It skips internal pairs within either set. Read `failures` for the full count across samples. `max_reports` caps only the detailed `contacts` (default 32). Check `truncated` and refine around small gaps. Up to 4,096 samples are supported. A pass covers the supplied poses only. It cannot rule out contact between samples, internal containment or collisions caused by changing a deforming rig.

## Curves and local folds

Bind an existing 3D POLY or NURBS curve to a mesh with `shape bind`. Control points are numbered consecutively in spline order. Each spline keeps its rational weights, tilt and radius. Use single-user curve data without shape keys. A binding follows the source's base triangles. Include the curve in `followers` when editing or call `shape transfer` afterwards. Rebind after changing topology.

The following example constructs an editable dashed curve, bends its supporting sheet and checks the clearance.

~~~powershell
$b = '.\install\blender.exe'
$trace = '{"source":"Sheet","name":"Trim","points":[[-0.7,0,0],[0.7,0,0]],"spacing":0.025,"radius":0.003,"offset":0.01,"dash":[0.06,0.04]}'
$bend = '{"name":"Sheet","guides":[{"start":[0,-0.6,0],"end":[0,0.6,0],"kind":"compression","width":0.35,"height":0.03}],"max_slope":0.4,"followers":["Trim"]}'
$checks = '{"objects":["Sheet","Trim"],"intersections":true,"check_pairs":[{"pair":["Sheet","Trim"],"minimum":0.001}]}'
& $b add plane Sheet '{"shape":{"x_segments":48,"y_segments":48}}' shape trace $trace shape folds $bend shape audit $checks
~~~

`shape trace` samples a world-space polyline at a maximum `spacing` along the guide, preserving its corners. It projects the samples to the nearest base triangles and stores the binding. `radius` controls the bevel. Signed `offset` follows the oriented triangle normal. Use `max_distance` to reject a distant projection. On tightly folded or multi-layer geometry, check which side the nearest triangles belong to.

Use `inset` to trim both ends of an open path or `closed=true` to close a guide without repeating its first point. The default is continuous. `dash=[length,gap]` centres complete dashes in the available length. Spacing applies before projection. Check the evaluated curve after large bends.

`shape folds` takes world-space guides, each with `start`, `end`, support radius `width` and signed `height`. The default `drape` gives one broad rise or depression. `compression` adds a trough on both sides of the crest. The effect tapers to zero at the ends and support boundary. A vertex `group` can restrict the effect to one side of a thin object. Use enough vertices across each guide to resolve its profile.

The combined displacement follows area-weighted vertex normals. `max_slope` (default 0.6) limits the change in displacement divided by the original triangle edge length. The report includes the applied `scale`, affected vertices and measured `peak_slope`. This is a static shape edit. Use `preview=true` to check the effect before writing it.

### Folds from a rest mesh

Use `strain` with or without guides. The rest mesh must have corresponding vertices and polygons. In this example the working sheet is shorter than the reference along X.

~~~powershell
$sheet = '{"shape":{"x_segments":32,"y_segments":16}}'
$fold = '{"name":"Sheet","strain":{"rest":"Rest","direction":[1,0,0],"wavelength":0.4},"max_slope":0.35,"preview":true}'
& $b add plane Rest $sheet add plane Sheet $sheet edit Sheet '{"scale":[0.92,1,1]}' shape folds $fold
~~~

The solver compares tangent lengths on corresponding triangles. For slack `s = rest_length / current_length - 1`, a small-slope sinusoid estimates amplitude as `wavelength * sqrt(s) / pi`. Transverse stretch damps the wave. Adjust `strength`, `tension`, world-space `origin` and `phase` in radians inside `strain`. Resolve each wavelength with at least four projected edge intervals. The model estimates static compression and omits time integration and cloth dynamics.

### Surface colour and smoothing

- `shape paint '{"name":"Sheet","attribute":"Tint","points":[[0,0,0]],"radius":0.08,"color":[0.5,0.12,0.03,1]}'` writes linear RGBA to a POINT FLOAT_COLOR layer on the base mesh. Connect the named colour attribute to the material. New layers start with `background` (opaque black by default). Each call combines marks by nearest distance and blends once using `opacity` and `hardness`. Propagation uses edge-path distance from projected seed triangles, keeping disconnected sheets separate. Use `max_distance` to limit projection and refine the mesh if marks fall between vertices. `preview=true` reports coverage without creating an attribute.
- `shape relax '{"name":"Sheet","limit":0.003,"iterations":3,"strength":0.5,"bend":0.35,"preview":true}'` smooths in the normal direction. The ratio of local edge scale to curvature radius attenuates movement around features. Smaller `bend` preserves sharper turns. Open boundaries, invalid neighbourhoods, explicit vertex `pins` and zero-weight vertices of an optional `group` stay fixed. The world-space `limit` bounds the total movement.

## Validation and dependent data

The following options apply to `fit`, `solve`, `match`, `resize`, `morph`, `folds`, `relax` and `transfer`. Standalone `thickness` always uses strict validation.

| Option | Behaviour |
|---|---|
| `preview=true` | Compute the staged coordinates, validation and dependent writes. Return a report without publishing them. |
| `strict=true` | Validate each edited base mesh for invalid data, degeneracy and non-adjacent self-intersections. Default for all except `fit`. |
| `check_pairs=[["A","B"]]` | Apply the surface rules above before committing. Checks use staged base meshes and tessellated base curve bevels. Either object can be a stationary reference. A failed check cancels the whole batch. |
| `allow_existing_contacts=true` | Enable validation and allow an intersection only when both triangles kept their original indices, vertex order and positions. Inspect `existing_contacts`. A moved contact still fails. |
| `followers=[...]` | Evaluate stored surface bindings on staged geometry before publishing the edit. For a driver edit, `followers="auto"` discovers downstream mesh and curve bindings in the scene, including chains. `transfer` requires a list. |

For `fit`, `solve`, `match` and `resize`, `armatures` can name visible, editable, single-user rest rigs in the view layer. Disable mirrored bone editing. The field maps bone endpoints and its derivative transports the roll direction. Only rest-bone writes enter Edit Mode. The operation restores selection and the active object. Check the resulting poses, skinning and constraints yourself. Rig drivers, animation curves and weights remain as authored.

For a continuous field `F`, a relative shape key displacement `d` at `x` becomes `F(x+d) − F(x)`. All absolute endpoints are transported, including those whose neutral positions stay fixed. Keys sharing the neutral coordinates reuse the staged base. A final thickness correction translates the affected endpoints with the corrected base. For regional edits and surface followers, a differential fitted to neighbouring edges and the normal approximates local displacement transport. Custom normals use an inverse transpose in mesh coordinates. Normal storage in Blender has finite precision.

The [write path](../scripts/modules/bl_shape/transport.py) stages affected data and rolls back applied writes on an exception. Collision checks cover the staged base geometry. They do not certify every key combination, rig pose, modifier result or swept path. Run `shape audit` and `shape gap` on important evaluated states. The [regression tests](../checks/test_assembly.py) include forced write failure, saved bindings, stale topology, overlapping regions and finite differences for the native derivative.
