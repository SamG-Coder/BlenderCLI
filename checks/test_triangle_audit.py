# SPDX-License-Identifier: GPL-2.0-or-later
"""Regression tests for triangle-only BVH self-intersection audits."""
from pathlib import Path
import unittest

from test_cli import call


class TriangleAudit(unittest.TestCase):
    def test_nonadjacent_pairs(self):
        call(str(Path(__file__).with_name("triangle_audit.py")))
