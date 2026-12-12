# SPDX-License-Identifier: GPL-2.0-or-later
"""Summarize existing benchmark outputs, without launching Blender."""
import json
from pathlib import Path
from statistics import median

root = Path(__file__).resolve().parents[1]
out = root / "out"
rows = []
reference = None
for variant in ("baseline", "optimized", "data", "manifold"):
    for mode in ("stock", "direct", "bridge", "poll"):
        if mode == "poll" and variant != "data":
            continue
        sample = json.loads((out / f"{mode}-{variant}.json").read_text())
        reference = reference or sample["model"]
        if sample["model"] != reference:
            raise ValueError(f"Geometry summary differs for {mode}-{variant}")
        row = [mode, variant, str(round(sample["ready_ms"], 1))]
        for metric in ("ping", "edit", "batch", "model", "inside", "render", "save"):
            row.append(str(round(median(sample[metric + "_ms"]), 3)))
        rows.append("| " + " | ".join(row) + " |")
print("\n".join(rows))
