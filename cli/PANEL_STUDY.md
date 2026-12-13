# Editing a glossy panel in BlenderCLI

## Constrained edit results

The [surface optimiser](SURFACES.md) runs on the same mesh. With a fixed 320 mm radius, each edit raises the same vertex by 8 mm along world Z. The two optimiser runs use two distant views, a 30 mm lock transition width and `detail=0.95`. The two named crease groups come from the swage lines in this vehicle’s construction chart. The vehicle geometry and group construction stay outside the general solver.

| Edit | Crown along X | Crown across Y | Ridge along X | Ridge across Y | Independent reflection metric | Largest crease movement, mm |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Unedited | 1.77 | 4.73 | 5.99 | 82.75 | 5.68 | 0 |
| Existing landmark fit | 4.20 | 10.36 | 5.97 | 82.88 | 11.87 | Unmeasured |
| Optimised | 3.34 | 7.97 | 5.96 | 81.16 | 8.77 | 0.306 |
| Optimised with crease locks | 3.11 | 9.52 | 6.05 | 82.28 | 9.81 | 0 |

The independent measurements use the 80 mm windows described below. For a third observer and stripe (0.8, 0.6, 0), the reflection metric is the RMS Frobenius norm of the stripe-coordinate Hessian on the sampled crown, in m⁻². The diagnostic uses centred differences on a regular ray grid, independent of the solver’s neighbourhoods. The locked result reduced the crown rates by 25.8% and 8.2% and the reflection metric by 17.3% compared with the original fit. Longitudinal ridge variation rose 1.3%. The unedited crown remains smoother than either lift. These numbers assess one controlled edit. They do not measure resemblance to a production car.

All 478 rim vertices, 176 named crease vertices and 9,114 vertices outside the radius retained their positions in the locked result. These sets overlap. The largest change in sampled wall distance was 0.22 micrometres. All 624 other mesh coordinate and transform hashes matched. The saved bonnet reopened with identical base coordinates and the evaluated wall audit found no nonadjacent triangle intersections. The original car file remained unchanged.

On a fresh checkout, build the vehicle from its Python source once. Skip this step if you already have the fixture. It replaces the model and report in `out/cars/huracan`.

~~~powershell
.\install\blender.exe examples/cars/huracan/model.py --views
~~~

Run the edit and generate the chart from the checkout root.

~~~powershell
.\install\blender.exe checks/bonnet_optimize.py --render
python checks/show_panel.py --optimized
~~~

These commands write an editable copy, a Cycles render, validation data and an interactive chart under `out/surface-optimizer`. The surface commands and automated tests run independently of the vehicle example.

## Original investigation

Give an agent a named panel with real boundaries, then let it constrain where the panel can move and measure the change in its reflections. The most useful next algorithm is a **constrained surface edit with a penalty on curvature variation**. A second priority is keeping neighbouring surfaces compatible wherever a join is intended to be smooth.

The orange Huracán EVO exposes two separate issues. The original script drew a seam on two large body meshes, so there was no independent lid to select. The fleet script constructs the lid, wings, scuttle and front apron as distinct meshes. Separately, a round trip through single-precision world coordinates introduced a small error outside the edited region. Both issues are reproducible. Neither establishes a general inability to edit curved surfaces in the CLI.

## Controlled edit

The fleet model contains 1,175 objects, 621,851 evaluated vertices, 1,151,210 evaluated triangles and four wheel groups. The saved vehicle has no lights, cameras or image files. The lid carries a live Solidify modifier. With the lid hidden, three vertical rays hit the luggage well instead of a second painted skin. Its origin is at the hinge.

I ran the same BlenderCLI Python fitting code in the local 5.4.0 Alpha CLI and stock 5.2.1 LTS in background mode. Stock Blender warned that the input came from a newer version. Each process used a separate output copy. The test fits one vertex near (1.815, 0, 0.66) m upward by 8 mm with a 230 mm support radius and mesh validation enabled.

| Quantity | BlenderCLI | Stock Blender with the same fitting code |
| --- | ---: | ---: |
| Bonnet control vertices | 13,464 | 13,464 |
| Evaluated vertices | 26,928 | 26,928 |
| Vertices moving more than 0.1 μm | 2,089 | 2,089 |
| Measured handle lift, mm | 8.0000013 | 8.0000013 |
| Largest movement of 478 boundary vertices after the fix, mm | 0 | 0 |
| Largest change after saving and reopening, mm | 0 | 0 |
| Other mesh objects with unchanged coordinates and transforms | 624 | 624 |

