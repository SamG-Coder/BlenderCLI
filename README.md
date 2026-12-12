# BlenderCLR

BlenderCLR is a headless Blender fork for command-line modeling and rendering. Use a one-shot command or keep a JSON Lines worker alive across edits, previews and renders.

[Build and use the CLI](cli/README.md) · [Performance tests](cli/BENCHMARK.md) · [Cycles and hardware selection](cli/CYCLES.md) · [Vehicle comparisons](examples/comparisons/README.md)

![Coupe modeled through the direct CLI](examples/comparisons/challenge/direct/final.png)

After building, try these commands in PowerShell 7 from the checkout.

```powershell
$b = '.\install\blender.exe'
& $b help
& $b run examples/car.py validate save out/car.blend preview out/draft.png
& $b open out/car.blend render out/final.png
Get-Content examples/scene.jsonl | & $b --stream
```

The first Cycles render selects a compatible device. Use `cycles scene` before rendering to preserve manual settings. The worker runs trusted Python with the caller's permissions. Keep the input private.

## Source

The initial source snapshot is [Blender 5.4 Alpha at 233c5ae4](https://projects.blender.org/blender/blender/commit/233c5ae4e04cfa9c524bfba48445c7da0dc79cd1). The fork currently targets Windows x64. It retains Blender's core data and rendering systems. Interactive desktop tools and add-ons that require a window can be unavailable. The upstream resources below describe Blender.

Project Pages
-------------

- [Main Website](https://www.blender.org)
- [Reference Manual](https://docs.blender.org/manual/en/latest/index.html)
- [User Community](https://www.blender.org/community/)

Development
-----------

- [Build Instructions](https://developer.blender.org/docs/handbook/building_blender/)
- [Code Review & Bug Tracker](https://projects.blender.org)
- [Developer Forum](https://devtalk.blender.org)
- [Developer Documentation](https://developer.blender.org/docs/)


License
-------

Blender as a whole is licensed under the GNU General Public License, Version 3.
Individual files may have a different but compatible license.

See [blender.org/about/license](https://www.blender.org/about/license) for details.
