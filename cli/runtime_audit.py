# SPDX-License-Identifier: GPL-2.0-or-later
"""Inventory Windows native dependencies without loading them. Standard library only."""

import argparse
import json
import mmap
import os
import struct
import uuid
from collections import defaultdict
from filecmp import cmp
from pathlib import Path
from xml.etree import ElementTree

# A short reviewed allowlist. Absence from an import table alone never permits removal.
AUXILIARY = {
    "epoxy-0.dll": "OpenGL dispatch. Retain when the OpenGL backend is enabled.",
    "sdl3.dll": "SDL audio/window backend. Retain when SDL is enabled.",
    "jolt.dll": "SDK includes Jolt. No consumer of the Jolt target in this build.",
    "libgmpxx.dll": "Unused GMP C++ runtime. Exact arithmetic still imports the GMP C library.",
    "openexrutil.dll": "Unused EXR tools. Keep OpenEXR, OpenEXRCore, Iex, IlmThread and Imath.",
}


def imports(path):
    """Read DLL names from the PE32/PE32+ import and delay-import directories."""
    with path.open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:

        def read(fmt, pos):
            return struct.unpack_from("<" + fmt, data, pos)[0]

        header = read("I", 60)
        if data[:2] != b"MZ" or data[header : header + 4] != b"PE\0\0":
            raise ValueError(f"Invalid PE file {path}")
        opt = header + 24
        magic = read("H", opt)
        if magic == 0x20B:
            base, table = read("Q", opt + 24), opt + 112
        elif magic == 0x10B:
            base, table = read("I", opt + 28), opt + 96
        else:
            raise ValueError(f"Unknown PE format in {path}")
        start = opt + read("H", header + 20)
        sections = [
            struct.unpack_from("<III", data, start + i * 40 + 12) for i in range(read("H", header + 6))
        ]

        def offset(rva):
            for address, length, raw in sections:
                if address <= rva < address + length:
                    return raw + rva - address
            raise ValueError(f"Invalid import address in {path}")

        names = set()
        for index, stride, field in ((1, 20, 12), (13, 32, 4)):
            if read("I", table - 4) <= index:
                continue
            rva, size = struct.unpack_from("<II", data, table + index * 8)
            if not rva:
                continue
            pos = offset(rva)
            for address in range(pos, min(pos + size, len(data)), stride):
                name = read("I", address + field)
                if not name:
                    break
                if index == 13 and not (read("I", address) & 1):
                    name -= base
                begin = offset(name)
                end = data.find(b"\0", begin, begin + 1024)
                if end < 0:
                    raise ValueError(f"Invalid import name in {path}")
                names.add(data[begin:end].decode("ascii").lower())
        return names


def reachable(graph, roots):
    result = set()
    pending = list(roots)
    while pending:
        name = pending.pop()
        if name not in result:
            result.add(name)
            pending.extend(graph.get(name, ()))
    return result


def inventory(root):
    shared = root / "blender.shared"
    manifest = ElementTree.parse(shared / "blender.shared.manifest")
    installed = {row.attrib["name"].lower() for row in manifest.findall(".//{*}file")}
    libraries = {p.name.lower(): p for p in shared.glob("*.dll")}
    missing = installed - libraries.keys()
    if missing:
        raise ValueError(f"Missing manifest libraries {sorted(missing)}")

    graph = defaultdict(set)
    users = defaultdict(set)
    rows = []
    paths = [p for p in root.rglob("*") if p.suffix.lower() in {".dll", ".exe", ".pyd"} and p.is_file()]
    for p in sorted(paths):
        name = p.name.lower()
        # Upgrades may have stale DLLs. They must never satisfy a release check.
        if p.parent == shared and name in AUXILIARY and name not in installed:
            continue
        deps = imports(p)
        graph[name].update(deps)
        for dll in deps:
            users[dll].add(name)
        rows.append(
            {"path": p.relative_to(root).as_posix(), "bytes": p.stat().st_size, "imports": sorted(deps)}
        )
    if "blender.exe" not in graph:
        raise ValueError("blender.exe missing")
    required = {key: sorted(users[key]) for key in AUXILIARY.keys() - installed if users[key]}
    if required:
        raise ValueError(f"Restore required DLLs with -DWITH_CLI_FULL_RUNTIME=ON: {required}")
    main = reachable(graph, ["blender.exe"])
    extensions = reachable(graph, [name for name in graph if name.endswith(".pyd")])
    gltf = reachable(graph, [name for name in graph if name.startswith("bf_intern_")])
    plugins = reachable(
        graph, [name for name in graph if name.startswith(("openimagedenoise_device_", "ur_"))]
    )
    for row in rows:
        p = Path(row["path"])
        name = p.name.lower()
        if name in graph["blender.exe"]:
            why = "Direct"
        elif name in main:
            why = "Transitive"
        elif name in extensions:
            why = "Python extension" if name.endswith(".pyd") else "Python dependency"
        elif name in gltf:
            why = "glTF plug-in"
        elif name in plugins:
            why = "Denoiser / compute loader"
        elif name in AUXILIARY and not users[name]:
            why = "Conditional"
        else:
            why = "Retain for review"
        row.update(reason=why, consumers=sorted(users[name]))
    return rows


def share_python(root):
    """Preserve both DLL search paths. Atomic replacement or leave both files alone."""
    saved = 0
    for nested in root.glob("[0-9]*.[0-9]*/python/bin/python3*.dll"):
        version = nested.relative_to(root).parts[0].split(".")
        if len(version) != 2 or not all(part.isdecimal() for part in version):
            continue
        if not nested.resolve().is_relative_to(root.resolve()):
            continue
        main = root / nested.name
        if not main.is_file() or main.is_symlink() or nested.is_symlink() or nested.samefile(main):
            continue
        if not cmp(nested, main, shallow=False):
            continue
        temp = nested.with_name(nested.name + "." + uuid.uuid4().hex)
        try:
            os.link(main, temp)
            try:
                os.replace(temp, nested)
                saved += main.stat().st_size
            finally:
                temp.unlink(missing_ok=True)
        except OSError:
            # Unsupported filesystem or a Python interpreter has the destination open.
            continue
    return saved


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--install", action="store_true", help="share byte-identical Python DLLs")
    args = parser.parse_args()
    rows = inventory(args.root)
    if args.install:
        print(f"Additional Python storage saved: {share_python(args.root)} bytes")
    if args.json:
        args.json.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf8")
    else:
        shared = [r for r in rows if r["path"].startswith("blender.shared/")]
        print(f"Validated {len(rows)} PE files, {len(shared)} shared DLLs")
        if not args.install:
            for row in shared:
                print(f"{row['path']:53} {row['bytes']:10}  {row['reason']}")


if __name__ == "__main__":
    main()
