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

## Validation and dependent data

The following options apply to `fit`, `solve`, `match`, `resize`, `morph` and `transfer`.

| Option | Behaviour |
|---|---|
| `preview=true` | Compute the staged coordinates, validation and dependent writes. Return a report without publishing them. |
| `strict=true` | Validate each edited base mesh for invalid data, degeneracy and non-adjacent self-intersections. Default for all six except `fit`. |
| `check_pairs=[["A","B"]]` | Also reject triangle intersections between these named surfaces. Either mesh can be a stationary reference. |
| `allow_existing_contacts=true` | Enable validation and allow an intersection only when both triangles kept their original indices, vertex order and positions. Inspect `existing_contacts`. A moved contact still fails. |
| `followers=[...]` | Evaluate stored surface bindings on staged geometry before publishing the edit. |

For `fit`, `solve`, `match` and `resize`, `armatures` can name visible, editable, single-user rest rigs in the view layer. Disable mirrored bone editing. The field maps bone endpoints and its derivative transports the roll direction. Only rest-bone writes enter Edit Mode. The operation restores selection and the active object. Check the resulting poses, skinning and constraints yourself. Rig drivers, animation curves and weights remain as authored.

For a continuous field `F`, a relative shape key displacement `d` at `x` becomes `F(x+d) − F(x)`. All absolute endpoints are transported, including those whose neutral positions stay fixed. Keys sharing the neutral coordinates reuse the staged base. A final thickness correction translates the affected endpoints with the corrected base. For regional edits and surface followers, a differential fitted to neighbouring edges and the normal approximates local displacement transport. Custom normals use an inverse transpose in mesh coordinates. Normal storage in Blender has finite precision.

The [write path](../scripts/modules/bl_shape/transport.py) stages affected data and rolls back applied writes on an exception. Collision checks cover the staged base geometry. They do not certify every key combination, rig pose, modifier result or swept path. Run `shape audit` and `shape gap` on important evaluated states. The [regression tests](../checks/test_assembly.py) include forced write failure, saved bindings, stale topology, overlapping regions and finite differences for the native derivative.
