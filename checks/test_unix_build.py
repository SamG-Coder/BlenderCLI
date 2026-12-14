# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise external SDK preparation offline using a tiny local Git fixture."""
import os
from pathlib import Path
import platform
import shutil
import subprocess
import tempfile
import unittest


HOSTS = {("Darwin", "arm64"): "macos_arm64", ("Linux", "x86_64"): "linux_x64"}


@unittest.skipUnless((platform.system(), platform.machine()) in HOSTS and shutil.which("git-lfs"),
                     "Unix build host with Git LFS")
class UnixBuild(unittest.TestCase):
    def test_external_sdk(self):
        host = HOSTS[platform.system(), platform.machine()]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            work = root / "external drive"
            source = root / "source"
            sdk = root / "sdk"
            env = {k: v for k, v in os.environ.items() if not k.startswith(("BLENDERCLI_", "GIT_"))}
            env.update(HOME=str(root), BLENDERCLI_WORK_DIR=str(work),
                       PATH=str(root) + os.pathsep + env["PATH"])

            def git(repo, *args):
                return subprocess.check_output(
                    ["git", "-C", repo, "-c", "user.name=Tester", "-c", "user.email=test@example.org",
                     *args], env=env, text=True).strip()

            for repo in (source, sdk):
                repo.mkdir()
                git(repo, "init", "-q")
            (sdk / "python").mkdir()
            (sdk / "python/version").write_text("first")
            git(sdk, "add", "python/version")
            git(sdk, "commit", "-qm", "Pinned")
            pin = git(sdk, "rev-parse", "HEAD")
            git(sdk, "commit", "--allow-empty", "-qm", "Newer")
            git(source, "config", "-f", ".gitmodules", f"submodule.lib/{host}.url", sdk.as_uri())
            git(source, "add", ".gitmodules")
            git(source, "update-index", "--add", "--cacheinfo", f"160000,{pin},lib/{host}")
            git(source, "commit", "-qm", "Pin host libraries")
            script = source / "cli/build-unix.sh"
            script.parent.mkdir()
            shutil.copyfile(Path(__file__).resolve().parents[1] / "cli/build-unix.sh", script)
            cmake = root / "cmake"
            cmake.write_text('#!/bin/sh\nprintf "%s\\n" "$TMPDIR" "$@"\n')
            cmake.chmod(0o755)
            cmd = ["bash", script, "--prepare", "-DTEST=ON"]
            for _ in range(2):
                result = subprocess.run(cmd, env=env, text=True, capture_output=True, timeout=60)
                self.assertEqual(result.returncode, 0, result.stderr)
                lines = result.stdout.splitlines()
                self.assertIn(str(work / "tmp"), lines)
                self.assertIn(str(work / f"build-{host}"), lines)
                self.assertIn(f"-DCMAKE_INSTALL_PREFIX={work}/install-{host}", lines)
                self.assertIn("-DTEST=ON", lines)
            clone = work / f"lib-{host}"
            self.assertEqual(git(clone, "rev-parse", "HEAD"), pin)
            git(clone, "checkout", "-q", "--detach", "origin/HEAD")
            mismatch = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=60)
            self.assertNotEqual(mismatch.returncode, 0)
            self.assertIn("Expected SDK", mismatch.stderr)
            self.assertEqual(git(clone, "rev-parse", "HEAD"), git(sdk, "rev-parse", "HEAD"))
