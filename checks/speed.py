# SPDX-License-Identifier: GPL-2.0-or-later
"""Measure process lifetime and warm validation. Generate out/car.blend first."""
import json
from pathlib import Path
import statistics
import subprocess
import sys
from time import perf_counter

root = Path(__file__).resolve().parents[1]
exe = root / "install/blender.exe"
car = root / "out/car.blend"
large = root / "out/large.blend"
if not large.exists():
    subprocess.run([exe, "exec", "for i in range(20000): bpy.context.scene.collection.objects.link(bpy.data.objects.new(str(i),None))",
                    "save", large], check=True)
samples = {}
for label, args in (("probe_large", ["probe", large]), ("probe_car", ["probe", car]),
                    ("inspect", ["inspect"]), ("open_car", ["open", car, "inspect"])):
    def run():
        start = perf_counter()
        p = subprocess.run([exe, *args], check=True, stdout=subprocess.PIPE)
        ms = (perf_counter()-start)*1000
        result = json.loads(p.stdout.splitlines()[-1])["result"]
        n = len(result["blocks"]["objects"] if "blocks" in result else result["objects"])
        assert n == (20000 if label == "probe_large" else 0 if label == "inspect" else 174)
        return round(ms, 3)
    run()
    samples[label] = [run() for _ in range(7)]
with subprocess.Popen([exe, "--stream"], stdin=-1, stdout=-1) as proc:
    def request(cmd, *args):
        start = perf_counter()
        proc.stdin.write((json.dumps(dict(cmd=cmd, args=args))+"\n").encode())
        proc.stdin.flush()
        reply = json.loads(proc.stdout.readline())
        assert reply["ok"], reply
        return round((perf_counter()-start)*1000, 3)
    request("open", str(car))
    request("validate")
    samples["validate"] = [request("validate") for _ in range(21)]
    proc.stdin.close()
    assert proc.wait() == 0
print({k:statistics.median(v) for k,v in samples.items()})
(root / "out" / ("speed-"+sys.argv[1]+".json")).write_text(json.dumps(samples,indent=2))
