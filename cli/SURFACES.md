# Editing a surface from BlenderCLI

Use `shape optimize` on a connected sheet, `shape align` where two or more quad strips should meet smoothly, and `shape trim` where parts should remain separate. `shape reconstruct` estimates normal targets from calibrated measurements. These commands use the existing Blender Python and NumPy installation. They work in command chains, streamed requests and Python files.

## Lift a panel and inspect it

This PowerShell example runs without any vehicle files.

~~~powershell
$b = '.\install\blender.exe'
$patch = '{"name":"Panel","bottom":[[0,0,0],[1,0,0]],"top":[[0,1,0],[1,1,0]],"left":[[0,0,0],[0,1,0]],"right":[[1,0,0],[1,1,0]],"u":32,"v":32}'
$edit = '{"name":"Panel","handles":[{"position":[0.5,0.5,0],"offset":0.008}],"radius":0.32,"axis":[0,0,1],"detail":0.95}'
& $b shape patch $patch shape optimize $edit shape audit '{"name":"Panel","intersections":true}' save out/edited-panel.blend
~~~

For Python, run a script with `blender.exe file.py`. This example expects a mesh called Bonnet with two named vertex groups and a live Solidify modifier. The [vehicle check](../checks/bonnet_optimize.py) constructs the groups on an independent copy.

~~~python
from bl_shape import panels as shape

panel = shape.surface("Bonnet", axis=[0, 0, 1], radius=.32)
panel.lock_boundary()
panel.preserve_features(["LeftCrease", "RightCrease"])
panel.constrain_height(position=(1.815, 0, .66), offset=.008)
options = dict(curvature_variation=True, reflection_distortion=True,
               preserve_thickness=True, preserve_symmetry=True,
               detail=.95, falloff=.03)
preview = panel.optimize(preview=True, **options)
result = panel.optimize(**options)
audit = panel.validate()
~~~

Each call applies offsets relative to the current geometry. A preview runs the checks without committing. `validate()` inspects the evaluated mesh, including its modifiers. Use `shape fairness` for an independent ray scan at a fixed physical scale.

### Controls for shape optimize

| Option | Meaning |
| --- | --- |
| `name`, `axis` | Edit one mesh in Object Mode, with single-user geometry and no shape keys. The axis is a world vector, defaulting to the summed area normal. All faces must project with consistent orientation. Split closed or folded geometry into sheets first. |
| `handles` | Up to 64 signed offsets along the axis. Each entry has `offset` and either a zero-based `vertex` or a world `position` snapped to the nearest vertex. Optional `snap` limits that distance. The result contains the selected indices. |
| `radius` | Restrict movement to the union of world-space balls around handles and their requested mirror images. Omit to consider the entire sheet. |
| `lock_boundary`, `lock_sharp` | Both default to true. They pin boundary vertices, including openings, and endpoints of sharp or positively creased edges. |
| `features`, `pins`, `falloff` | Lists of Blender vertex group names and vertex IDs. Positive group weights pin positions exactly. The falloff controls the width of the smooth transition to locks in world units. |
| `preserve_symmetry` | True finds the first compatible axis-aligned mirror plane through the bounding box centre. Specify e.g. `{"normal":[0,1,0],"offset":0}` to choose the plane explicitly. Its normal is normalised and the offset is a signed world distance. Existing mirror pairs are required. |
| `preserve_thickness` | Require a single live Solidify modifier in Simple mode. Compare nearest distances to the opposite wall at every evaluated vertex, both ways. A temporary copy evaluates the proposed result. The live modifier stays editable. |
| `thickness` | A list of [paired layer rules](CONSTRAINTS.md) with `base` and `surface`. Dependent meshes are staged together and checked before the commit. Use an independent layer for a backing skin. |
| `curvature_variation`, `reflection_distortion` | Independent switches, both enabled by default. A normal fitting objective may also be used on its own. |
| `reflection_weight` | Positive weight for squared stripe distortion, default 1. Increase it to favour smooth reflections relative to the other objectives. The reported `reflection_rms` stays in the original units. |
| `views` | One to eight pairs, e.g. `[{"view":[0.4,0.3,1],"stripe":[1,0,0]}]`. Both vectors are in world space. The viewer is distant. The stripe vector selects one coordinate of the reflected direction. Defaults to a head-on view with two perpendicular stripes. |
| `detail` | Fraction of original curvature-rate and reflection derivatives to retain. Default 1 with handles to minimise new distortions, 0 without handles to smooth existing ripples. Try 0.95 to allow slight fairing during a lift. |
| `length` | Smoothing length in scene units. A larger value favours fairing more strongly over small displacements. Defaults to 16% of the shorter unlocked span with handles, 6.5% without them. |
| `controls_per_axis`, `neighbours`, `iterations` | Defaults 7, 48 and 6. Ranges 3–12, 16–128 and 1–30. More controls increase flexibility and memory use. Neighbourhoods must span a two-dimensional cubic fit. |
| `tolerance`, `max_move`, `quality` | Default positional tolerance 0.000001. Optional maximum panel displacement and absolute upper limits such as `{"variation_rms":12,"reflection_rms":20,"normal_rms_degrees":3}`. The last value requires reference observations. |
| `preview` | Runs the solve, float conversion, triangle, collision and constraint checks without changing source meshes. |

### What is minimised

A shared Bernstein displacement field and compact handle functions move vertices along the chosen direction. A singular-value decomposition separates an exact solution of the handle constraints from the remaining degrees of freedom. Identical field rows enforce mirror symmetry. A smooth window suppresses displacement at fixed features and at the support boundary.

