# SPDX-License-Identifier: GPL-2.0-or-later
"""Time complete JSONL requests from a client. Requires the example coupe and OptiX."""
from pathlib import Path
import json
import statistics
import subprocess
import time

root = Path(__file__).resolve().parents[1]
folder = root / "out/cycles"
folder.mkdir(exist_ok=True, parents=True)
clock = time.perf_counter


def run(backend):
    t0 = clock()
    with subprocess.Popen([root / "install/blender.exe", "--stream"], cwd=root, stdin=-1, stdout=-1) as p:
        def call(cmd, *args):
            start = clock()
            p.stdin.write((json.dumps({"cmd": cmd, "args": args})+"\n").encode())
            p.stdin.flush()
            msg = json.loads(p.stdout.readline())
            if not msg["ok"]:
                raise RuntimeError(msg)
            return round((clock()-start)*1000, 3)
        call("open", "out/coupe.blend")
        call("set", "scene.cycles.samples", 8)
        call("set", "scene.render.resolution_percentage", 60)
        if backend != "default":
            call("cycles", backend)
        times = [call("render", str(folder / (backend + "_first.png")))]
        ready = round((clock()-t0)*1000, 3)
        for i in range(1, 8):
            call("set", "scene.camera.data.lens", 62 + i)
            times.append(call("render", str(folder / f"{backend}_lens_{62+i}.png")))
        p.stdin.close()
        assert p.wait(timeout=30) == 0
        return dict(launch_to_first=ready, ms=times, changed_median=statistics.median(times[1:]))


if __name__ == "__main__":
    data = {key: run(key) for key in ("scene", "default", "optix")}
    print(data)
    (folder/"worker.json").write_text(json.dumps(data, indent=2))
