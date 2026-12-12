# SPDX-License-Identifier: GPL-2.0-or-later
"""Optional stdio MCP transport for comparing the same tool call over a CLI session."""
import json
from pathlib import Path
import subprocess
from mcp.server.fastmcp import FastMCP

server = FastMCP("Blender CLI benchmark")
exe = Path(__file__).resolve().parents[1] / "install/blender.exe"


@server.tool()
def execute_blender_code(code: str) -> str:
    """Execute trusted Python in Blender and return printed output."""
    proc.stdin.write(json.dumps({"cmd": "script", "args": [code]}) + "\n")
    proc.stdin.flush()
    reply = json.loads(proc.stdout.readline())
    if not reply["ok"]:
        raise RuntimeError(reply["error"])
    return "Code executed successfully: " + reply["result"]


if __name__ == "__main__":
    proc = subprocess.Popen([exe, "--stream"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                            text=True, encoding="utf-8")
    try:
        server.run()
    finally:
        proc.stdin.close()
        proc.wait(timeout=10)
