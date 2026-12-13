# Character 01

Build an editable clothed figure from procedural surfaces, curves and material nodes. The artist used one generated image of a fictional adult as a visual reference. The generator reads no images or external meshes. The back, profile and details hidden in the reference are interpretations.

**[Download the finished study](https://github.com/SamG-Coder/BlenderCLI/releases/download/v0.3.0/BlenderCLI-v0.3.0-character-01.zip)** to open `character.blend` directly. The ZIP also contains the reference and its prompt, six Cycles renders, two geometry reports and the source. The Windows and source packages include the scripts and this guide. See the [review notes](OBSERVATIONS.md) for the issues found during construction.

## Build and check the scene

Run in PowerShell 7 from the extracted Windows package or source checkout. Use a fresh output directory. The generator stops if the destination scene exists.

~~~powershell
$b = if ($env:BLENDERCLI_EXE) { $env:BLENDERCLI_EXE }
     elseif (Test-Path .\install\blender.exe) { '.\install\blender.exe' }
     else { '.\blender.exe' }
$example = 'examples/character-01'
$out = 'out/character-demo'
& $b "$example/character.py" $out
& $b open "$out/character.blend" validate run "$example/verify.py" run "$example/contacts.py"
~~~

If running from the optional character ZIP, set `$b` to the full path to BlenderCLI and `$example = '.'`. To build just the face and hair, run `& $b "$example/character.py" $out --head`. This writes `portrait-study.blend`.

The scene uses metres, Z up and a forward direction of −Y. The generator works in millimetres and converts at object creation. Ten collections separate head, eyes, facial hair, scalp, shirt, jacket, sleeves, hands, trousers and boots. The saved asset has no studio lights, camera or backdrop.

## Render the saved model

The [studio script](studio.py) creates a camera and lights for each view in memory. The commands below leave the saved scene untouched. For a fast check set `SCALE` to 25 and `SPP` to 4. These variables control resolution percentage and the maximum samples per pixel.

~~~powershell
$env:SCALE = '100'
foreach ($view in 'full', 'portrait', 'three', 'back', 'hand', 'boot') {
    $env:VIEW = $view
    $env:SPP = if ($view -in 'full', 'portrait') { '72' } else { '40' }
    & $b open "$out/character.blend" run "$example/studio.py" render "$out/$view.png"
}
~~~

Use `face`, `profile`, `quarter`, `jacket` or `pants` for additional close views. For the head-only file, use `portrait` or a face view.

## Where to edit

| Task | Source |
| --- | --- |
| Change the head shape, eye surfaces or skin colour | [Portrait](parts/portrait.py) and [surface details](parts/accents.py) |
| Adjust the swept hair and hairline | [Scalp and hair](parts/crop.py) |
| Edit materials, strand profiles or mesh helpers | [Geometry](parts/geometry.py) |
| Change the garment cut, seams, hardware and folds | [Jacket](parts/outfit.py), [sleeves](parts/sleeves.py) and [trousers](parts/trousers.py) |
| Edit finger shapes, nail plates, laces or tread | [Hands](parts/hands.py) and [boots](parts/boots.py) |

## Interpret the checks

[verify.py](verify.py) writes `audit.json` beside the opened file. It measures evaluated mesh and bevelled curve vertices and hair control points in world space. Strand radii are excluded. [contacts.py](contacts.py) writes `surface-contacts.json` there. Each row counts intersecting triangle pairs for a selected interface. For crossings, the reported extents cover the affected target triangle centres in millimetres.

This is a **static, high-density study**. The clothing covers areas without a complete underlying body. The folds are specific to the standing pose. There is no skeleton, skinning, baked texture set or game retopology. The separate jacket, collar and sleeve surfaces overlap at their joins.

The example scripts carry GPL-2.0-or-later headers. The optional download includes the project license. See the [distribution notes](https://github.com/SamG-Coder/BlenderCLI/blob/v0.3.0/DISTRIBUTION.md) for provenance and notices.
