# SPDX-License-Identifier: GPL-2.0-or-later
"""Verify both the raw Apple Silicon install and the packaged launcher."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_cli import EXE, ROOT


@unittest.skipIf(EXE == ROOT / "cli/blender-app.sh", "Requires the native CLI")
@unittest.skipUnless(sys.platform == "darwin", "Apple Silicon release layout")
class MacRuntime(unittest.TestCase):
    def test_standalone_runtime(self):
        # The package launcher lives next to the app. An unstaged build runs directly.
        binary = EXE
        if EXE.parent.name != "MacOS":
            binary = EXE.parent / "BlenderCLI.app/Contents/MacOS/Blender"
        self.assertEqual(subprocess.check_output(["lipo", "-archs", binary]).strip(), b"arm64")
        resources = binary.parents[1] / "Resources"
        with tempfile.TemporaryDirectory() as folder:
            output = subprocess.check_output(
                [EXE, "exec", "import sys, _bl_cli, bl_shape",
                 "eval", "[bpy.app.background, bpy.app.binary_path, sys.dont_write_bytecode, sys.prefix, "
                 "_bl_cli.__file__, bl_shape.__file__]"],
                cwd=folder, timeout=120,
                env={"HOME": folder, "PATH": "/usr/bin:/bin", "TMPDIR": folder})
        start, paths = map(json.loads, output.splitlines())
        self.assertTrue(start["ok"])
        self.assertTrue(paths["ok"])
        background, executable, no_bytecode, *modules = paths["result"]
        self.assertTrue(background)
        self.assertTrue(no_bytecode)
        self.assertEqual(Path(executable).resolve(), binary)
        for path in modules:
            self.assertTrue(Path(path).resolve(strict=True).is_relative_to(resources), path)
        if EXE != binary:
            subprocess.run(["codesign", "--verify", "--deep", "--strict", binary.parents[2]],
                           check=True, timeout=120)
