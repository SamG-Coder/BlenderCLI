# SPDX-License-Identifier: GPL-2.0-or-later
"""Build the editable character using BlenderCLI in a fresh process."""

import argparse
from pathlib import Path

import bpy
from parts import boots, hands, outfit, portrait, sleeves, trousers


def clear_browser_paths():
    """Keep local user directories out of the distributed Blender workspace."""
    for screen in bpy.data.screens:
        for area in screen.areas:
            for space in area.spaces:
                if space.type == "FILE_BROWSER" and space.params:
                    # Blender saves the entire buffer, including bytes after a shorter path.
                    space.params.directory = b"/" * len(space.params.directory)
                    space.params.directory = b"//"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Directory for the new .blend")
    parser.add_argument("--head", action="store_true", help="Build the portrait study only")
    args = parser.parse_args()
    out = args.output.resolve() / ("portrait-study.blend" if args.head else "character.blend")
    if out.exists():
        parser.error(f"{out} already exists. Choose a fresh output directory.")
    out.parent.mkdir(parents=True, exist_ok=True)

    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.length_unit = "METERS"
    portrait.build()
    if not args.head:
        trim = outfit.Trim()
        outfit.build(trim)
        sleeves.build(trim)
        hands.build()
        trousers.build(trim)
        boots.build(trim)
    bpy.context.view_layer.update()
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 2400
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 40
    scene.cycles.use_denoising = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    clear_browser_paths()
    if "FINISHED" not in bpy.ops.wm.save_as_mainfile(filepath=str(out), check_existing=True):
        raise RuntimeError(f"Could not save {out}")
    print(out, len(scene.objects), "objects")


if __name__ == "__main__":
    main()
