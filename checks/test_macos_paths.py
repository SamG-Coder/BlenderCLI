# SPDX-License-Identifier: GPL-2.0-or-later
"""Check that an alias outside a macOS install can still locate Resources."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from test_cli import EXE, ROOT


@unittest.skipIf(EXE == ROOT / "cli/blender-app.sh", "Requires the native CLI")
@unittest.skipUnless(sys.platform == "darwin", "macOS executable paths")
class MacPaths(unittest.TestCase):
    def test_external_symlink(self):
        with tempfile.TemporaryDirectory(prefix="café ") as folder:
            # Test the executable even when BLENDERCLI_EXE selects the packaged shell launcher.
            command = [EXE, "eval", "bpy.app.binary_path"]
            binary = Path(json.loads(subprocess.check_output(command, timeout=120))["result"])
            for target in {EXE, binary}:
                with self.subTest(target=target):
                    alias = Path(folder) / target.name
                    alias.symlink_to(target)
                    link = Path(folder) / "linked cli"
                    link.symlink_to(alias.name)
                    output = subprocess.check_output(
                        [link, "eval", "bpy.app.binary_path"], cwd=folder, timeout=120)
                    self.assertEqual(Path(json.loads(output)["result"]), binary)
                    link.unlink()
                    alias.unlink()
