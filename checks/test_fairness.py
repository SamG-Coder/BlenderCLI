# SPDX-License-Identifier: GPL-2.0-or-later
"""Analytic section derivatives, world-space ray sampling and local edit isolation."""

import json
import unittest

from test_cli import invoke


class Fairness(unittest.TestCase):
    def test_polynomial_and_units(self):
        invoke("exec", """
import numpy as np
from bl_shape.variation import profiles
x, y = np.meshgrid(np.linspace(-.3,.3,61), np.linspace(-.5,.5,51))
z = 0.2 + .5*x**2 + .75*x**3 + y*.06
a, b, dx, dy = profiles(z, [.01,.02], 11)
x = x[5:-5,5:-5]
p = x + 2.25*x**2
q = 1 + 4.5*x
assert np.allclose(dx,p) and np.allclose(dy,.06)
assert np.max(abs(a[0] - q/(1+p*p)**1.5)) < 1.e-10
expected = 4.5/(1+p*p)**2 - 3*p*q*q/(1+p*p)**3
assert np.max(abs(a[1] - expected)) < 1.e-8
assert np.max(abs(b[1])) < 1.e-8
scaled = profiles(z*1000, [10,20], 11)[0]
assert np.allclose(scaled[0]*1000,a[0])
assert np.allclose(scaled[1]*1.e6,a[1])
""")

    def test_circle_has_curvature_but_low_variation(self):
        invoke("exec", """
import numpy as np
from bl_shape.variation import profiles
x = np.linspace(-.4,.4,161)
a, b, _, _ = profiles(np.tile(np.sqrt(4-x*x),(11,1)), [.005,.005], 9)
assert np.max(abs(a[0]+.5)) < .0001
assert np.max(abs(a[1])) < .0001
assert np.max(abs(b[0])) < .0001
""")

    def test_scan_world_and_transform(self):
        result = invoke("exec", """
import numpy as np
from bl_shape import make_mesh, quads, fairness
x,y=np.meshgrid(np.linspace(-.8,.8,81),np.linspace(-.8,.8,81))
p=np.column_stack((x.ravel(),y.ravel(),.2*x.ravel()**3))
m=make_mesh("Test",p,quads(np.arange(x.size).reshape(x.shape)))
m.location=(11,-12,3)
m.scale=(2,2,2)
m.rotation_euler.x=np.pi/2
bpy.context.view_layer.update()
""", "shape", "fairness", json.dumps({
            "name": "Test", "origin": [10, -14, 2], "u": [2,0,0], "v": [0,0,2],
            "depth": 4, "resolution": [51,51], "window": 11,
        }))[-1]["result"]
        self.assertEqual(result["samples_per_direction"], 41 * 41)
        self.assertAlmostEqual(result["u"]["variation_peak"], .3, delta=.001)
        self.assertLess(result["v"]["variation_peak"], .001)

    def test_reject_incomplete_and_invalid_scans(self):
        scan = dict(name="Panel", origin=[-.4, -.4, 1], u=[.8,0,0], v=[0,.8,0], depth=2)
        for option in ({"window": 6}, {"v": [1,1,0]}, {"depth": .1}, {"resolution": [1024,1024]}):
            invoke("add", "plane", "Panel", "{}", "shape", "fairness", json.dumps(scan | option), status=1)

    def test_rotated_panel_preserves_remote_vertices(self):
        invoke("exec", """
import numpy as np
from bl_shape import make_mesh, quads, fit
from bl_shape.deform import snapshot
x,y=np.meshgrid(np.linspace(-.4,.4,21),np.linspace(-.4,.4,21))
p=np.column_stack((x.ravel(),y.ravel(),.23*y.ravel()**2))
obj=make_mesh('P',p,quads(np.arange(x.size).reshape(x.shape)))
obj.location=(110.,-34.,-19.)
obj.scale=(.7,1.1,.9)
obj.rotation_euler=(.41,-.28,1.1)
bpy.context.view_layer.update()
def coords():
    return np.asarray([v.co[:] for v in obj.data.vertices])
initial=coords()
src=snapshot("P").before
i=len(src)//2
target=src[i]+[0,0,.008]
fit(["P"],[src[i]],[target],.18,strict=True)
untouched=np.linalg.norm(src-src[i],axis=1)>=.18
assert np.array_equal(initial[untouched],coords()[untouched])
assert np.linalg.norm(snapshot("P").before[i]-target)<1e-7
""")


if __name__ == "__main__":
    unittest.main()
