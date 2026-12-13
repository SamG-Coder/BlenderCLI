# SPDX-License-Identifier: GPL-2.0-or-later
"""Pack a tested Windows install and corresponding tracked build source. Python 3.11+."""

import argparse
import os
import re
import subprocess
import sys
from hashlib import file_digest
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("tag")
parser.add_argument("--character-dir", type=Path, help="Also package the reviewed Character 01 output")
args = parser.parse_args()
character = args.character_dir.resolve() if args.character_dir else None
os.chdir(root)
tag = args.tag
if not re.fullmatch("v[0-9]+[.][0-9]+[.][0-9]+(-[a-z0-9.]+)?", tag):
    sys.exit("Expected a release tag such as v0.1.0")
name = "BlenderCLI-" + tag
out = root / "out" / name
out.mkdir(exist_ok=True, parents=True)


def git(*args):
    return subprocess.check_output(["git", *args]).decode("utf8").strip()


if git("status", "--porcelain", "--untracked-files=no"):
    sys.exit("Commit tracked edits before packaging")
rev = git("rev-parse", "HEAD")


def add(z, p, arcname=None):
    if p.is_symlink():
        raise ValueError(p)
    with p.open("rb") as file:
        if file.read(42).startswith(b"version https://git-lfs.github.com/spec/"):
            raise RuntimeError("Missing LFS content " + str(p))
    z.write(p, arcname or p.as_posix())


files = git("ls-files", "-z").strip("\0").split("\0")
fixture_data = set(git("lfs", "ls-files", "-n").splitlines())
paths = []
revision = rev + "\nhttps://github.com/SamG-Coder/BlenderCLI/releases/tag/" + tag + "\n"
if character:
    # Only the reviewed deliverables belong in this optional download. Exclude logs and drafts.
    dest = out / (name + "-character-01.zip")
    with ZipFile(dest, "w", ZIP_DEFLATED, compresslevel=7) as z:
        z.writestr("REVISION.txt", revision)
        add(z, Path("LICENSE"), "LICENSE.txt")
        add(z, Path("doc/license/GPL-license.txt"))
        for file in files:
            if file.startswith("examples/character-01/") and file.endswith((".py", ".md")):
                add(z, Path(file), file.removeprefix("examples/character-01/"))
        for asset in (
            "character.blend",
            "reference.png",
            "reference-prompt.txt",
            "audit.json",
            "surface-contacts.json",
            "full.png",
            "portrait.png",
            "three.png",
            "back.png",
            "hand.png",
            "boot.png",
        ):
            add(z, character / asset, asset)
    paths.append(dest)
    print(dest, dest.stat().st_size, flush=True)
for kind in ["source", "windows-x64"]:
    dest = out / (name + "-" + kind + ".zip")
    with ZipFile(dest, "w", ZIP_DEFLATED, compresslevel=7) as z:
        z.writestr("REVISION.txt", revision)
        if kind == "windows-x64":
            # Avoid capturing files from a developer's local addon or Python directories.
            for row in Path("build/install_manifest.txt").read_text().splitlines():
                p = Path(row).resolve().relative_to((root / "install").resolve())
                if p.suffix.lower() in (".lib", ".exp", ".pdb", ".pyc", ".cmd") or "__pycache__" in p.parts:
                    continue
                if any(s in p.parts for s in ["smartgrass", "smarthuman", "procthreetree"]):
                    continue
                if p.name == "readme.html":
                    continue
                if p.as_posix() in z.NameToInfo:
                    continue
                z.write(root / "install" / p, p.as_posix())
            shape_modules = [
                "5.4/" + path
                for path in files
                if path.startswith("scripts/modules/bl_shape/") and path.endswith(".py")
            ]
            for required in [
                "blender.exe",
                "license/license.md",
                "5.4/scripts/modules/_bl_cli.py",
                "python313.dll",
                *shape_modules,
            ]:
                if required not in z.NameToInfo:
                    raise ValueError("Missing " + required)
        for file in files:
            if file.startswith(("lib/", "examples/comparisons/")) or (
                file.startswith("tests/") and file in fixture_data
            ):
                continue
            p = Path(file)
            if (
                kind == "source"
                or file in ("README.md", "AGENTS.md", "LICENSE", "COPYING", "AUTHORS", "DISTRIBUTION.md")
                or file.startswith(("doc/license/", "examples/", "cli/"))
            ):
                if file in z.NameToInfo:
                    continue
                if kind == "windows-x64" and file == "LICENSE":
                    z.write(p, "LICENSE.txt")
                elif kind == "windows-x64" and file in ("README.md", "DISTRIBUTION.md"):
                    z.writestr(file, p.read_text(encoding="utf8").replace("(LICENSE)", "(LICENSE.txt)"))
                else:
                    add(z, p)
        names = {s.casefold() for s in z.namelist()}
        parents = {d.as_posix().casefold() for s in z.namelist() for d in Path(s).parents}
        if len(names) != len(z.namelist()) or names & parents:
            raise ValueError("Windows file name collision: " + str(names & parents))
    paths.append(dest)
    print(dest, dest.stat().st_size, flush=True)
with (out / "SHA256SUMS.txt").open("w", encoding="ascii", newline="\n") as sums:
    for path in paths:
        with path.open("rb") as archive:
            sums.write(file_digest(archive, "sha256").hexdigest() + "  " + path.name + "\n")
