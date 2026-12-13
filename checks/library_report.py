# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare clean Windows BlenderCLI installs and optional MSVC maps and Git LFS selections."""

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "cli"))
from runtime_audit import AUXILIARY, inventory

# Identify the feature which would need a real loading boundary before any DLL
# could be made optional. Import edges are measured on each invocation.
FEATURES = {
    "avcodec": "Audio and video codecs",
    "avdevice": "FFmpeg devices",
    "avfilter": "FFmpeg filters",
    "avformat": "Media containers",
    "avutil": "FFmpeg utilities",
    "aom": "AV1 codec",
    "swresample": "Audio resampling",
    "swscale": "Video scaling",
    "sndfile": "Audio files",
    "openal": "Audio device",
    "ceres": "Tracking and nonlinear solves",
    "embree": "Ray tracing",
    "gmp": "Exact geometry",
    "iex": "EXR exceptions",
    "ilmthread": "EXR threading",
    "imath": "Image and scene math",
    "opencolorio": "Color management",
    "openexr": "EXR image I/O",
    "openexrcore": "EXR data",
    "openjph": "JPEG 2000 / EXR",
    "openimageio": "Image I/O",
    "openimageio_util": "Image I/O support",
    "openimagedenoise": "Image denoising API",
    "openimagedenoise_core": "Denoiser core and weights",
    "opentime": "Timeline time values",
    "opentimelineio": "Timeline interchange",
    "openvdb": "Sparse volumes",
    "oslcomp": "OSL compiler",
    "oslexec": "OSL evaluation",
    "oslquery": "OSL shader metadata",
    "oslnoise": "OSL noise",
    "shaderc_shared": "Vulkan shader compilation",
    "sycl": "Embree and Intel compute",
    "tbb": "Parallel execution",
    "tbbmalloc": "Parallel allocator",
    "tbbmalloc_proxy": "Allocator interposition",
    "usd_ms": "USD and Hydra",
    "vulkan": "Vulkan loader",
}


def feature(name):
    if name in AUXILIARY:
        return AUXILIARY[name]
    if name.startswith("materialx"):
        return "MaterialX " + name[len("materialx") : -4]
    if name.startswith("openimagedenoise_device_"):
        return "Denoising on " + name.split("_")[-1][:-4].upper()
    if name.startswith("ur_"):
        return "Intel Unified Runtime"
    if any(k in name for k in ("ktx", "draco", "meshopt")):
        return "glTF compression"
    return FEATURES.get(re.sub(r"[-_.0-9]+$", "", name[:-4]), "Review consumer")


def link_contributions(path):
    """Estimate code only. Never attribute .bss, virtual section gaps or imports to code."""
    offsets = {}
    limits = []
    with path.open("rb") as file:
        for line in file:
            if not line.startswith(b" 0001:"):
                continue
            cols = line.split()
            start = int(line[6:14], 16)
            if len(cols) == 4 and cols[-1] == b"CODE":
                limits.append((start, start + int(cols[1].rstrip(b"H"), 16)))
            elif len(cols) >= 4 and len(cols[2]) == 16:
                label = cols[-1].split(b":")[0].decode("ascii", "replace")
                offsets.setdefault(start, label)
    if not limits or not offsets:
        raise ValueError(f"Expected MSVC .text in section 0001 of {path}")
    sizes = Counter()
    for begin, end in limits:
        positions = sorted(x for x in offsets if begin <= x < end)
        for pos, stop in zip(positions, positions[1:] + [end]):
            sizes[offsets[pos]] += stop - pos
    return sizes


def disposition(lib):
    if lib.endswith("_shaders"):
        return "Packed sources. See the build review."
    if lib.startswith("bf_editor_space_"):
        return "Keep space data, contexts and operators. Omit window callbacks."
    if lib in {"bf_editor_interface", "bf_editor_screen", "bf_windowmanager", "bf_editor_gizmo_library"}:
        return "Keep RNA, registration and operator dependencies. Audit callbacks individually."
    if lib.startswith("bf_editor_"):
        return "Keep editing operations and Python operator implementations."
    if lib == "bf_gpu":
        return "Keep Vulkan and offscreen execution. Share registration code."
    if lib in {"bf_rna", "bf_dna", "bf_blenloader", "bf_blenloader_core"}:
        return "Keep reflection, file schema and compatibility."
    if lib.startswith("bf_python"):
        return "Keep Python interface."
    if lib.startswith("bf_io_"):
        return "Keep format support. Candidate for a lazy importer/exporter boundary."
    if lib.startswith("cycles") or lib in {"bf_draw", "bf_render", "bf_freestyle", "bf_compositor"}:
        return "Keep render paths."
    if lib.startswith("bf_nodes"):
        return "Keep node declarations and execution."
    if lib.startswith("bf_"):
        return "Keep core implementation. No verified window-only boundary."
    if lib.startswith("extern_"):
        return "Keep external algorithm or platform adapter."
    return "Keep linked contribution. No verified independent removal."


def link_table(old, new):
    before, after = map(link_contributions, (old, new))
    yield "## Linked code"
    yield ""
    yield (
        "This table estimates .text bytes by distance to the next distinct symbol in the same MSVC "
        "code segment. Shared symbols are attributed to the first owner. Padding, compiler folding "
        "and import thunks affect attribution. These are neither archive sizes nor independent savings. "
        "The table includes system imports and standalone objects with code."
    )
    yield ""
    yield "| Library or object | Before B | After B | Action |"
    yield "|---|---:|---:|---|"
    for k in sorted(before.keys() | after.keys(), key=str.lower):
        yield f"| {k} | {before[k]:,} | {after[k]:,} | {disposition(k)} |"


