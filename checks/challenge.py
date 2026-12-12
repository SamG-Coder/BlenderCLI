# SPDX-License-Identifier: GPL-2.0-or-later
"""Rebuild both independent car scripts in both applications, one process at a time."""
from pathlib import Path
from statistics import median
import subprocess
import os
import json
import time

root = Path(__file__).resolve().parents[1]
folder = root / "out/challenge"
stock = os.getenv("STOCK_BLENDER", "D:/Blender/blender.exe")
commands = {
    "normal": [stock, "-b", "--factory-startup", "--python-exit-code", "1", "-P"],
    "direct": [root / "install/blender.exe", "run"],
}
result = {}
for i in range(4):
    for model in ("normal", "direct"):
        for key in (commands if i % 2 == 0 else reversed(commands)):
            tag = model+"-on-"+key
            mask = i == 0 and key == model
            report = folder / (tag+"-current.json")
            env = dict(os.environ, CAR_PATH=str(folder/model), CAR_RESULT=str(report),
                       CAR_MASK="yes" if mask else "no")
            with (folder/(tag+".log")).open("ab") as log:
                started = time.perf_counter()
                p = subprocess.run([*commands[key], root/"checks/challenge_driver.py"], cwd=root,
                                   stdout=log, stderr=log, env=env, timeout=120)
                ms = round((time.perf_counter()-started)*1000,3)
            if p.returncode:
                raise RuntimeError(f"{tag} failed. See {tag}.log")
            data = json.loads(report.read_text())
            if not i:
                result[tag] = dict(metadata=data, build=[], lifetime=[])
                print(tag,data,flush=True)
            else:
                result[tag]["build"].append(data["build_ms"])
                result[tag]["lifetime"].append(ms)
for tag, entry in result.items():
    print(tag,median(entry["build"]),median(entry["lifetime"]))
(folder/"timings.json").write_text(json.dumps(result,indent=2))
