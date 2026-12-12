# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare stock MCP, direct CLI, and MCP stdio to CLI using identical Python payloads."""
import asyncio
from contextlib import asynccontextmanager
import json
import os
from pathlib import Path
import socket
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
OUT = ROOT / "out"
STOCK = Path(os.environ.get("STOCK_BLENDER", "D:/Blender/blender.exe"))
CLI = ROOT / "install/blender.exe"
clock = time.perf_counter
os.environ.update(DISABLE_TELEMETRY="1", BLENDER_MCP_DISABLE_TELEMETRY="1",
                  MCP_DISABLE_TELEMETRY="1", BLENDER_HOST="127.0.0.1")


@asynccontextmanager
async def connection(mode, folder, log):
    if mode == "direct":
        proc = await asyncio.create_subprocess_exec(CLI, "--stream", stdin=-1, stdout=-1, stderr=log)

        async def request(code):
            proc.stdin.write((json.dumps({"cmd": "script", "args": [code]})+"\n").encode())
            await proc.stdin.drain()
            result = json.loads(await asyncio.wait_for(proc.stdout.readline(), 120))
            if not result["ok"]:
                raise RuntimeError(result)
            return result["result"]

        try:
            yield request
        finally:
            proc.stdin.close()
            await proc.wait()
        return
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    proc = None
    flag = folder / "active"
    try:
        if mode in {"stock", "poll"}:
            with socket.socket() as test:
                test.bind(("127.0.0.1", 0))
                port = test.getsockname()[1]
            os.environ["BLENDER_PORT"] = str(port)
            flag.write_text("starting")
            env = dict(os.environ, BLENDER_USER_RESOURCES=str(folder),
                       BLENDER_USER_CONFIG=str(folder/"config"))
            if mode == "poll":
                env["BENCH_POLL_MS"] = "1"
            startup = subprocess.STARTUPINFO()
            startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startup.wShowWindow = 0
            proc = subprocess.Popen([STOCK, "--factory-startup", "--disable-autoexec",
                                     "--python-exit-code", "1", "-P", ROOT/"checks/mcp_start.py",
                                     "--", str(port), str(flag)], env=env, stdout=log, stderr=log,
                                    startupinfo=startup)
            deadline = clock() + 45
            while flag.read_text() != "ready":
                if proc.poll() is not None or clock() > deadline:
                    raise RuntimeError("Stock Blender MCP failed to start, check the log")
                await asyncio.sleep(.05)
            args = ["-m", "blender_mcp.server"]
        else:
            args = [str(ROOT/"checks/cli_mcp.py")]
        params = StdioServerParameters(command=sys.executable, args=args,
                                       env={k: v for k, v in os.environ.items()
                                            if k.startswith(("BLENDER_", "MCP_")) or k == "DISABLE_TELEMETRY"})
        async with stdio_client(params, errlog=log) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()

                async def request(code):
                    reply = await asyncio.wait_for(session.call_tool("execute_blender_code", {"code":code}),120)
                    value = reply.content[0].text
                    prefix = "Code executed successfully: "
                    if reply.isError or not value.startswith(prefix):
                        raise RuntimeError(value)
                    return value[len(prefix):]
                yield request
    finally:
        flag.unlink(missing_ok=True)
        if proc:
            try:
                proc.wait(timeout=12)
            except subprocess.TimeoutExpired:
                proc.terminate()
                proc.wait()


CLEAN = """import bpy
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
for col in list(bpy.data.collections):
    bpy.data.collections.remove(col)
bpy.data.orphans_purge(do_recursive=True)
"""
SCORE = """
import json, hashlib, math
scene=bpy.context.scene
deps=bpy.context.evaluated_depsgraph_get()
items=[]
verts=faces=0
for obj in sorted(scene.objects, key=lambda o:o.name):
    if obj.type != 'MESH': continue
    ev=obj.evaluated_get(deps)
    m=ev.to_mesh()
    assert not m.validate(clean_customdata=False), obj.name
    verts+=len(m.vertices)
    faces+=len(m.polygons)
    assert len(m.polygons)>0
    bounds=[tuple(round(v,4) for v in (ev.matrix_world @ Vector(p))) for p in ev.bound_box]
    items.append((obj.name, len(m.vertices),len(m.polygons),bounds,obj.active_material.name))
    ev.to_mesh_clear()
tires=[o for o in scene.objects if o.name.startswith('Tire')]
print(json.dumps(dict(objects=len(scene.objects),meshes=len(items),vertices=verts,faces=faces,
  wheels=len(tires),contact=[round(min((o.matrix_world @ Vector(p)).z for p in o.bound_box),4) for o in tires],
  signature=hashlib.sha256(json.dumps(items).encode()).hexdigest())))
"""


async def bench(mode, rounds, variant):
    tag = mode + "-" + variant
    data = {"mode":mode,"variant":variant}
    with tempfile.TemporaryDirectory(dir=OUT) as td, open(OUT/(tag+".log"), "w", encoding="utf8") as log:
        start = clock()
        async with connection(mode, Path(td), log) as send:
            data["version"] = (await send("import bpy; print(bpy.app.version_string)")).strip()
            data["ready_ms"] = (clock()-start)*1000
            print(tag,"ready",data["version"],round(data["ready_ms"],1),flush=True)
            async def timed(label, code, n):
                times = []
                for i in range(n):
                    t = clock()
                    output = await send(code)
                    times.append(round((clock()-t)*1000,4))
                data[label] = times
                print(label,round(statistics.median(times),3),flush=True)
                return output
            await timed("ping_ms","print(42)",min(20,rounds*5))
            await timed("edit_ms","import bpy; bpy.context.scene.frame_set(2);print(bpy.context.scene.frame_current)",min(12,rounds*4))
            await timed("batch_ms","import bpy\nfor i in range(20): bpy.context.scene.frame_set(i+1)\nprint(bpy.context.scene.frame_current)",rounds)
            code = (ROOT/"examples/car.py").read_text()
            if variant not in {"baseline", "optimized", "data", "manifold"}:
                raise ValueError(variant)
            setup = CLEAN + f"\nCAR_STRATEGY = {variant!r}\n" + code
            timed_code = "import time\nt0=time.perf_counter()\n"+setup+"\nprint((time.perf_counter()-t0)*1000)"
            data["model_ms"], data["inside_ms"] = [], []
            for i in range(rounds):
                t = clock()
                value = await send(timed_code)
                data["model_ms"].append(round((clock()-t)*1000,3))
                data["inside_ms"].append(round(float(value.strip().splitlines()[-1]),3))
            print("car",data["model_ms"],data["inside_ms"], flush=True)
            data["model"] = json.loads((await send("import bpy\nfrom mathutils import Vector\n"+SCORE)).splitlines()[-1])
            print(data["model"],flush=True)
            if rounds > 1:
                render = f"""import bpy
s=bpy.context.scene
s.render.resolution_percentage=60
s.cycles.samples=8
s.render.filepath={str(OUT/(tag+'.png'))!r}
bpy.ops.render.render(write_still=True)
"""
                await timed("render_ms",render,2)
                await timed("save_ms",f"import bpy; bpy.ops.wm.save_as_mainfile(filepath={str(OUT/(tag+'.blend'))!r},check_existing=False,copy=True)",1)
    (OUT/(tag+".json")).write_text(json.dumps(data,indent=2))


if __name__ == "__main__":
    asyncio.run(bench(sys.argv[1], int(sys.argv[2]), sys.argv[3]))
