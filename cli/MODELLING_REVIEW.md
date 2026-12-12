# BlenderCLI modelling review

## Main finding

A command can successfully create two meshes while leaving a gap, a crease or interpenetration between them. The old `validate` check used Blender's mesh validator on a temporary evaluated copy. A healthy result meant that the data could be represented. It did not say whether the surfaces formed the intended object. The fork still has the tools for detailed geometry. Its original short commands made individual primitives easier to describe than the relationships between surfaces.

The installed build exposes mesh bridge and fill operators, loop relaxation, Laplacian smoothing, NURBS surfaces, shrinkwrap, surface deform, geometry proximity, raycast and curve-to-mesh nodes. Those tools remain available through `op`, modifiers and Python. The new [shape commands](SHAPES.md) give an agent a short way to set up several common calculations and measure the result.

| Design question | Existing route | Added here | Remaining limitation |
|---|---|---|---|
| How should the silhouette change along a part? | Loft manually with loops, curves or nodes | Interpolating cross sections with a superellipse exponent and optional quad caps | Sections are parallel. Arbitrary curved spines need a transported frame. |
| How should a surface meet its neighbours? | Bridge selected edges or construct a parametric surface in Python | Four-rail Coons patch and guided Hermite strip | Shared positions and slope directions require matching inputs. There is no automatic weld, trimming or curvature-continuous surface network. |
| How do several parts change together? | Lattice, proportional editing, surface binding or node graph | Compact landmark field with explicit fixed points and reflection | Same world-space field for all points. This does not preserve every possible physical thickness. |
| Where does the shape fail? | Mesh validation, inspection and manual measuring | Evaluated topology, signed volume, plane cuts, triangle pair reports and sampled clearance | Coincident contact can be intentional. Positive Jacobians at samples do not guarantee global injectivity. |
| How can an agent refine the same design? | Rebuild a script, move selected points or store keys | Explicit parameters, stable vertex order for this head, regions, deterministic seed, structured feedback | No general inverse solver from sketches, silhouettes, dimensions or photographs. |

## How the original head is constructed

1. Interpolate width and front and rear depths along the vertical axis with monotone cubic sections. Vary angular spacing to concentrate points at the face.
2. Apply smooth local offsets to the facial planes. Shape the nose along a second profile with separate bridge width and projection. Delimit the mouth using a continuous contact curve.
3. Substitute annular rows into the face mesh at the sockets, lips and ears. Each patch reuses its outer boundary indices. This prevents a coincident but unwelded join.
4. Compute eyelid depth against solid ellipsoids. Continue each lid around the back of its globe. A recessed ring closes the lips. The tool does not model an oral cavity.
5. Match the ear root to the side of the skull with an iterative coordinate solve. Continue the underside of the jaw into the neck and selectively fair the junction. Reduce closed boundaries with quad rings.
6. Transfer contiguous positions and face indices to Blender in bulk. Save the input parameters on the mesh object and expose regions as vertex groups. Check the mesh again after evaluation.

The shape code is independent. It contains mathematical profiles and design parameters and loads no character, texture, DNA, connection to a service or fitted template. The head is a test of the construction methods. A consistent topology also imposes a recognisable family resemblance. The model lacks the soft-tissue detail and variation of a finished digital human.

## Source review

The review used the fork's Blender import commit `24c1d26d` as the comparison point. I checked native command routing, output separation and file probing, the disabled desktop paths, Python dispatch, streams, editing, undo, scene checks, previews, rendering, device setup, loaders, the Windows build, sparse checkout and archive manifest. I compiled the changed Python sources and ran the command tests against the installed executable. The scope was the CLI-specific changes and their interfaces with Blender. The remaining upstream engine, every file format, third-party add-ons and every GPU backend were outside the test matrix.

| Observed problem | Change and check |
|---|---|
| An invalid scale after a valid location left the location changed in a persistent worker. | Restore previously assigned ordinary RNA properties when a later `edit` assignment fails. A following inspection checks the transform. Arbitrary operator or script side effects remain outside this recovery. |
| A second `name` inside `add` could produce a silently renamed object. | Reject conflicting naming arguments and overlong names before creation. |
| An overflowing JSON float produced invalid coordinates and broke later inspection. | Reject non-finite floats and exponents exceeding the float range during parsing. |
| A sparse mesh missed a fold between the landmarks and its vertices. | Sample at each centre and at a quarter of the kernel radius in both coefficient directions, in addition to mesh vertices. Test a collapsing move on a pair of cubes. |
| Packaging relied on the existing installation manifest. | Require all four new Python modules during archive creation and document the matching sparse checkout. |

## Verification on this Windows build

- The installed test suite passed 33 tests. The [head sweep](../checks/shape_sweep.py) tested 64 seeds, all-zero, all-minimum and all-maximum controls. Every head had one connected component with 46,839 vertices and 46,837 quads, consistent winding, no open edges, no detected degenerate triangles and no detected nonadjacent self-intersections or eye crossings. The closest head-vertex to eye-surface sample was 0.205 mm across this set.
- The median generation time in that sweep was 101.9 ms. Generation includes the head, neck and two eye objects. The worker was already open. Measurements exclude diagnostics, saving and rendering. Performance depends on the machine and build.
- In a separate ten-seed comparison the median was 198.2 ms before the batched computation and 101.8 ms afterwards. The vertex and polygon-loop buffers for the three meshes matched byte for byte per seed.
- A mechanical housing built from three stations retained its 944 quads through a symmetric anchored edit. The measured cube section returned the expected spans and perimeter. A GLB export and reimport of the neutral head returned three meshes. Keep the Blender file for quad editing because GLB uses triangles.

## Useful next work

The first improvement for arbitrary objects would be a constrained fit across multiple views. Feed target widths, depths and pinned contours into a solver, return the remaining error in scene units, and keep the unedited source if constraints conflict. The next priority would be automatic boundary correspondence, trimming and joining with tolerances for position, tangent angle and curvature. A clearance solver could then adjust regions while respecting thickness limits. These are proposed extensions.
