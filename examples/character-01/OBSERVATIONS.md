# Character 01 review

A single modelling run on 13 December 2026 used the project guide and one generated full-body reference. The first complete figure took about 11 minutes. Review and revisions brought the session to about 19 minutes. The artist received early feedback on the eyes, beard and ear seam and a diagnostic for the head. Later passes were observed without intervention. This run cannot isolate the effect of the guide.

## What the saved scene establishes

| Check | Result |
| --- | --- |
| Width × depth × height | 0.649 × 0.424 × 1.824 m, lowest point at Z = 0 |
| Scene contents | 165 meshes, 234 bevelled curves and 38 strand objects across 10 collections |
| Evaluated meshes | 1,103,253 vertices and 1,100,938 faces, excluding curve tessellation |
| Hair and fine detail | 95,052 individual strand curves |
| Mesh checks | No reported self-intersections, degenerate triangles, wire edges, unused vertices, overfull edges or inconsistent edge directions |
| Selected contacts | 57 directed checks, including reversed pairs. The collar and each sleeve overlap the jacket at their joins. |

The contact checks omit most object pairs, individual hairs and thread paths. Compare the final [generator](character.py) and [check scripts](README.md#interpret-the-checks) with the model in the optional ZIP. The construction uses `bl_shape.head.Surface`, profile interpolation, smoothing and mesh utilities. The [assembly example](https://github.com/SamG-Coder/BlenderCLI/blob/v0.3.0/examples/assembly.py) exercises the six assembly commands separately.

## What changed during the study

- **Face.** The first head was a closed surface. A triangle test still found 2,514 self-intersecting pairs. Corrections at the ear roots, neck base and eye margins cleared the crossings. The four selected eye-to-head checks were clear in the saved result.
- **Hands and footwear.** The first whole-body audit detected six crossings in the right hand. Leather also protruded through the hems. After the hand and boot corrections, a stance change exposed eight more crossings at the sole and welt. Revising the end caps cleared those pairs.
- **Bounds.** One draft measured 3.659 m tall using object bounds. Measuring evaluated vertices and strand points gave 1.828 m for that same draft. A bevelled welt curve had a reported height of 2.009 m and a tessellated height of 0.01044 m. This discrepancy is why the verifier samples geometry.
- **Appearance.** The jacket panels, seams, hardware and laces read clearly. The uniform eyes, beard edge, nails and upright pose still look stylised. A manual comparison of widths relative to total height gave 31.8% at the upper arms versus 28.2% in the reference and 24.5% at the cargo pockets versus 21.4%. Camera and pose differences limit these comparisons.

## Follow-up tests for BlenderCLI

1. Measure a rotated, scaled assembly with bevelled curves and strands. Compare the extrema with evaluated coordinates, identify the responsible objects and record how strand radius affects the result.
2. Specify which garment interfaces may overlap and which need clearance. Report unexpected crossings with object names and positions. Repeat after changing stance or subdivision.
3. Compare the face under matched cameras and lights. Check iris exposure, gaze, lid shape and jaw width alongside surface intersections.
4. Test whether binding can keep trim and stitches at a controlled offset when the jacket changes. Repeat on a trouser seam and a boot welt.
5. Test broad drape and local compression separately on a bent elbow and knee. Compare the straight sections for repetitive ridges.

For another guide-only trial, keep the reference, executable, cameras and time budget fixed. Let the artist work without mid-run feedback and record initial failures, repairs and remaining defects.
