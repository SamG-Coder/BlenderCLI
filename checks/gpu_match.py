# SPDX-License-Identifier: GPL-2.0-or-later
"""Rebuild both scripts and compare four matched GPU renders on each Blender version."""
from pathlib import Path
import json
import os
from statistics import median
import subprocess

from case_files import case_dir, root

folder = case_dir()
stock = os.getenv("STOCK_BLENDER", "D:/Blender/blender.exe")
commands = {
    "normal": [stock, "-b", "--factory-startup", "--python-exit-code", "1", "-P"],
    "direct": [root / "install/blender.exe", "run"],
}
driver = Path(__file__).with_name("gpu_match_driver.py")
data = {}
for model in ("normal", "direct"):
    for build in (commands if model == "direct" else reversed(commands)):
        key = model+"-on-"+build
        output = folder / (key+"-gpu.json")
        env = dict(os.environ, CAR_PATH=str(folder/model), CAR_TIMES=str(output), CAR_BUILD=build)
        with (folder/(key+"-gpu.log")).open("wb") as f:
            subprocess.run([*commands[build], driver], env=env, cwd=root, stdout=f, stderr=f,
                           timeout=180, check=True)
        entry = json.loads(output.read_text())
        data[key] = dict(entry, warm_ms=median(entry["times_ms"][1:]))
        print(key, data[key], flush=True)
        (folder / "matched.json").write_text(json.dumps(data, indent=2))
