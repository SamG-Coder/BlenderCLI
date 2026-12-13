# BlenderCLI modelling review

## Main finding

A command can successfully create two meshes while leaving a gap, a crease or interpenetration between them. The old `validate` check used Blender's mesh validator on a temporary evaluated copy. A healthy result meant that the data could be represented. It did not say whether the surfaces formed the intended object. The fork still has the tools for detailed geometry. Its original short commands made individual primitives easier to describe than the relationships between surfaces.

The installed build exposes mesh bridge and fill operators, loop relaxation, Laplacian smoothing, NURBS surfaces, shrinkwrap, surface deform, geometry proximity, raycast and curve-to-mesh nodes. Those tools remain available through `op`, modifiers and Python. The new [shape commands](SHAPES.md) give an agent a short way to set up several common calculations and measure the result.

| Design question | Existing route | Added here | Remaining limitation |
|---|---|---|---|
| How should the silhouette change along a part? | Loft manually with loops, curves or nodes | Interpolating cross sections with a superellipse exponent and optional quad caps | Sections are parallel. Arbitrary curved spines need a transported frame. |
| How should a surface meet its neighbours? | Bridge selected edges or construct a parametric surface in Python | Coons patch, cubic or quintic guided strips and boundary welding | Requires matching open seams and corresponding guides. No automatic solid trimming or global G2 surface guarantee. |
| How do several parts change together? | Lattice, proportional editing, surface binding or node graph | Shared landmark field, hard pins, distance, ratio, angle, symmetry, perimeter, chain and example covariance constraints | Input measurements and examples define plausibility. |
| How does an offset survive a change? | [Solidify](https://docs.blender.org/manual/en/5.3/modeling/modifiers/generate/solidify.html) and proximity queries | Tagged shells and bounded nearest-surface projections with crossing checks | Vertex and triangle-centre sampling cannot guarantee every point on a continuous surface. |
| Where does the shape fail? | Mesh validation, inspection and manual measuring | Evaluated topology, signed volume, oblique cuts, per-loop harmonics, triangle pairs and sampled clearance | Contact can be intentional. Positive Jacobians at samples do not guarantee global injectivity. |
| How can an agent refine the same design? | Rebuild a script, move selected points or store keys | Inverse fit to image masks, ordered contours and calibrated landmarks | Different 3D shapes can have identical projections. Occluded structure needs additional constraints. |
| Where are extra edges useful? | Subdivide, remesh and cut manually | Error-based subdivision and contour loops around feature groups, seeds or detected curvature | Local contour routing can leave triangles and n-gons at transitions. |

See the [constraint guide](CONSTRAINTS.md) for the mathematics, failure policies and runnable examples.

## Editing assemblies in v0.2.0

The following observations came from a local study of a multi-part character. They describe
the v0.2.0 baseline. The test cases below can be reproduced with original geometric fixtures.
No character files are needed.

| What failed | Underlying constraint | Reusable regression case |
|---|---|---|
| A 2 mm translation at the centre of an insert moved its centroid only 0.87 mm under a 40 mm radial fit. Moving the insert alone caused crossings. | A centre constraint leaves the rest of a solid free to distort. | Move a rigid core and its close-fitting surround together. Check both the centroid and clearance. |
| The strict validator rejected a local edit even though all existing contact triangles were unchanged. | A clean baseline cannot be assumed. | Compare triangle identities and positions. Reject a new crossing even if another disappears. |
| The fitter refused meshes with shape keys. | A nonlinear edit changes the meaning of a stored relative displacement. | For field F, transport each endpoint and use F(x+d) − F(x) relative to the transported reference. Check transforms and rollback. |
| A perimeter target solved on eight landmarks missed the actual cut by 0.43 mm for a 10 mm change. | Segments joining control points are chords of the surface. | Bind a path to triangles and measure it again after the fit. Distinguish a material path from a fresh planar cut. |
| Independent simplification closely approximated each surface but opened a 9.2 mm gap at the coarsest join. | Levels must agree at the interface even when they have different sampling. | Transfer edits through persistent correspondences. Check the entire boundary in both directions. |

### Region and identity fitting

A patch can predict a vertex from a regional mean, a weighted combination of local modes,
an optional residual and a local similarity transform. Combine predictions in a common
coordinate frame. Penalize disagreement where regions share material points. A single
global landmark field cannot express every such prior.

Use corresponding, independently authorized examples for statistical fitting. Keep the
sample mean, centred modes and their scale distinct. Evaluate the geometric constraints
on the reconstructed output, report the residual and test held-out examples. A single
asset cannot determine a population distribution. See
[The Space of Human Body Shapes](https://grail.cs.washington.edu/projects/digital-human/pub/allen03space.html)
and [Deformation Transfer for Triangle Meshes](https://people.csail.mit.edu/sumner/research/deftransfer/).

For every edit, compare the actual stored positions in a common frame. Check the shape
keys, attachments, joint locations and coarser representations that depend on them.
Test a failing operation halfway through the assembly as well as a successful operation.

### Implementation after the baseline

The [assembly guide](ASSEMBLIES.md) covers the shared field, regional modes, measurement
constraints and persistent surface bindings. The [assembly regression tests](../checks/test_assembly.py)
use synthetic geometry. In the nested insert test, translating only the inner part causes a
crossing and leaves the original coordinates intact. Translating both parts in a shared
core retains the gap. The saved [sleeve example](../examples/assembly.py) checks that a band
and a reduced mesh remain attached after two separate fits and a reload.

These checks cover specific mesh edits. Evaluating a character population, calibrating
joint drivers and generating hair or material detail require separate inputs and tests.

## Face and body shape representation

A neutral mesh, its detail levels, a model of correlated shape variation and a rendered appearance are separate pieces. [Epic's DNA documentation](https://dev.epicgames.com/documentation/metahuman/metahuman-dna-rig-definition-and-rig-operation) describes independent geometry and weights per level of detail. The [Body Params documentation](https://dev.epicgames.com/documentation/metahuman/metahuman-creator-body-params-tool-in-unreal-engine?application_version=5.8) describes correlated measurements and pinning. An individual exported mesh cannot recover a population distribution. The public solver uses only original math and inputs supplied to the command. No vendor runtime, geometry, training examples or fitted character coefficients are included.

For a section perpendicular to a limb, local frame or product axis, write the planar contour as a sum of sine and cosine pairs in normalized arclength. The first pair traces an ellipse. Higher pairs describe deviations from it. The section command reports approximation error at three resolutions. Each closed ring needs its own series. The split between a palm and several fingers is a connectivity change which a single widening section cannot express.

A useful modelling workflow is to solve landmark relationships first, check the cross-sections, add loops around features that need independent detail, and solve clearance against adjacent layers. A texture normal can change illumination while leaving the outline and physical clearance unchanged. Modelling the eyelid and globe as separate interacting surfaces makes these checks explicit.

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
| Packaging relied on the existing installation manifest. | Require every tracked shape module during archive creation and document the matching sparse checkout. |

## Verification on this Windows build

- The installed test suite passed 52 tests. The [head sweep](../checks/shape_sweep.py) tested 64 seeds, all-zero, all-minimum and all-maximum controls. Every head had one connected component with 46,839 vertices and 46,837 quads, consistent winding, no open edges, no detected degenerate triangles and no detected nonadjacent self-intersections or eye crossings. The closest head-vertex to eye-surface sample was 0.205 mm across this set.
- The median generation time in that sweep was 102.0 ms. Generation includes the head, neck and two eye objects. The worker was already open. Measurements exclude diagnostics, saving and rendering. Performance depends on the machine and build.
- In a separate ten-seed comparison the median was 198.2 ms before the batched computation and 101.8 ms afterwards. The vertex and polygon-loop buffers for the three meshes matched byte for byte per seed.
- A mechanical housing built from three stations retained its 944 quads through a symmetric anchored edit. The measured cube section returned the expected spans and perimeter. A GLB export and reimport of the neutral head returned three meshes. Keep the Blender file for quad editing because GLB uses triangles.

## Additional geometry tests

The [constraint tests](../checks/test_constraints.py) exercise both successful and rejected operations through the installed CLI. Unequal boundary joins in the guide and test suite, curved endpoint derivatives, a wall bent below its minimum, two camera types, a recessed outline with the same convex hull, a pinned chain, a learned correlation and closed orbital loops cover different failure modes. The guide and automated tests use independent synthetic inputs.

In the [two-mask example](../examples/shape_solve.py), a radius-one sphere fitted to 512 × 512 masks reached 0.316 pixels combined RMS from 18.28 pixels in two iterations. Its measured spans were 2.305, 1.703 and 2.412 for targets of 2.3, 1.7 and 2.4. These are errors in a controlled test. They do not establish reconstruction accuracy from uncalibrated photos. A second contour test with an inward curve reduced the centre widths from 2.0 to 1.635 and 1.662 for a target of 1.64.

Offsetting a whole orbital selection traced its rectangular outer transition. The ridge option located the strongest closed bend 15 rows in, then cut two closed loops of 115 and 120 edges around the lid. The resulting surface had 46,978 quads, 48 triangles and 46 five-sided faces. A stepped mechanical collar and the procedural lip region exercise the same logic. The topology check found no boundary edges, inconsistent winding, degeneracies or non-adjacent triangle intersections. A separate sweep across eight seeds tested both orbital groups and the lips, for 24 cuts with two offsets each. Two early cuts had a near-zero-area triangle at a corner. Reusing nearby vertices and sharing the area floor between construction and audit fixed the issue. All 24 passed the repeated checks with a maximum offset adjustment below 0.00084 mm. A symmetry test deformed the face and both eye meshes together and checked both gaps.