At up to 4,096 free samples plus reference sites, the solver fits weighted bivariate cubic polynomials to connected neighbourhoods. It estimates the arc-length derivative of section curvature in four directions and the Hessian of each reflected stripe coordinate. The reflected direction is R = 2(N·V)N − V, where N is the fitted unit normal and V points to the viewer. The stripe term uses the Frobenius norm of the Hessian of R·stripe. Its mixed derivative contributes twice. Lighting, material, occlusion and perspective are outside this geometric approximation.

The objective sums mean squared movement, area-weighted squared differences from the requested fraction of the original derivative fields, and any weighted normal errors. The derivative terms are multiplied by length⁶ and the normal terms by length² to put the terms in squared scene units. A damped Gauss–Newton solve uses complex-step derivatives and backtracking. Only improving steps are accepted. The final checks run again after conversion to Blender vertex precision and layer projection.

`initial`, `constrained` and `final` describe the input, the feasible starting edit and the staged result. The absolute derivative metrics have units of inverse scene units squared. The `energy` history records accepted costs. `staged_energy` includes quantisation. Individual metrics may trade off against one another. Use `quality` to require a particular bound.

## Match several boundaries

Give `shape align` corresponding boundary vertices in the same direction, with three inward quad rows on both sides. The following Python example can run in an empty scene.

~~~python
from bl_shape import SHAPES, align, command

for key in ("patch", "blend"):
    command("shape", key, SHAPES[key])
seams = SHAPES["align"]["seams"]
print(align(seams, measure_only=True))
print(align(seams, max_move=.01))
~~~

Each seam has `a` and `b`, each with a mesh `name` and a list of vertex indices named `rail`. Set `order` to 2 or 3. An optional world-space `direction` points from A into B. Otherwise each station estimates a direction from the first inward edges. The four rows on each side define a cubic in a common signed transverse coordinate. The solver matches positions and vector derivatives through the requested order. Every shared junction vertex has one unknown across the whole network. A displacement regulariser discourages large changes between adjacent samples.

The checks measure positional mismatch, normal angle in degrees, discrepancy of second fundamental forms and the first three transverse derivative differences. `worst_sample` gives the zero-based rail location of each peak. The order-2 solve reports the third derivative without constraining it. Both modes test **sampled compatibility**. A triangulated surface cannot certify continuous CAD G2 or G3 across all intermediate points.

Use `pins` keyed by mesh name, `smoothness` (default 2), `iterations` (default 4), paired `thickness` rules, `max_move` or `preview`. Override individual `tolerances` by metric. Defaults are 1e-6 position, 1e-5 first, 1e-3 second, 0.05 third, 0.001 degrees and 0.002 second_form. Recheck after any topology change. The dense solve is capped at 1,600 equations and 3,200 free vertices. The operation retains separate meshes. Use `shape weld` for a physical merge.

To limit reflection changes across a seam, supply `reflection_views=[[0,0,1],[1,0,1]]` to `align`. Each is a world direction toward a distant viewer. For 1–16 directions the solver checks the angle between the two reflected rays at each boundary sample. The default bound is 0.002 degrees. Override it with `tolerances={"reflection_degrees":.001}`. Use `measure_only=True` first. Read `reflection_max_degrees` for the per-view peaks, `worst_view` for the zero-based view index and `worst_sample["reflection_degrees"]` for the rail location. Recheck after changing normals or geometry. This test uses geometric surface normals and excludes shader effects.

## Cut and rebuild a panel

`shape trim` takes four `patch` rails, an `outline` in the unit square and optional disjoint interior `holes`. Leave out the repeated final point. It triangulates the constrained parameter domain and evaluates the same Coons surface used by `shape patch`. Each new object has a SurfaceUV layer, a TrimBoundary group and a stored construction recipe. Original objects stay available.

~~~python
from bl_shape import SHAPES, trim

trim(**SHAPES["trim"])
trim("Revision", template="Insert", surround="RevisionFrame",
     gap_uv=.018, resolution=[64, 64])
~~~

The two contours are mitred offsets of the same polyline by half `gap_uv` in each direction. A curved or stretched surface changes the resulting physical distance. The report gives a sampled world-space gap and rejects triangle intersections. Rebuilding uses the stored rails and contours, without incorporating subsequent hand edits to the triangles. Sharp corners, collapsed offsets and contour intersections are rejected. This command supplies the cut and surround. Folded returns, hinges and motion clearance require their own geometry and checks.

## Recover and fit normals

Pass `normal_targets` directly to `shape optimize` as a list of world normals paired with `vertex` or `position`, plus optional positive `weight`. Or use `shape reconstruct` to recover targets for diffuse surfaces under calibrated lights.

~~~powershell
& $b shape reconstruct '{"lights":[[1,0,1],[-1,0,1],[0,1,1],[0,-1,1]],"samples":[{"vertex":144,"intensity":[0.35,0.45,0.4,0.4]}]}'
~~~

Each light vector points towards a distant light and includes its calibrated strength. The least-squares fit estimates the albedo-scaled normal in I = Lg. A sample needs at least three independent usable lights. `black`, `saturation` and `max_residual` exclude dark, saturated or inconsistent readings. The report includes rejection count and relative intensity RMS. Confidence weights account for conditioning, missing observations and fit residuals.

For registered linear images supply `name`, `images`, a `view` with a Blender camera or 3×4 projection matrix, and optionally a list of visible `vertices`. The projection uses normalised top-left coordinates. Transparent pixels are ignored. The caller must supply correct visibility and alignment. Use `photometry` inside `shape optimize` to pass the same inputs with the panel name inherited. Up to 16,384 observations and 64 lights are supported, subject to the solve memory budget. A single ordinary photograph or uncontrolled glossy paint cannot establish these measurements.

See the [bonnet comparison](PANEL_STUDY.md) for the experiment. Run `python checks/test_panels.py` and `python checks/test_surface_network.py` against an installed CLI for the independent synthetic tests.
