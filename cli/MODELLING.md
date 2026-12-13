# Building and fitting editable geometry

Use `bl_shape` from a Python file or `shape <operation> <json>` in a chain or stream. Geometry inputs use world coordinates and scene units. Fit the main form before adding detail. Finish topology changes before binding dependents.

## Find a working example

~~~powershell
$b = '.\install\blender.exe'
& $b shape guide '{}'
& $b shape guide '{"topic":"landmarks"}'
& $b examples/surface_tools.py out/example/panel.blend
& $b open out/example/panel.blend validate shape audit '{"full":true,"curves":true,"check_pairs":[{"pair":["Pad","Brush"],"mode":"allow"}]}'
~~~

The [panel example](../examples/surface_tools.py) combines a fitted lens, trim, brush strip, reference edit and fabric deformation. The only allowed overlap in the last command is the connection between the bristles and the pad. Inspect both the command's `ok` and the audit's `result.ok`.

Each topic supplies a small sequence for a fresh process. The returned `commands` can go directly to a [stream](README.md#command-chains-and-streams). To try a recipe from a BlenderCLI Python file, use the same calls as the CLI dispatcher.

~~~python
import bl_shape as s

for row in s.guide("organic")["commands"]:
    result = s.command(row["cmd"], *row["args"])
    print(result)
~~~

## Blend volumes

~~~python
import bl_shape as s

s.volume("Joint", [
    {"center": [0, 0, 0], "radii": [.5, .4, .3]},
    {"start": [.25, 0, 0], "end": [.9, .1, 0], "radius": .23, "tip": .13},
    {"op": "subtract", "start": [0, 0, -.6], "end": [0, 0, .6], "radius": .14, "smooth": .04},
], voxel=.035, smooth=.12)
~~~

- Begin with a sphere (`center`, `radius`), ellipsoid (`center`, `radii`, optional orthonormal `axes` as three rows) or tapered sweep (`start`, `end`, `radius`, optional `tip`). A sweep uses a linearly changing sphere radius. Its endpoints must be far enough apart that neither sphere contains the other.
- Combine up to 128 parts in order with `union`, `subtract` or `intersect`. A part's `smooth` overrides the global transition width. Zero gives a sharp field operation. Ellipsoids use a first-order distance estimate near their surface.
- Surface nets average grid-edge crossings into one vertex per active cell. `voxel` controls resolution and cost. Use several samples across the smallest intended feature and recheck at finer spacing. A coarse grid can erase a gap, branch or hole. The limits are eight million samples and one million output quads.
- Inspect component count, signed volume and [sections](SHAPES.md) before relying on the result. Closed quad geometry can still need deliberate loop layout for animation.

## Shape a panel through interior curves

Run `shape guide '{"topic":"panels"}'` to try a curved skin and an angular opening. Use `network` when the profile must pass through several measured sections. Rows run left to right at successive `v_knots`. Columns run bottom to top at successive `u_knots`. Supply 2–64 rails per family. Knots default to uniform spacing from 0 to 1.

~~~python
import bl_shape as s

opts = dict(s.SHAPES["network"])
name = opts.pop("name")
xyz, faces = s.network(**opts)
skin = s.make_mesh(name, xyz, faces)
print(s.section(skin.name, axis="X", at=[.25, .5, .75]))
~~~

Each rail takes 2–128 samples. With one `[x,y,z]` per crossing, the samples use the opposite family's knots. Other point counts use uniform parameters. Use `[t,x,y,z]` for explicit sampling along a rail. Start at 0, end at 1 and increase strictly. Each pair of curves must agree at its crossing within `tolerance` in scene units (default 1e-6). A mismatch reports the worst row, column and distance.

The Gordon surface blends natural cubic interpolants of both rail families and subtracts their shared intersection grid. `u` and `v` give subdivisions **per span** (default 8). Every crossing is sampled. To put an extra sample exactly on a vertex, choose subdivisions that hit its parameter. Inspect sections for overshoot between guides. The builder rejects collapsed or folded cells and grids above 1,048,576 vertices. Check for more distant self-intersections with `audit`.

## Fit a curved opening

~~~python
import bl_shape as s

for step in s.guide("opening")["commands"]:
    print(s.command(step["cmd"], *step["args"]))
view = {"frame": [[0, 1, 1], [1, 0, 0], [0, -1, 0]], "size": [1000, 1000]}
print(s.visibility("Lens", ["Socket"], view=view))
~~~

`aperture(source, name, center, u, v, ...)` creates a copy of the evaluated source with a disk of faces replaced around the opening. The original remains in the scene. Hide it for rendering or remove the construction copy after checking the result.

- `u` and `v` are perpendicular vectors from the centre to the two edges. Their cross product points toward the viewer. `surround` scales the ellipse used for selecting nearby faces. Alternatively specify evaluated `faces` by index. Use one front-facing interior disk. The default quad rings require a star-shaped perimeter seen from the centre.
- For a sharp or concave opening pass `outline=[[-1,-.7],[1,-.7],[.8,.8],[0,.3],[-.9,.8]]` and leave `pinch` at zero. Each corner projects from `center + x*u + y*v` with both coordinates in [−1,1]. Omit the repeated end point. The polygon must be simple and strictly inside the selected perimeter. The transition uses constrained triangles, keeps existing perimeter edges intact and returns ordered `rim` vertex indices. Here `steps` sets sampling density per normalized unit.
- `pinch` varies the outline from an ellipse at zero toward pointed corners as it approaches one. `crown` gives a signed height for the rounded transition. `steps` controls radial resolution. The transition samples the original surface and uses a quintic falloff. The new faces need their own UV layout for image textures.
- A separate `support` mesh lets the rim follow a curved backing. Use a positive `gap` along the viewing axis and optional `minimum` for Euclidean clearance. The support must cover the rim. The operation rejects intersections anywhere between the result and support. Check visible area and clearance again after edits.
- For a panel insert bounded by four rails see [trim](SURFACES.md). For joining existing edges see [weld](CONSTRAINTS.md).

## Attach editable details

Use `paint` for colour without overlapping geometry and `trace` for strokes, tubing or dashed stitches. Use `conform(source, template, name, ...)` for a new mesh detail. Position a template mesh over the base surface, then project a copy.

- Omit `direction` for nearest-point projection. Specify a vector for first-hit rays, for example `direction=[0,0,-1]`. Every ray must hit. Use `max_distance` to catch accidental projection onto a distant layer.
- `offset` is signed distance along the interpolated normal. With a direction, `relief=1` retains the height of the original part above its lowest plane along that axis. Zero flattens it. Raised details automatically reject crossings. Use `minimum` for an additional clearance check. Refine a coarse template with `adapt` if its face interiors cross a curved surface.
- `preview=True` validates the copy without linking it. The final object retains a barycentric binding. Use `followers="auto"` in subsequent driver edits and `check_pairs` for critical clearances. These bindings update on BlenderCLI edit or transfer calls. A topology change requires rebinding. See [assemblies](ASSEMBLIES.md).

## Control folds and strand spacing

`folds` accepts local `guides`, compression measured from `strain`, and a list of directional `waves` in one edit. Each wave uses `start`, `end`, `width` (support radius), `wavelength` and signed `height`. An `across` vector selects the lateral direction. `bow` shifts the wave along its axis by a quadratic function of lateral position. `phase` is in radians. A fixed `seed` reproduces the spacing and amplitude variation. Use `variation=0` for regular spacing.

The compact envelope fixes the boundary. Resolve each local wavelength with at least four edges. Check `peak_slope`, `scale` and contact results. Use a vertex `group` to restrict deformation on thin or folded surfaces. The waves are a geometric displacement. Use a rest mesh for measured compression.

`strands(source, name, count, length, radius, ...)` samples triangle area and optional vertex-group density. It publishes tapered POLY splines with roots bound to the base mesh. `direction` adds a tangential tilt to the starting normal. `bend` changes direction toward the tip. `variation` controls relative length spread, `scatter` controls angular variation, and `tip` is the final radius as a fraction of the root radius.

- `spacing` adds a gap between finite-radius segment paths. `avoid` names obstacle surfaces. Checks include segment interiors. The root is allowed to touch its driver. Keep default open ends for fibers or enable `caps=True` for filled ends. Blender can tessellate caps as separate contacting faces.
- The candidate budget is `count * attempts`. Inspect `complete`, `splines` and `rejected`. An incomplete result has fewer strands than requested. Use `preview=True` to measure capacity without creating curves. If no candidates fit, a creation request fails.
- Placement checks apply to the initial centre lines. Recheck the actual bevels after editing or deforming them with `shape audit '{"full":true,"curves":true}'`. Report intentional root attachments separately.

## Fit measurements from a reference

For several photographs, first [calibrate the views](CONSTRAINTS.md#calibrate-perspective-views) from known landmarks. Reserve points at different depths for a separate check. Supply the resulting views to the fitting operation.

The `landmarks` recipe supplies a complete pixel example. Use the same calibration for `solve`, `silhouette`, `visibility` and `match`. A view accepts a Blender camera, a projection matrix or an orthographic `frame` containing the top-left world point, the full rightward span vector and the full downward span vector. Supply `size=[width,height]` in pixels. For a foreground mask, the image supplies the size.

| Landmark specification | Measurement |
| --- | --- |
| `{"object":"Pad","vertex":50}` | One base vertex |
| `{"object":"Pad","pixel":[521,527],"view":0}` | First hit on the named base mesh at the **starting** pixel |
| `{"object":"Pad","vertices":[4,5,6],"weights":[1,2,1]}` | Weighted centre of actual vertices, with equal weights by default |
| `{"object":"Pad","group":"Band"}` | Centre weighted by a vertex group |
| `[0.2,0.5,0]` | Virtual control point of the deformation field |

Supply desired pixels in each view's `pixels` dictionary. A single calibrated view requires `lock_depth=True` and reliable starting depth. Multiple views must be independently oriented. Combine [existing constraints](CONSTRAINTS.md) with `{"kind":"fraction","points":["left","centre","right"],"value":0.5}` to keep one point halfway between two others. The value can be any fraction from zero through one.

The solver integrates deformation weights across each selected footprint. Read `measured_landmarks`, `reprojection` and `measured_max_error_px` to check the staged coordinates after mesh precision and thickness corrections. The `anchor` field distinguishes a mesh measurement from a virtual field point. `tolerance_px` rejects an edit before publishing if the measured error exceeds that limit. Use `tolerance` for convergence in scene units. Check occlusion, expression and profile separately.
