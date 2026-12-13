# SPDX-License-Identifier: GPL-2.0-or-later
"""Cross-surface diagnostics for visible skin, cuffs, eyerims and boot quarter clearances."""

import json
from pathlib import Path

import bpy
import numpy as np
from bl_shape.audit import evaluated, tree

scene = bpy.context.scene
out = Path(bpy.data.filepath).parent
pairs = [
    ("Trousers •", ("Boot upper", "Boot quarter", "Counter", "Boot tongue", "Cap toe", "Hand •")),
    ("Hand •", ("Sleeve ", "Cuff ", "Cargo flap", "Cargo gusset", "Trousers •")),
    ("Collar • folded", ("Jacket •", "Sleeve ", "Head •", "Crew neck")),
    ("Head •", ("Cornea ", "Sclera ", "Collar • folded", "Jacket •")),
    ("Jacket •", ("Hand •", "Sleeve ")),
]
report = []


def names(prefix):
    return [x.name for x in scene.objects if x.type == "MESH" and x.name.startswith(prefix)]


for focus, targets in pairs:
    for src in names(focus):
        with evaluated(src) as (_, v, t):
            surf = tree(v, t)
            for dst in names(targets):
                with evaluated(dst) as (_, xyz, tri):
                    hit = surf.overlap(tree(xyz, tri))
                    row = {"source": src, "target": dst, "pairs": len(hit)}
                    if hit:
                        cells = xyz[tri[np.asarray(hit)[:, 1]]].mean(axis=1) * 1000
                        row["minimum"] = cells.min(axis=0).round(2).tolist()
                        row["maximum"] = cells.max(axis=0).round(2).tolist()
                        print(json.dumps(row))
                    report.append(row)
(out / "surface-contacts.json").write_text(json.dumps(report, indent=2))
