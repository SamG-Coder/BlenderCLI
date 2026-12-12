# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare regenerating a car with revising it in a single live CLI process."""
import json
from pathlib import Path
import statistics
import subprocess
from time import perf_counter


def bench(root, name):
    folder = root / "out" / name
    model = folder / "direct/model.py"
    with subprocess.Popen([root/"install/blender.exe", "--stream"], stdin=-1, stdout=-1,
                          cwd=root) as worker:
        log = []
        def call(cmd, *args):
            request = dict(id=len(log), cmd=cmd, args=args)
            worker.stdin.write((json.dumps(request)+"\n").encode())
            worker.stdin.flush()
            reply = json.loads(worker.stdout.readline())
            if not reply["ok"]:
                raise RuntimeError(reply)
            log.append(dict(cmd=cmd, ms=reply["ms"]))
            return reply["result"]

        call("run", str(model))
        lens = call("get", "scene.camera.data.lens")
        call("preview", str(folder/"warm.png"))
        rows = {}
        for route in ("live", "rebuild"):
            samples = []
            for i in (1, 2, 3):
                start = perf_counter()
                if route == "rebuild":
                    call("new")
                    call("run", str(model))
                call("set", "scene.camera.data.lens", lens+i)
                call("preview", str(folder/(route+str(i)+".png")))
                samples.append(round(1000*(perf_counter()-start), 3))
            rows[route] = samples
        call("checkpoint", "before")
        call("set", "scene.camera.data.lens", lens)
        call("checkpoint", "after")
        call("undo")
        assert abs(call("get", "scene.camera.data.lens") - (lens+3)) < .001
        call("redo")
        assert abs(call("get", "scene.camera.data.lens") - lens) < .001
        worker.stdin.close()
        assert worker.wait(timeout=20) == 0
    print(name, {r: statistics.median(v) for r, v in rows.items()})
    (folder/"iterations.json").write_text(json.dumps(dict(timings=rows, trace=log),indent=2))


if __name__ == "__main__":
    import sys
    bench(Path(__file__).resolve().parents[1], sys.argv[1] if len(sys.argv)>1 else "challenge")