def sdk_table(root, old, new):
    import hashlib

    values = []
    for listing in (old, new):
        groups = Counter()
        objects = {}
        for name in listing.read_text(encoding="utf8").splitlines():
            p = root / name
            with p.open("rb") as f:
                if f.read(42).startswith(b"version https://git-lfs.github.com/spec/"):
                    raise ValueError(f"Need materialized baseline SDK file {p}")
                f.seek(0)
                digest = hashlib.file_digest(f, "sha256").digest()
            objects[digest] = p.stat().st_size
            groups[name.split("/")[0]] += objects[digest]
        values.append((groups, sum(objects.values())))
    (before, a), (after, b) = values
    yield "## Windows SDK selection"
    yield ""
    yield (
        f"Unique LFS payload by SHA-256 changes from {a:,} to {b:,} bytes. "
        "Directory sizes below count each checkout path. Network overhead and files outside LFS are excluded."
    )
    yield ""
    yield "| Package | Before B | After B | Selection |"
    yield "|---|---:|---:|---|"
    for key in sorted(before.keys() | after.keys(), key=str.lower):
        why = {
            "llvm": "Skip standalone static toolchain archives. WITH_LLVM is off.",
            "ceres": "Skip the debug DLL and import library.",
            "dpcpp": "Skip compiler executables. Keep SYCL and Unified Runtime for Embree and denoising.",
            "eigen": "Use headers. Skip unlinked static BLAS and LAPACK archives.",
        }.get(key, "Unchanged")
        yield f"| {key} | {before[key]:,} | {after[key]:,} | {why} |"


def runtime_table(old, new):
    def index(root):
        return {row["path"]: row for row in inventory(root) if "addons_core/" not in row["path"]}

    before, after = map(index, (old, new))
    removed = before.keys() - after.keys()
    unexpected = removed - {
        key for key in removed if key.lower() in {"blender.shared/" + k for k in AUXILIARY}
    }
    if unexpected:
        raise ValueError(f"Unexpected missing runtime files {sorted(unexpected)}")
    yield "# BlenderCLI Windows library inventory"
    yield ""
    yield (
        "This comparison covers BlenderCLI Release x64. The executable changes from "
        f"{before['blender.exe']['bytes']:,} to {after['blender.exe']['bytes']:,} bytes. "
        "For the build settings, tests and known limits see [the review](LIBRARIES.md)."
    )
    yield ""
    yield "## Shared DLLs"
    yield ""
    yield (
        "The consumer column shows an example importer from PE import and delay-import tables, "
        "or the runtime loader for plug-ins. A missing importer alone never authorizes removal. "
        "The full adjacency list is available from runtime_audit.py with --json."
    )
    yield ""
    yield "| DLL | Before B | After B | Dependency | Example consumer | Purpose or reason |"
    yield "|---|---:|---:|---|---|---|"
    for k in sorted(before.keys() | after.keys(), key=str.lower):
        if not k.startswith("blender.shared/") or not k.endswith(".dll"):
            continue
        item = after[k] if k in after else before[k]
        why = item["reason"]
        name = Path(k).name
        user = {
            "Direct": "blender.exe",
            "glTF plug-in": "io_scene_gltf2",
            "Denoiser / compute loader": "OIDN or SYCL loader",
        }.get(why, "")
        link = user or next(iter(item["consumers"]), "None found")
        if k not in after:
            why = "Omit"
        size = before.get(k, {}).get("bytes", 0)
        remaining = after.get(k, {}).get("bytes", 0)
        yield f"| {name} | {size:,} | {remaining:,} | {why} | {link} | {feature(name.lower())} |"
    yield ""
    yield "## Interpreter, extensions, launchers and runtime support"
    yield ""
    yield (
        "These native files retain their installed paths. The Python DLL copies can share physical "
        "storage on a hard-link-capable filesystem. Third-party add-on directories are outside this comparison."
    )
    yield ""
    yield "| File | Bytes | Action |"
    yield "|---|---:|---|"
    for k, row in sorted(after.items()):
        if k.startswith("blender.shared/") or k == "blender.exe":
            continue
        if re.search(r"(^|/bin/)python3\d*\.dll$", k):
            why = "Share identical storage"
        elif k.startswith("blender.crt/") or k == "ucrtbase.dll":
            why = "Keep Windows runtime and compatibility forwarding"
        elif k.endswith(".pyd"):
            why = "Keep importable Python module"
        elif k.endswith(".exe"):
            why = "Keep interpreter, packaging or environment launcher"
        else:
            why = "Keep runtime support"
        yield f"| {k} | {row['bytes']:,} | {why} |"


def main():
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("old", type=Path)
    args.add_argument("new", type=Path)
    args.add_argument("output", type=Path)
    args.add_argument("--maps", nargs=2, type=Path)
    args.add_argument("--sdk", nargs=3, type=Path, help="Materialized SDK root and two relative path lists")
    opts = args.parse_args()
    lines = list(runtime_table(opts.old, opts.new))
    if opts.sdk:
        lines.extend(["", *sdk_table(*opts.sdk)])
    if opts.maps:
        lines.extend(["", *link_table(*opts.maps)])
    opts.output.write_text("\n".join(lines) + "\n", encoding="utf8")


if __name__ == "__main__":
    main()
