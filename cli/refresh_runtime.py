# SPDX-License-Identifier: GPL-2.0-or-later
"""Package a command-layer release using a previously verified native runtime."""

import argparse
import hashlib
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tempfile
import zipfile

ROOT = Path(__file__).resolve().parents[1]
# This revision incorporates the two Apple-only native changes shipped in the
# v0.3.0 Mac patch. Both guarded changes are inactive on Linux and Windows.
NATIVE_TREE = "99dbfe6511cc767032a3b55b11685351f0109845"
NATIVE_BUILD = "e42ae2ca134d63772b77d38b08f76cb343263b9c"
ARCHIVES = {
    ("Windows", "amd64"): ("windows-x64", "e91adb580d7e907e7ffbefd68e0559cfda2beab493f5fe567d27a21232999bf9"),
    ("Linux", "x86_64"): ("linux-x64", "ee0e4d7ace2f47eae8b8b18d40bda1939b266759b45c3a50a4ba129dfbf5c048"),
    ("Darwin", "arm64"): ("macos-arm64", "b8914b11aef4665f89ca167877f2efdab8d8a55b4f66b87961b1e4d65f384950"),
}
DOCS = ("AGENTS.md", "README.md", "LICENSE", "COPYING", "AUTHORS", "DISTRIBUTION.md")
MODULES = ("scripts/modules/_bl_cli.py", "scripts/modules/bl_shape")


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def can_refresh(path):
    return (path in DOCS or path == MODULES[0] or
            (path.startswith(MODULES[1] + "/") and path.endswith(".py")) or
            path.startswith(("cli/", "checks/", "examples/", "doc/license/", ".github/workflows/")))


def check_native_tree(revision):
    changes = git("diff", "--no-renames", "--name-only", "-z", NATIVE_TREE, revision)
    blocked = [p for p in changes.decode().split("\0") if p and not can_refresh(p)]
    if blocked:
        raise RuntimeError("Rebuild the native runtime. Changes outside the CLI layer: " + ", ".join(blocked))


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def install_files(stage, revision, modules, windows):
    """Materialize only the approved, tracked files from the specified commit."""
    names = git("ls-tree", "-r", "--name-only", "-z", revision, "--",
                *DOCS, "cli", "doc/license", "examples", *MODULES)
    paths = [s for s in names.decode().split("\0") if s and not s.startswith("examples/comparisons/")]
    # Use committed blobs directly. Untracked add-ons and local assets never enter the package.
    batch = "".join(f"{revision}:{p}\n" for p in paths).encode()
    data = subprocess.check_output(["git", "cat-file", "--batch"], cwd=ROOT, input=batch)
    cursor = 0
    for name in paths:
        end = data.index(b"\n", cursor)
        _, kind, size = data[cursor:end].split()
        if kind != b"blob":
            raise ValueError(name)
        cursor = end + 1
        content = data[cursor:cursor + int(size)]
        cursor += len(content) + 1
        if content.startswith(b"version https://git-lfs.github.com/spec/"):
            raise ValueError("Missing LFS content " + name)
        if name.startswith("scripts/modules/"):
            dest = modules / name.removeprefix("scripts/modules/")
        elif windows and name == "LICENSE":
            dest = stage / "LICENSE.txt"
        else:
            dest = stage / name
            if windows and name in ("README.md", "DISTRIBUTION.md"):
                content = content.replace(b"(LICENSE)", b"(LICENSE.txt)")
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(content)
        if dest.suffix == ".sh":
            dest.chmod(0o755)


