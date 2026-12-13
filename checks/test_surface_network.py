# SPDX-License-Identifier: GPL-2.0-or-later
"""Sampled cross-panel compatibility, trim curves and transactional failure cases."""

import unittest

from test_cli import invoke

SETUP = """
import bpy
import numpy as np
from bl_shape import align, make_mesh, quads, trim, command
from bl_shape.deform import snapshot
def rejected(fn):
    try:
        fn()
    except (TypeError, ValueError):
        return
    raise AssertionError('Expected rejection')
def points(name):
    return snapshot(name).before
def make(name,x0,y0=0.,dz=0.,skew=0.):
    u=[0.,.12,.28,.5,.65,.8,.91,1.]
    x,y=np.meshgrid(x0+np.array(u),y0+np.array(u))
    z=.025*x*x + .002*x*y + .01*y*y*y + dz + skew*(x-x0)**3
    p=np.column_stack([x.ravel(),y.ravel(),z.ravel()])
    return make_mesh(name,p,quads(np.arange(x.size).reshape(x.shape)))
def seam(a,b,order=3):
    return dict(a=dict(name=a,rail=list(range(7,64,8))),b=dict(name=b,rail=list(range(0,64,8))),
                order=order,direction=[1,0,0])
"""


class Network(unittest.TestCase):
    def test_reflected_rays_across_a_crease(self):
        invoke(
            "exec",
            SETUP
            + """
make("A",0.)
obj = make("B",1.)
for vertex in obj.data.vertices:
    vertex.co.z += .01 * (vertex.co.x - 1)
obj.data.update()
opts = [seam("A","B",2)]
views = [[0,0,1],[0,1,0]]
old = align(opts,reflection_views=views,measure_only=True)["seams"][0]
assert old["maximum"]["position"] < 1.e-6
assert old["maximum"]["reflection_degrees"] > 1 and old["worst_view"] == 0
rejected(lambda:align(opts,tolerances={"reflection_degrees":.01}))
rejected(lambda:align(opts,reflection_views=[[0,0,0]]))
r = align(opts,reflection_views=views,tolerances={"reflection_degrees":.001},max_move=.01)
assert max(r["after"][0]["reflection_max_degrees"]) <= .001, r
assert align(opts,reflection_views=views,measure_only=True)["within_tolerance"]
""",
        )

    def test_g3_analytic_and_inspection(self):
        invoke(
            "exec",
            SETUP
            + """
make('A',0.)
make('B',1.,skew=.04)
a,b=points('A'),points('B')
opts=[seam('A','B')]
old=align(opts,measure_only=True)
assert not old['within_tolerance']
v=old['seams'][0]['maximum']
assert v['first']<1.e-5 and v['second']<1.e-4 and v['second_form']<1.e-4
assert abs(v['third']-.24)<.001, v
assert align([seam('A','B',2)],measure_only=True)['within_tolerance']
proposed=align(opts,preview=True)
assert np.array_equal(a,points('A')) and np.array_equal(b,points('B'))
r=align(opts,max_move=.01,tolerances={'third':.0005})
assert r['after'][0]['maximum']['third']<.0005
assert r['after']==proposed['after']
assert align(opts,measure_only=True)['within_tolerance']
assert np.array_equal(points('A')[::8],a[::8])
""",
        )

    def test_crossing_junction_one_pinned_panel(self):
        invoke(
            "exec",
            SETUP
            + """
make('A',0.)
make('B',1.,dz=.001,skew=.01)
make('C',0.,1.,dz=-.002)
s=[seam('A','B'),dict(a=dict(name='A',rail=list(range(56,64))),
    b=dict(name='C',rail=list(range(8))),order=2,direction=[0,1,0])]
p=points('B')
r=align(s,pins={'B':list(range(64))},max_move=.02)
assert np.array_equal(p,points('B'))
assert len(r['after'])==2
assert align(s,measure_only=True)['within_tolerance']
for entry in r['after']:
    assert entry['maximum']['second_form']<.001,entry
""",
        )

    def test_reject_incompatible_network(self):
        invoke(
            "exec",
            SETUP
            + """
make('A',0.)
make('B',1.,dz=.03)
s=seam('A','B')
p,q=points('A'),points('B')
rejected(lambda:align([s],pins={'A':[7],'B':[0]}))
rejected(lambda:align([s],max_move=.0001))
rejected(lambda:align([dict(s,b=dict(name='B',rail=[0,1,2]))]))
rejected(lambda:align([dict(s,direction=[0,1,0])]))
rejected(lambda:align([dict(s,a=dict(name='A',rail=list(range(8,16))))]))
assert np.array_equal(p,points('A')) and np.array_equal(q,points('B'))
""",
        )

    def test_trim_holes_coons_coordinates_and_rebuild(self):
        invoke(
            "exec",
            SETUP
            + """
patch=dict(bottom=[[0,0,0],[1,0,0]],top=[[0,1,0],[1,1,.4]],
           left=[[0,0,0],[0,1,0]],right=[[1,0,0],[1,1,.4]])
outline=[[.1,.1],[.9,.1],[.9,.45],[.6,.45],[.6,.9],[.1,.9]]
holes=[[[.2,.2],[.3,.2],[.3,.3],[.2,.3]]]
r=trim('Panel',patch=patch,outline=outline,holes=holes,resolution=[15,21])
assert abs(r['surfaces'][0]['area_uv']-(.8*.8-.3*.45-.1*.1))<1.e-6
o=bpy.data.objects["Panel"]
xyz=points('Panel')
assert np.max(abs(xyz[:,2]-.4*xyz[:,0]*xyz[:,1]))<1.e-6
info=command('shape','audit',dict(name="Panel",intersections=True))
assert info['boundary_components']==2 and info['overlap_pairs']==info['inconsistent_edges']==0
assert o.vertex_groups['TrimBoundary']
uv=o.data.uv_layers['SurfaceUV']
coords=np.asarray([v.vector[:] for v in uv.uv])
assert np.allclose(coords,xyz[[l.vertex_index for l in o.data.loops],:2])
r=trim("Rebuilt",template="Panel",gap_uv=.03,surround="Other")
assert .02999 < r['sampled_gap'] < .032, r
assert np.array_equal(xyz,points("Panel"))
assert command('shape','gap',dict(source='Rebuilt',target='Other'))['overlap_pairs']==0
""",
        )

    def test_trim_invalid_and_cleanup(self):
        invoke(
            "exec",
            SETUP
            + """
patch=dict(bottom=[[0,0,0],[1,0,0]],top=[[0,1,0],[1,1,0]],
           left=[[0,0,0],[0,1,0]],right=[[1,0,0],[1,1,0]])
path=[[.2,.2],[.8,.2],[.8,.8],[.2,.8]]
n=len(bpy.data.meshes)
rejected(lambda:trim("A",patch=patch,outline=path,gap_uv=.8))
rejected(lambda:trim("A",patch=patch,outline=[[0,0],[.9,.9],[0,.9],[1,0]]))
rejected(lambda:trim("A",patch=patch,outline=path,holes=[[[.1,.5],[.3,.6],[.4,.4]]]))
rejected(lambda:trim("A",patch=patch,outline=path,holes=[[[.03,.03],[.08,.03],[.05,.08]]]))
# Insert is valid but outer contour meets the square boundary.
rejected(lambda:trim("A",patch=patch,outline=path,gap_uv=.4,surround='B'))
assert 'A' not in bpy.data.objects and 'B' not in bpy.data.objects and len(bpy.data.meshes)==n
""",
        )


if __name__ == "__main__":
    unittest.main()
