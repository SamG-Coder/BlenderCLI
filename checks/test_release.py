# SPDX-License-Identifier: GPL-2.0-or-later
"""Regression tests for the native reuse boundary. No archives or network needed."""

import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

source = Path(__file__).resolve().parents[1] / "cli" / "refresh_runtime.py"
spec = importlib.util.spec_from_file_location("refresh_runtime", source)
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)


class ReleaseTests(unittest.TestCase):
    def test_native_and_external_changes_require_rebuild(self):
        for path in ("source/creator/creator.cc", "scripts/modules/bl_shape/other.so",
                     "scripts/modules/other.py", "scripts/modules/_bl_cli.pyc",
                     "lib/linux_x64", "CMakeLists.txt", "build_files/config/build.cmake"):
            with self.subTest(path=path), patch.object(release, "git", return_value=path.encode() + b"\0"):
                with self.assertRaisesRegex(RuntimeError, "Rebuild the native runtime"):
                    release.check_native_tree("HEAD")

    def test_command_layer_update(self):
        changed = b"scripts/modules/_bl_cli.py\0scripts/modules/bl_shape/rails.py\0cli/SHAPES.md\0"
        with patch.object(release, "git", return_value=changed):
            release.check_native_tree("HEAD")

    def test_unverified_base_cannot_be_extracted(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            base = root / "old.zip"
            base.write_bytes(b"Unverified input")
            with patch.object(release, "check_native_tree"), patch.dict(
                release.ARCHIVES, {(release.platform.system(), release.platform.machine().lower()): ("windows-x64", "0" * 64)}
            ):
                with self.assertRaisesRegex(ValueError, "SHA-256"):
                    release.package("v0.4.0", base, root / "output")
                self.assertFalse((root / "output").exists())

    def test_local_examples_and_lfs_pointers_are_excluded(self):
        names = b"examples/comparisons/test.blend\0scripts/modules/bl_shape/test.py\0"
        data = b"version https://git-lfs.github.com/spec/v1\n"
        batch = f"abc blob {len(data)}\n".encode() + data + b"\n"
        with tempfile.TemporaryDirectory() as folder, patch.object(release, "git", return_value=names):
            root = Path(folder)
            with patch.object(release.subprocess, "check_output", return_value=batch) as run:
                with self.assertRaisesRegex(ValueError, "Missing LFS content"):
                    release.install_files(root, "HEAD", root / "modules", False)
                self.assertEqual(run.call_args.kwargs["input"], b"HEAD:scripts/modules/bl_shape/test.py\n")
            self.assertEqual(list(root.iterdir()), [])