def stage_runtime(stage, kind, revision, tag, checksum):
    mac = kind == "macos-arm64"
    win = kind == "windows-x64"
    app = stage / "BlenderCLI.app"
    runtime = app / "Contents/Resources" if mac else stage
    modules = runtime / "5.4/scripts/modules"
    if not (modules / "_bl_cli.py").is_file() or not (stage / "REVISION.txt").read_text().startswith(NATIVE_BUILD):
        raise RuntimeError("Unexpected runtime layout or native build")
    # These paths are inside the private temporary extraction of the pinned archive.
    for folder in (modules / "bl_shape", stage / "examples", stage / "cli"):
        if folder.is_symlink() or stage.resolve() not in folder.resolve(strict=True).parents:
            raise ValueError(folder)
        shutil.rmtree(folder)
    install_files(stage, revision, modules, win)
    native = NATIVE_BUILD + (" plus the v0.3.0 Metal patch" if mac else "")
    (stage / "REVISION.txt").write_text(
        f"{revision}\nhttps://github.com/SamG-Coder/BlenderCLI/releases/tag/{tag}\n"
        f"Native executable built from {native}\nBase v0.3.0 archive SHA-256 {checksum}\n",
        encoding="utf-8")
    launcher = ".\\blender.exe" if win else "./blender"
    (stage / "START-HERE.txt").write_text(
        f"BlenderCLI {tag} for {kind}\n\nExtract the entire package. Run only trusted code.\n"
        f"{launcher} help\n{launcher} shape help\n{launcher} examples/surface_tools.py out/panel.blend\n"
        f"{launcher} open out/panel.blend validate export out/panel.glb\n\n"
        "See AGENTS.md for modelling checks, cli/PLATFORMS.md for native builds, and "
        "DISTRIBUTION.md for source and notices. REVISION.txt records both source revisions.\n",
        encoding="utf-8")
    if not win:
        build = "BUILD-MACOS.txt" if mac else "BUILD-LINUX.txt"
        (stage / build).write_text(
            f"BlenderCLI {tag} for {kind}\nUse BlenderCLI-{tag}-source.zip and cli/PLATFORMS.md.\n"
            "The platform changes are included. No extra patch is required.\n"
            "See cli/README.md for archive refresh instructions and REVISION.txt for native provenance.\n",
            encoding="utf-8")
    if mac:
        for name in ("macos-headless.patch", "package-macos.sh", "blender"):
            (stage / name).unlink(missing_ok=True)
        app.rename(stage / "Blender.app")
        subprocess.run(["bash", stage / "cli/package-macos.sh", stage,
                        stage / "cli/BlenderCLI.png", tag[1:]], check=True)
    if not any((stage / directory / "license.md").is_file() for directory in ("license", "licenses")):
        raise RuntimeError("Missing dependency notices")


def package(tag, archive, output):
    if not re.fullmatch(r"v[0-9]+\.[0-9]+\.[0-9]+", tag):
        raise ValueError("Expected a numeric release tag such as v0.4.0")
    kind, checksum = ARCHIVES[platform.system(), platform.machine().lower()]
    revision = git("rev-parse", "HEAD").decode().strip()
    check_native_tree(revision)
    if digest(archive) != checksum:
        raise ValueError("Base archive does not match the published v0.3.0 SHA-256")
    win = kind == "windows-x64"
    name = f"BlenderCLI-{tag}-{kind}"
    output.mkdir(exist_ok=True, parents=True)
    target = output / (name + (".zip" if win else ".tar.xz"))
    if target.exists():
        raise FileExistsError(target)
    with tempfile.TemporaryDirectory(prefix="blendercli-") as temp:
        stage = Path(temp) / name
        if win:
            with zipfile.ZipFile(archive) as package:
                package.extractall(stage)
        else:
            subprocess.run(["tar", "-xJf", archive, "-C", temp], check=True)
            (Path(temp) / ("BlenderCLI-v0.3.0-" + kind)).rename(stage)
        stage_runtime(stage, kind, revision, tag, checksum)
        if win:
            with zipfile.ZipFile(target, "x", zipfile.ZIP_DEFLATED, compresslevel=7) as package:
                for path in sorted(stage.rglob("*")):
                    if path.is_file():
                        package.write(path, path.relative_to(stage).as_posix())
        else:
            env = {**os.environ, "COPYFILE_DISABLE": "1", "XZ_OPT": "-T2 -6"}
            subprocess.run(["tar", "-cJf", target.resolve(), "-C", temp, name], env=env, check=True)
    print(digest(target), target.name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("tag")
    parser.add_argument("archive", type=Path, help="Verified v0.3.0 release archive for this host")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    package(args.tag, args.archive, args.output)
