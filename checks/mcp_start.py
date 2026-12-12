# SPDX-License-Identifier: GPL-2.0-or-later
"""Only run in the disposable stock Blender process launched by compare.py."""
import bpy
import os
from pathlib import Path
import sys
import time

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "out/blender-mcp"))
import addon

port, flag = sys.argv[-2:]
addon.register()
addon._blendermcp_unregister_auto_start()
if bpy.app.timers.is_registered(addon._addon_update_check_on_startup):
    bpy.app.timers.unregister(addon._addon_update_check_on_startup)

server = addon.BlenderMCPServer("127.0.0.1", int(port))
if "BENCH_POLL_MS" in os.environ:
    # Change just the next-poll delay on this disposable server instance.
    drain = server._drain_timer

    def poll():
        interval = drain()
        return None if interval is None else float(os.environ["BENCH_POLL_MS"]) / 1000

    server._drain_timer = poll
server.start()
if not server.running:
    raise RuntimeError("MCP listener could not start")
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.use_save_prompt = False
deadline = time.monotonic() + 360


def watch():
    if not Path(flag).exists() or time.monotonic() > deadline:
        server.stop()
        bpy.ops.wm.quit_blender()
        return None
    return .5


bpy.app.timers.register(watch, persistent=True)
Path(flag).write_text("ready")
