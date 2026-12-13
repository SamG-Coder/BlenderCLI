# SPDX-License-Identifier: GPL-2.0-or-later
"""Packaging safeguards. Run via unittest discover from a source checkout."""

import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from test_cli import EXE, ROOT

sys.path.insert(0, str(ROOT / "cli"))
import runtime_audit as audit


class Runtime(unittest.TestCase):
    def test_shared_storage_preserves_paths_and_mismatch(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            nested = root / "5.4/python/bin"
            nested.mkdir(parents=True)
            for p in (nested, root):
                (p / "python313.dll").write_bytes(b"same")
            (root / "python3.dll").write_bytes(b"012")
            (nested / "python3.dll").write_bytes(b"345")
            with patch.object(audit.os, "link", side_effect=OSError):
                self.assertEqual(audit.share_python(root), 0)
            saved = audit.share_python(root)
            if saved:
                self.assertEqual(saved, 4)
                self.assertTrue((nested / "python313.dll").samefile(root / "python313.dll"))
            self.assertEqual(audit.share_python(root), 0)
            self.assertEqual((nested / "python3.dll").read_bytes(), b"345")
            self.assertEqual((nested / "python313.dll").read_bytes(), b"same")

    def test_import_guard_rejects_stale_files(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            shared = root / "blender.shared"
            shared.mkdir()
            manifest = shared / "blender.shared.manifest"
            manifest.write_text(
                '<assembly xmlns="urn:schemas-microsoft-com:asm.v1"><file name="other.dll"/></assembly>'
            )
            (root / "blender.exe").touch()
            (shared / "jolt.dll").touch()
            with self.assertRaisesRegex(ValueError, "Missing manifest"):
                audit.inventory(root)
            (shared / "other.dll").touch()
            (root / "third.pyd").touch()
            with (
                patch.object(
                    audit, "imports", side_effect=lambda p: {"jolt.dll"} if p.suffix == ".pyd" else set()
                ),
                self.assertRaisesRegex(ValueError, "third.pyd"),
            ):
                audit.inventory(root)

    @unittest.skipUnless(sys.platform == "win32", "Windows release layout")
    def test_installed_imports(self):
        rows = audit.inventory(EXE.parent)
        files = {row["path"].lower(): row for row in rows}
        self.assertIn("python313.dll", files["blender.exe"]["imports"])
        self.assertIn("gmp-10.dll", files["blender.exe"]["imports"])
        self.assertIn("blender.shared/openexr.dll", files)
        self.assertIn("blender.shared/bf_intern_draco_bridge.dll", files)
        self.assertIn("blender.shared/openimagedenoise_device_cpu.dll", files)
