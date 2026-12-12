# SPDX-License-Identifier: GPL-2.0-or-later
"""Copy versioned comparison inputs into ignored working folders on first use."""
from pathlib import Path
import shutil
import sys

root = Path(__file__).resolve().parents[1]


def case_dir():
    case = sys.argv[1] if len(sys.argv) > 1 else "challenge"
    if case not in ("challenge", "offroad"):
        raise SystemExit("Expected challenge or offroad")
    origin = root / "examples/comparisons" / case
    dest = root / "out" / case
    if origin.is_dir():
        for file in origin.rglob("*"):
            target = dest / file.relative_to(origin)
            if file.is_file() and not target.exists():
                target.parent.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(file, target)
    return dest
