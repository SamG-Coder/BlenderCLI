# SPDX-License-Identifier: GPL-2.0-or-later
"""Measure RGB errors between independent render executions without modifying images."""
from PIL import Image
import json
import numpy as np
from case_files import case_dir

folder = case_dir()


def read(path):
    with Image.open(path) as image:
        assert image.size == (1536, 1024)
        return np.asarray(image.convert("RGB"),dtype=np.float32)


def diff(a, b):
    d = np.abs(a-b)
    return {"mean":round(float(d.mean()),4),"p99":float(np.percentile(d,99)),"maximum":float(d.max())}


report = {}
for key in ("normal", "direct"):
    base = folder/key
    original = read(base/"final.png")
    cpu = read(base/"cpu.png")
    gpu = read(base/"auto.png")
    report[key] = dict(cpu_to_auto=diff(cpu,gpu),
                       final_to_cpu=diff(original,cpu),
                       final_to_auto=diff(original,gpu))
    if (folder/(key+"-on-direct-gpu.png")).exists():
        regenerated = read(folder/(key+"-on-direct-gpu.png"))
        report[key]["saved_to_regenerated"] = diff(gpu,regenerated)
print(report)
(folder/"pixels.json").write_text(json.dumps(report,indent=2))
