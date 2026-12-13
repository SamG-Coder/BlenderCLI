# SPDX-License-Identifier: GPL-2.0-or-later
"""Build and reopen the clothed character without a reference image or studio."""

import json
from pathlib import Path
import tempfile
import unittest

from test_cli import ROOT, call, invoke


EXAMPLE = ROOT / "examples/character-01"


class CharacterStudy(unittest.TestCase):
    def test_saved_figure(self):
        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory) / "character test"
            scene = folder / "character.blend"
            call(EXAMPLE / "character.py", folder)
            result = invoke(
                "open",
                scene,
                "validate",
                "eval",
                "[len(bpy.data.libraries),len(bpy.data.armatures)]",
                "run",
                EXAMPLE / "verify.py",
                "run",
                EXAMPLE / "contacts.py",
            )
            self.assertEqual(result[2]["result"], [0, 0])
            audit = json.loads((folder / "audit.json").read_text(encoding="utf-8"))
            summary = audit["summary"]
            self.assertEqual(audit["issues"], [])
            self.assertEqual(summary["meshes"], result[1]["result"]["meshes"])
            self.assertGreater(summary["meshes"], 100)
            self.assertGreater(summary["hair_curves"], 90000)
            self.assertEqual(summary["studio_objects"], 0)
            self.assertEqual(summary["images"], 0)
            self.assertAlmostEqual(summary["minimum"][2], 0.0, places=5)
            self.assertAlmostEqual(summary["size"][2], 1.8244, places=3)

            contacts = json.loads((folder / "surface-contacts.json").read_text(encoding="utf-8"))
            self.assertEqual(len(contacts), 57)
            joins = {(row["source"], row["target"]) for row in contacts if row["pairs"]}
            jacket = "Jacket • cut fronts and back"
            self.assertEqual(
                joins,
                {
                    ("Collar • folded leaves", jacket),
                    (jacket, "Sleeve -1"),
                    (jacket, "Sleeve 1"),
                },
            )

    def test_preserve_existing_work(self):
        with tempfile.TemporaryDirectory() as directory:
            scene = Path(directory) / "character.blend"
            scene.write_bytes(b"existing work")
            call(EXAMPLE / "character.py", directory, status=2)
            self.assertEqual(scene.read_bytes(), b"existing work")
