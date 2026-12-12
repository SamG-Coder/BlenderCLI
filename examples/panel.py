# SPDX-License-Identifier: GPL-2.0-or-later
"""Build a rounded panel and save it to the optional output path."""
from pathlib import Path
import sys

import bpy

output = Path(sys.argv[1] if len(sys.argv) > 1 else "out/panel.blend").resolve()
output.parent.mkdir(parents=True, exist_ok=True)

bpy.ops.mesh.primitive_cube_add(size=1)
panel = bpy.context.object
panel.name = "Panel"
panel.dimensions = (3, 2, 1)
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

bevel = panel.modifiers.new("Round edges", "BEVEL")
bevel.width = 0.25
bevel.segments = 16

bpy.ops.wm.save_as_mainfile(filepath=str(output))
print(output)