Cross-process comparison of all three position arrays, before, after and evaluated after reload, gave a maximum absolute difference of zero. This isolates the execution path for this edit. Both processes ran the same mathematics. It is not a comparison of two independent solvers or of every Blender operator.

Before the correction the final hinge-transformed mesh showed up to 0.0000596 mm of unintended boundary movement in both applications. That is much too small to explain the visible bonnet issue. [MeshState.stage](../scripts/modules/bl_shape/deform.py) now applies inverse-linear world displacements to original local coordinates in double precision before committing Blender floats. A test checks the untouched coordinates bit for bit.

## Surface measurements

The [fairness command](../scripts/modules/bl_shape/variation.py) casts parallel rays from an oriented rectangle onto evaluated geometry. It estimates the first three derivatives along two families of planar sections. This uses a separable least-squares cubic fit on a regular grid, following the principle of [Savitzky and Golay, 1964](https://pubs.acs.org/doi/10.1021/ac60214a047). The use of local polynomial expansions for geometric measurement is discussed in [Cazals and Pouget, 2005](https://doi.org/10.1016/j.cagd.2004.09.004).

For a section height h(x), write p = h′, q = h″, r = h‴ and a = 1 + p². Signed curvature is κ = q / a^(3/2), and ds = √a dx. Differentiating gives the arc-length rate

    dκ/ds = r/a² − 3p q²/a³

The table reports √(Σ (dκ/ds)² Δs / Σ Δs), in m⁻². A circular arc has constant nonzero curvature and zero variation. This distinction is critical for bodywork. Flattening a curved panel is one way to reduce curvature, but a constant-radius arc is already steady. The command measures two specified directions. [Moreton and Séquin, 1992](https://people.eecs.berkeley.edu/~sequin/PAPERS/SIGGR92_MVC_MVS.pdf) address the harder, nonlinear surface design problem using curvature variation. The section measure here is a diagnostic, not their complete surface functional.

The original scene was rotated 180° about Z to match the fleet coordinate frame. Each scan covers longitudinal X from 1.500 to 2.035 m. The central region covers Y from 0.015 to 0.165 m. The ridge region covers Y from 0.195 to 0.415 m. The same coordinates were used on all surfaces. The windows exclude the shut gap, the centre seam and the immediate rolled edges. The 5 mm grid uses a 17-sample window spanning 80 mm. The ends of each window are excluded from derivative reporting.

| Surface | Crown along X | Crown across Y | Ridge along X | Ridge across Y |
| --- | ---: | ---: | ---: | ---: |
| Original studio geometry | 1.69 | 1.07 | 6.06 | 192.29 |
| Revised fleet geometry | 1.77 | 4.73 | 5.99 | 82.75 |
| Existing fit, 8 mm lift over 230 mm | 6.38 | 12.19 | 5.99 | 82.76 |
| Existing fit, 8 mm lift over 320 mm | 4.20 | 10.36 | 5.97 | 82.88 |
| Disk trial, 8 mm lift over 230 mm | 5.79 | 12.48 | 5.99 | 82.84 |
| Disk trial, 8 mm lift over 320 mm | 3.47 | 8.64 | 5.93 | 82.28 |

The revised ridge has 57.0% less crosswise variation. The centre has more. With a 2.5 mm grid and the same physical window, the crosswise ridge measurements are 198.20 and 85.18, a 57.0% reduction again. At 60 mm and 100 mm windows the reductions are 61.2% and 52.4%. Magnitudes depend on scale. Oversampling a mesh cannot recover geometry finer than its triangles.

A deliberate ridge and a dent can both have high curvature variation. The geometry, design intent and topology changed between model versions. No measured factory surface is available for comparison, so the percentages do not measure accuracy against the real vehicle. The edit trials control the base mesh, handle lift and pinned rim separately from that design comparison.

## What the papers add to the source audit

| Priority | Present in the inspected source | Capability to add and acceptance test |
| --- | --- | --- |
| 1. Edit inside a protected region | [LandmarkField](../scripts/modules/bl_shape/geometry.py) uses a compact Wendland C² kernel and interpolation constraints. Blender’s [mesh fairing API](../source/blender/blenkernel/BKE_mesh_fair.hh) exposes position and tangency depths. Its [implementation](../source/blender/blenkernel/intern/mesh_fair.cc) uses uniform then Voronoi vertex weights with uniform loop weights. | Offer an optional higher-order displacement solve on irregular regions. Lock the rim and feature lines, constrain derivatives and fit handle targets. Benchmark equal displacement and equal support against the current field. Reject inversions and report unintended movement. See [Botsch and Kobbelt, 2004](https://www.cs.toronto.edu/~jacobson/seminar/botsch-and-kobbelt-2004.pdf). |
| 2. Inspect and optimise highlights | [Differential measurements](../scripts/modules/bl_shape/metrics.py) already fit a symmetric tangent map from a normal field. The new grid scan adds a scale-dependent derivative. | Add a multi-view reflection-line objective with protected creases, sample confidence and local editing handles. Check held-out lighting directions as well as the fitted ones. [Tosun et al., 2007](https://cragl.cs.gmu.edu/reflline/) describe editing through reflection-line objectives. [Rusinkiewicz, 2004](https://gfx.cs.princeton.edu/pubs/Rusinkiewicz_2004_ECA/curvpaper.pdf) describes mesh-based estimation of curvatures and their derivatives. |
| 3. Match continuous patches | Blender evaluates [NURBS surfaces](../source/blender/blenkernel/intern/curve.cc) in BKE_nurb_makeFaces. The CLI constructs Coons patches and [quintic strips](../scripts/modules/bl_shape/interpolation.py) with estimated transverse endpoint curvature. | Solve curve network compatibility at junctions. Along a smooth seam compare position error, the angle between tangent planes, and both second fundamental forms in a common tangent frame. Report a worst location and separate tolerances. See [Zheng, Wang and Liang, 1992](https://archive.ymsc.tsinghua.edu.cn/pacm_download/53/499-jZ-G2.pdf) and [Curve networks compatible with G² surfacing, 2012](https://doi.org/10.1016/j.cagd.2011.10.003). |
| 4. Maintain panel separation | [Welding](../scripts/modules/bl_shape/seams.py) connects corresponding boundaries. [Shell and layer checks](../scripts/modules/bl_shape/layers.py) support wall separation. Blender also has mesh Booleans and bevels. | Keep a shared trim curve for both sides of a gap. Update parent surfaces, cutbacks, folded returns and attachment points together. Check clearance over a hinge sweep. A physical shut line must remain separate. See [Marussig and Hughes, 2018](https://pmc.ncbi.nlm.nih.gov/articles/PMC6209080/). |
| 5. Fit interior shape cues | [Image fitting](../scripts/modules/bl_shape/reference.py) operates on projected contours and masks. Cameras and landmarks already constrain shape. | Add calibrated surface normals, measured profiles or controlled reflection observations to separate shape and appearance where silhouettes agree. One front reference leaves the rear underdetermined. See [NeRO, 2023](https://arxiv.org/abs/2305.17398) for one multiview approach. |

This inventory concerns the inspected Blender kernel, modelling operations and BlenderCLI commands in this checkout. Third-party add-ons, external CAD kernels and custom node graphs may supply related functionality. No claim of universal absence is implied.

## Trial displacement and reflection plots

The standard single-handle falloff is w(r) = (1−r)⁴(1+4r) inside the unit radius. The experiment also uses a radial trial function derived for this comparison from the flat two-dimensional equation Δ³w = 0 away from the handle. Set w(0) = 1 and w(1) = w′(1) = w″(1) = 0. In the radial basis 1, r², r⁴ and r⁴ log r, these conditions give

    w(r) = 1 − 4r² + 3r⁴ − 4r⁴ log r     for 0 < r < 1

The limiting value at zero is 1 and the exterior value is 0. Both trials use the same 3D chord distance divided by the support radius. On an actual curved bonnet this is a trial weight, not the solution of a surface PDE. It has no claimed positive definiteness for multiple handles. At 320 mm it reduced the two crown measurements by about 17% compared with the current fit. At 230 mm crosswise variation increased slightly. It stays in the experiment. The production fit keeps its existing kernel.

The reflection chart derives N from the fitted slopes, normalises it and uses R = 2(N·V)N − V with V proportional to (0.70, −0.26, 0.67). The interactive bands are contours of a projection of R under an ideal distant striped environment. These are plots in panel coordinates. They omit camera perspective, shadowing, other objects, material roughness and paint. They never modify the vehicle.

## Reproduce locally

The historical comparison below also uses an earlier studio model at `out/lamborghini_agent/Huracan_EVO.blend`. That local file is excluded from the repository. The constrained edit above only needs the included Python generator. Run from the checkout with matching installed Python modules.

~~~powershell
python checks/test_fairness.py
.\install\blender.exe checks/bonnet_probe.py
D:\Blender\blender.exe -b --factory-startup --python-exit-code 1 -P checks/bonnet_probe.py
.\install\blender.exe checks/panel_study.py
python checks/show_panel.py
~~~

The two edit processes write separate copies and position arrays to `out/panel-study`. The study writes `results.json`, `reflections.npz` and `index.html`. The input vehicle stays unchanged. The [shape guide](SHAPES.md) describes how to inspect another model.
