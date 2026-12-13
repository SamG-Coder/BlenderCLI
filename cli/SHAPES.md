# Shape construction in BlenderCLI

Use `shape guide '{}'` to list tasks or `shape guide '{"topic":"organic"}'` for an executable sequence. See [building and fitting editable geometry](MODELLING.md) for `volume`, `aperture`, `conform`, `strands`, directional `folds` and surface landmarks.

The `human` and `shape` commands run in Blender's embedded Python with its bundled NumPy. The construction tools work from coordinates. No downloaded model, external runtime or editor session is required. For inverse fitting you can supply calibrated image masks or landmarks. Use PowerShell 7 in the installed folder or point `$b` at the installed executable.

For multi-part models see [evaluated bounds, silhouettes and contact checks](ASSEMBLIES.md#check-the-evaluated-assembly) and [surface-bound curves and folds](ASSEMBLIES.md#curves-and-local-folds).

## Before subdivision

High-sided polygons and vertices with many incident edges can make the first Catmull-Clark evaluation expensive. Check the base geometry before `inspect`, `validate`, bounds or a first preview. The check reads the stored mesh without evaluating its modifier stack.

~~~powershell
& $b open out/input.blend shape preflight '{}'
& $b open out/input.blend shape recap '{"source":"Housing","replace":true}' shape preflight '{}' validate save out/housing-fitted.blend
~~~

`open` and `save` include `subdivision_warnings` when active Catmull-Clark modifiers have risky base meshes. `shape preflight` also accepts `objects` to inspect specific meshes before attaching a modifier. The default `threshold` of 64 applies to face size and vertex valence. Reports include example indices and a per-modifier quad estimate from the base corner count and highest enabled level. Estimates above `quad_budget` (default 2,000,000) trigger a warning even on regular grids. Other modifiers, render settings and adaptive subdivision can change the cost.

- New lofts default to `cap="auto"`. Convex sections with exponent greater than one and an even count of at least 64 segments receive quad grids. Other sections keep ordinary end polygons. Use `cap=true` to reproduce the earlier indexing, `false` to leave an opening, or `"quads"` for explicit quad fill.
- For Python ring generators call `xyz, faces = bl_shape.quad_caps(xyz, faces)` on a quad shell with convex, even end polygons before assigning attributes. New vertices follow the original vertices.
- For an existing mesh, `shape recap` takes a `source` and an unused output `name` for a copy. The original remains active and can still incur evaluation cost. To swap in validated geometry on a working scene, omit `name` and specify `replace=true`. Save to a new file. Use `faces=[42,43]` to restrict the operation to specific base polygons or set `threshold` to select by side count.
- Repair requires simple, strictly convex, approximately planar even polygons. The fill interpolates point and corner data, and retains the modifier stack. It changes topology and can move the subdivided surface. Inspect seams, shading and any index-dependent data. Repair before binding, recording tapes, adding shape keys, custom normals or multiresolution. A high-valence triangle fan needs different edge flow.

## Make a head

```powershell
$b = '.\blender.exe'
& $b human help
& $b human head validate save out/head.blend
& $b human head '{"seed":17,"shape":{"jaw_width":0.3,"nose_projection":-0.1}}' shape audit '{"name":"Head","intersections":true}' save out/study.blend
& $b open out/study.blend shape gap '{"source":"Head","target":"Head.Eye.L"}'
& $b open out/study.blend shape section '{"name":"Head","axis":"Z","at":[-0.09,-0.066,0,0.025]}'
& $b examples/shape_study.py out/clay 17
```

The last example builds a new seed-17 head and writes the editable scene, three real Cycles views and a wireframe detail. Omit the seed for the default model. The wireframe modifier only exists during the detail render.

Coordinates are in metres, with Z up, the face looking along negative Y and the eye line at Z zero. The default `Head` is a closed mesh from crown through neck. Its groups identify both orbital regions, the lips, ears and neck. `Head.Eye.L` and `Head.Eye.R` are separate closed meshes parented to the head. Set `name` to build another character without a naming collision. The head stores the resolved JSON parameters as the `shape_parameters` custom property. These are construction inputs. Editing the stored string alone does not regenerate a mesh.

Pass shape values in [-1, 1]. A missing seed starts at zero for each control. A nonnegative integer seed varies each control within [-0.75, 0.75]. Explicit shape values take precedence.

| Region | Controls |
|---|---|
| Silhouette | `skull_width`, `jaw_width`, `chin_depth`, `cheek_volume` |
| Eyes | `brow`, `eye_spacing`, `eye_opening` |
| Nose | `nose_projection`, `bridge_width` |
| Mouth | `mouth_width`, `lip_volume` |
| Other | `ear_flare`, `asymmetry` |

This is a static form study. The lids wrap solid eyeballs. The lips meet at a recessed seam. There is no mouth interior, teeth, tear film, hair, full body, production skin, UV layout or rig. The face has a deliberate underlying structure. Different seeds share its connectivity and will still look related. See [the geometry review](MODELLING_REVIEW.md).

## Use the general shape tools

`shape help` prints an executable example for each action. A shape action accepts one JSON object. A mesh is created in the current scene without needing a selection. Surface edits and seam fitting use the base mesh in world coordinates. The audit and ray scans inspect the evaluated result.

The [surface editing guide](SURFACES.md) covers curvature and reflection optimisation, boundary matching, shared trim curves, normal measurements, limits and preview mode.

| Action | Inputs and result |
|---|---|
| `loft` | Increasing cross sections `[z, x_radius, y_min, y_max]` with optional fifth column `x_center` on every row. Shape-preserving cubic interpolation controls the centre and positive radii. `segments` controls angular resolution and `steps` controls subdivisions per interval. `exponent` 2 gives ellipses, larger values give flatter sides. See [cap options](#before-subdivision). |
| `preflight`, `recap` | Inspect subdivision risks and rebuild selected end polygons before evaluation. |
| `relax`, `folds` | Smooth with curvature protection or generate normal displacement from guides and measured compression. |
| `trace`, `paint` | Attach editable curves or write colour marks directly to surface vertices. |
| `patch` | Four rails named `bottom`, `top`, `left`, `right`. Specify 3D points left to right along rows and bottom to top along columns. Corners must match. Chord lengths parameterize each rail. A Coons patch combines the four sampled boundaries. `u` and `v` set face counts. |
| `network` | Interpolate two families of [crossing curves](MODELLING.md#shape-a-panel-through-interior-curves). Supply `rows` and `columns`. Here `u` and `v` count subdivisions per span. |
| `aperture` | Cut a rounded or [polygonal opening](MODELLING.md#fit-a-curved-opening) into a copy of a mesh, optionally over a backing surface. |
| `blend` | Join paired 3D rails `start` and `end`. Optional `before` and `after` guides set the transverse tangent directions. Each row has the same number of points. `steps`, `tension` and `closed` control the Hermite strip. The strip is its own mesh. Use G2 and second guides for curvature, then weld the matching boundaries. |
| `optimize` | Constrain a height edit, preserve groups and boundaries, minimise curvature variation and reflection distortion and verify the result. |
| `align` | Measure or match sampled second- or third-order boundary derivatives across several quad strips in one solve. |
| `trim` | Cut an editable insert, optional holes and a separate surround from a Coons surface. |
| `reconstruct` | Recover calibrated normal targets from registered linear measurements under different known lights. |
| `fit` | Move world-space `source` landmarks to `target` landmarks on the meshes in `objects`. Set `radius` for falloff, `core_radius` for rigid translation, `pins` for fixed positions or `mirror` for reflection across world X zero. Use editable single-user meshes in Object Mode. |
| `tape` | Store or read the length of a material path or a closed plane section by `name` and `label`. |
| `resize` | Fit several measured lengths at once with a shared deformation field. |
| `morph` | Blend overlapping regions from corresponding example meshes or explicit modes. Fit lengths and vertex positions. |
| `bind` | Store a correspondence between a follower and its source surface. |
| `transfer` | Update bound meshes in dependency order. |
| `lod` | Create a lower-detail mesh bound to its source. Preserve open boundary vertices and edges by default. |
| `section` | Slice `name` perpendicular to `axis` X, Y or Z at each value in `at`. Reports projected bounds, spans and summed intersection length. Lower-inclusive and upper-exclusive handling avoids counting coplanar edges twice. Disjoint loops contribute to one total length. |
| `audit` | Count components, wire edges, open boundaries, inconsistent winding, overfull edges, degenerate triangles, face sizes and edge-length percentiles. Signed volume is available for closed, consistently oriented faces. Set `intersections` to true to check nonadjacent triangles with a bounding volume hierarchy. |
| `gap` | Report distances from source vertices to the target surface and intersecting triangle pairs. Reverse the arguments to sample the other direction. This is a sampled diagnostic. It does not compute a guaranteed minimum clearance or certify that neither solid encloses the other. |

See [editing assemblies](ASSEMBLIES.md) for shape keys, armatures, contact checks, bound details and a working Python example.

### Inspect reflected surfaces

`shape fairness` measures how quickly a surface section changes its bend. A cylinder can have high curvature and very low curvature variation. A small ripple in its surface can have the opposite signature. Use the same patch, spacing and window when comparing edits.

~~~powershell
& $b add plane Panel '{}' shape fairness '{"name":"Panel","origin":[-0.4,-0.4,1],"u":[0.8,0,0],"v":[0,0.8,0],"depth":2,"resolution":[65,65],"window":11}'
~~~

Give a corner `origin` and perpendicular world-space edge vectors `u` and `v`. Rays follow the negative normal of their cross product for at most `depth` units. Use an origin above the visible side. Each ray takes its first intersection with the named evaluated mesh. The command rejects missing rays. Select a single continuous surface region since stacked layers, cavities and sharp folds can produce jumps between hits.

`resolution` specifies columns and rows including the endpoints. Use 5–1024 in each direction with at most 262,144 samples. The odd `window` is 5–127 samples and must fit both dimensions. It defaults to 11 on a 65 × 65 grid. The physical width is (window − 1) times the grid spacing. A local cubic fit smooths across each section and estimates derivatives along it. The outer half-window is excluded on each edge. `curvature_rms` is in inverse scene units. `variation_rms`, `variation_p95` and `variation_peak` are in inverse squared units. `peak_uv` is the distance along the two axes from the supplied origin to the largest absolute change. Values are directional estimates. Preserve intentional creases and examine neighbouring sections before changing a surface.

See the [bonnet measurements, math and research](PANEL_STUDY.md) for matched edits with the original landmark fit and the constrained optimiser.

### Measurements and topology

The [constraint guide](CONSTRAINTS.md) gives examples, return values and limits for the following operations.

| Action | Use |
|---|---|
| `weld` | Discover matching boundary edges, split coarser segments and check the joined surface. |
| `blend` | Choose `continuity:"G2"` with two neighbouring rows on both sides. Use `error` on blend or loft for adaptive sampling. |
| `shell`, `thickness` | Create a tagged offset shell or maintain clearance across two surfaces. Layer rules also work during deformation. |
| `solve` | Set hard pins, lengths, angles, ratios, perimeters, symmetry, chains, optional aligned examples and calibrated 2D observations. |
| `calibrate` | Estimate [perspective views](CONSTRAINTS.md#calibrate-perspective-views) from named world points and pixel observations. |
| `match` | Fit a shared field to calibrated silhouettes and optional named surface points. Run `examples/shape_solve.py` to try it on generated masks. |
| `sweep` | Check [sampled motion](ASSEMBLIES.md#check-moving-parts) against evaluated stationary surfaces without changing the pose. |
| `differential` | Measure principal curvatures, quad flow, irregular vertices and active UV stretch on evaluated geometry. Use `name` and optional `vertices` for samples. |
| `adapt` | Refine the evaluated mesh against a curvature estimate and length or budget limits. |
| `flow` | Cut contour loops at surface distances from a feature, group, crease or set of seeds. |
| `section` | Pass an arbitrary 3D normal and `loops:true` to measure each closed contour separately. |

### Example outside character modelling

```powershell
& $b shape loft '{"name":"Housing","sections":[[0,0.40,-0.30,0.30],[0.15,0.42,-0.32,0.32],[0.45,0.34,-0.22,0.22]],"segments":64,"exponent":3.6,"cap":"quads"}' shape section '{"name":"Housing","at":[0.08,0.25]}' shape audit '{"name":"Housing","intersections":true}' save out/housing.blend
& $b open out/housing.blend shape fit '{"objects":["Housing"],"source":[[0.42,0,0.15]],"target":[[0.45,0,0.15]],"pins":[[0.40,0,0]],"radius":0.24,"mirror":true}' shape audit '{"name":"Housing","intersections":true}' save out/wider.blend
```

The fitting field uses the compact Wendland kernel `max(1-r,0)^4 (4r+1)` with distance normalized by the influence radius. Each point is fixed outside all supports. The solver rejects conflicting constraints, poorly conditioned systems and sampled local collapse. A passing determinant test is local. Inspect the final topology and clearances, especially with skinning or modifiers. Store a checkpoint before exploratory edits.

### Python and persistent workers

```python
from bl_shape import make_mesh, loft, fit
from bl_shape.audit import measure
from bl_shape.head import head

xyz, faces = loft([[0, 1, -1, 1], [2, 0.8, -1, 0.7]], cap="quads")
make_mesh("Hull", xyz, faces)
fit(["Hull"], [[1, 0, 0]], [[1.1, 0, 0]], radius=1, mirror=True)
print(measure("Hull", intersections=True))
print(head(name="Study", seed=4, shape={"brow":0.2}))
```

```jsonl
{"id":1,"cmd":"human","args":["head",{"seed":17}]}
{"id":2,"cmd":"shape","args":["audit",{"name":"Head","intersections":true}]}
{"id":3,"cmd":"shape","args":["gap",{"source":"Head","target":"Head.Eye.L"}]}
{"id":4,"cmd":"save","args":["out/character.blend"]}
```

## Reproduce the checks

From the source tree with the matching installed build, run these commands. The sweep runs inside Blender. It hashes the polygon vertex order, checks the closed head and tests eye crossings for every sample.

```powershell
python -m unittest discover -s checks -p "test*.py"
.\install\blender.exe checks/shape_sweep.py out/shape/sweep.json 64
```

## Differential geometry

```powershell
.\install\blender.exe human head shape differential '{"name":"Head","vertices":[0,100]}'
```

The fit uses an area-weighted normal field and a symmetric least-squares estimate of the change in normal along each edge. The two eigenvalues are signed curvatures in inverse scene units. Their signs depend on face winding. Invalid or underdetermined neighbourhoods return null. The direction of maximum signed curvature has arbitrary sign and is omitted on flat or nearly isotropic patches.

`alignment_degrees` measures edge deviation from the closest principal axis, from 0 to 45 degrees. `adjacent_3_5` counts edges joining interior vertices of valence three and five. These are local diagnostics. A low count by itself does not establish good topology. `uv_ratio` reports corner singular-value ratios for the active UV map. A ratio of one means locally isotropic scaling. Degenerate corners are counted separately. The array API is `bl_shape.metrics.analyze(xyz, faces, uv=corner_uvs)`.

Even convex caps now fill a regular grid by solving a discrete Laplace equation with fixed boundary positions. Above 256 boundary edges, reduction strips bound the solve size. This changes generated vertex indices. Existing saved meshes are untouched. For the procedural head, this reduced adjacent 3/5 pairs from 454 to zero. The denser fill increased vertices from 46,839 to 55,502 and median construction time from 104 to 116 ms over 67 parameter sets. The same sweep found no self-intersections or eye intersections.
