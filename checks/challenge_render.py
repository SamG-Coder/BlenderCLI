# SPDX-License-Identifier: GPL-2.0-or-later
"""Time each final scene in its original Blender build and in a fresh CLI worker."""
import json
from pathlib import Path
from statistics import median
import os
import subprocess
import time

root = Path(__file__).resolve().parents[1]
folder = root / "out/challenge"
clock = time.perf_counter


def cli_render(path):
    with subprocess.Popen([root/"install/blender.exe", "--stream"], cwd=root, stdin=-1, stdout=-1) as p:
        def request(cmd, *args):
            p.stdin.write((json.dumps({"cmd": cmd, "args": args})+"\n").encode())
            p.stdin.flush()
            msg = json.loads(p.stdout.readline())
            if not msg["ok"]:
                raise RuntimeError(msg)
            return msg["result"]
        request("open", str(path/"car.blend"))
        config = request("eval", "[bpy.context.scene.cycles.samples, bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y, bpy.context.scene.render.resolution_percentage]")
        assert config == [16,1536,1024,100], config
        times = []
        for i in range(4):
            start = clock()
            request("render", str(path/"auto.png"))
            times.append(round((clock()-start)*1000, 3))
        device = request("get", "scene.cycles.device")
        p.stdin.close()
        assert p.wait() == 0
    return dict(auto_ms=times, warm_ms=median(times[1:]), device=device)


def cpu_render(path, key):
    code = """import bpy, time, os
from pathlib import Path
s = bpy.context.scene
s.render.filepath = os.environ["CAR_PNG"]
s.cycles.device = "CPU"
s.cycles.denoising_use_gpu = False
s.render.use_persistent_data = False
t = time.perf_counter()
bpy.ops.render.render(write_still=True)
Path(os.environ["CAR_MS"]).write_text(str((time.perf_counter()-t)*1000))
"""
    # Use the legacy Python switches for both to preserve manual CPU settings.
    exe = root/"install/blender.exe" if key == "direct" else os.getenv("STOCK_BLENDER","D:/Blender/blender.exe")
    output = path / "cpu-ms.txt"
    env = dict(os.environ, CAR_MS=str(output), CAR_PNG=str(path/"cpu.png"))
    with (path/"cpu.log").open("wb") as log:
        subprocess.run([exe,"-b","--factory-startup",path/"car.blend","--python-exit-code","1",
                        "--python-expr",code], stdout=log,stderr=log,check=True,env=env,timeout=180)
    return round(float(output.read_text()),3)


if __name__ == "__main__":
    results = {}
    for key in ("direct","normal"):
        path = folder / key
        row = cli_render(path)
        row["cpu_ms"] = cpu_render(path, key)
        print(key, row, flush=True)
        results[key] = row
        (folder/"renders.json").write_text(json.dumps(results,indent=2))
