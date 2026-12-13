# SPDX-License-Identifier: GPL-2.0-or-later
"""End-to-end checks through the installed BlenderCLI, without the vehicle fixture."""

import json
import unittest

from test_cli import invoke

GRID = """
import bpy
import numpy as np
import bl_shape
from bl_shape import make_mesh, quads, optimize
from bl_shape.deform import snapshot
x, y = np.meshgrid(np.linspace(-.5,.5,25), np.linspace(-.5,.5,25))
ids = np.arange(x.size).reshape(x.shape)
def panel(name='P', z=0.):
    xyz = np.column_stack([x.ravel(),y.ravel(),(z+0*x).ravel()])
    return make_mesh(name, xyz, quads(ids))
def data(name='P'):
    return snapshot(name).before
mid = int(ids[12,12])
def rejected(fn):
    try:
        fn()
    except (ValueError, TypeError):
        return
    raise AssertionError('Expected failure')
"""


class PanelTests(unittest.TestCase):
    def test_cubic_stencil_and_reflection_hessian(self):
        invoke(
            "exec",
            """
import numpy as np
from bl_shape.optics import stencil, cubic, sections, reflections, unit
xy=np.random.default_rng(13).normal(size=(40,2))*.07
coeff=np.array([.35,.15,-.42,1.,.8,-.16,.72,.51,-.42,.32])
z=cubic(*xy.T) @ coeff
jets=(stencil(xy[None])[0]@z)[None]
assert np.max(abs(jets[0]-coeff[1:])) < 1.e-9
p,q,r=coeff[[1,3,6]]
assert abs(sections(jets)[0,0] - (r/(1+p*p)**2-3*p*q*q/(1+p*p)**3)) < 1.e-9
view, stripe=unit([1,-.4,.7]),unit([-.15,.9,.5])
def f(x,y):
    _,a,b,c,d,e,g,h,i,j=coeff
    normal=unit([-(a+c*x+d*y+g*x*x/2+h*x*y+i*y*y/2),
                 -(b+d*x+e*y+h*x*x/2+i*x*y+j*y*y/2),1])
    return stripe@(2*normal*(normal@view)-view)
t=1.e-4
xx=(f(t,0)+f(-t,0)-2*f(0,0))/t**2
yy=(f(0,t)+f(0,-t)-2*f(0,0))/t**2
xy=(f(t,t)-f(t,-t)-f(-t,t)+f(-t,-t))/(4*t**2)
exact=reflections(jets,[(view,stripe)])[:,0]
assert np.allclose(exact,[xx,np.sqrt(2)*xy,yy],atol=2.e-7)
""",
        )

    def test_preview_then_commit_with_named_features_and_mirror(self):
        invoke(
            "exec",
            GRID
            + """
from bl_shape import panels as shape
o=panel()
o.vertex_groups.new(name='Fold').add(ids[8].tolist(),1.,'REPLACE')
pin=int(ids[15,14])
sharp=o.data.attributes.new("sharp_edge", "BOOLEAN", "EDGE")
edge=next(e for e in o.data.edges if set(e.vertices)=={mid+25,mid+26})
sharp.data[edge.index].value=True
p=data()
a=shape.surface("P", axis=[0,0,1],pins=[pin],radius=.45,preserve_symmetry={"normal":[1,0,0]})
a.lock_boundary().preserve_features(["Fold"]).constrain_height([.12,0,0],.009)
preview=a.optimize(preview=True)
assert np.array_equal(p,data())
r=a.optimize()
assert r['energy']==preview['energy'] and r['energy'][-1] < r['energy'][0]
move=(data()-p)[:,2].reshape(x.shape)
assert abs(move[12,15]-.009)<1.e-7 and np.array_equal(move,move[:,::-1])
assert not move[0].any() and not move[:,-1].any() and not move[8].any()
assert move[15,14]==0 and not move[13,12:14].any()
assert a.validate()['overlap_pairs']==0
""",
        )

    def test_remove_ripple_and_independent_objectives(self):
        invoke(
            "exec",
            GRID
            + """
o=panel(z=.011*np.cos(3*np.pi*x)*np.cos(3*np.pi*y))
for curvature,reflection,key in [(True,False,'variation_rms'),(False,True,'reflection_rms')]:
    r=optimize('P',axis=[0,0,1],curvature_variation=curvature, reflection_distortion=reflection,preview=True)
    assert r['final'][key]<r['initial'][key]*.95, r
unweighted=optimize('P',axis=[0,0,1],length=.1,preview=True)
weighted=optimize('P',axis=[0,0,1],length=.1,reflection_weight=8.,preview=True)
assert weighted['initial'] == unweighted['initial']
assert weighted['energy'][0] > unweighted['energy'][0]
assert weighted['final']['reflection_rms'] < weighted['initial']['reflection_rms']
rejected(lambda: optimize('P',reflection_weight=-1.))
r=optimize('P',axis=[0,0,1],length=.1)
assert r['final']['reflection_rms'] < r['initial']['reflection_rms']
assert r['final']['variation_rms'] < r['initial']['variation_rms']
assert np.all(np.diff(r['energy'])<0)
""",
        )

    def test_rotated_panel_cli(self):
        target = {
            "name": "P",
            "axis": [0, -1, 0],
            "handles": [{"vertex": 312, "offset": 0.006}],
            "radius": 0.35,
        }
        messages = invoke(
            "exec",
            GRID
            + """
o=panel()
o.location=(11.,.2,-3.)
o.scale=(.9,1.1,2.)
o.rotation_euler.x=np.pi/2
bpy.context.view_layer.update()
""",
            "shape",
            "optimize",
            json.dumps(target),
            "eval",
            "bpy.data.objects['P'].data.vertices[312].co.z",
        )
        self.assertLess(messages[-2]["result"]["handle_error"], 1.0e-7)
        self.assertAlmostEqual(messages[-1]["result"], 0.003, places=7)

    def test_reject_atomic_and_cleanup(self):
        invoke(
            "exec",
            GRID
            + """
o=panel()
p=data()
n=(len(bpy.data.meshes),len(bpy.data.objects))
h=[dict(vertex=mid,offset=.008)]
for opts in (dict(features=['Missing']),dict(pins=[mid]),dict(axis=[1,0,0]),dict(preserve_thickness=True),
             dict(quality={'variation_rms':0}),dict(radius=.005),dict(views=[]),dict(detail=2),
             dict(max_move=.005),dict(preserve_symmetry={'normal':[1,0,0],'offset':.1})):
    rejected(lambda: optimize("P",handles=h, **opts))
rejected(lambda: optimize("P",handles=h+[dict(vertex=mid,offset=-.003)]))
rejected(lambda: optimize("P",handles=[dict(position=[3,3,3],offset=.003,snap=.1)]))
assert np.array_equal(p,data())
o.modifiers.new(name="Wall",type="SOLIDIFY").thickness=.01
rejected(lambda: optimize("P",handles=h,preserve_thickness=True,tolerance=1.e-12))
assert np.array_equal(p,data()) and n==(len(bpy.data.meshes),len(bpy.data.objects))
""",
        )

    def test_live_wall_and_dependent_layer(self):
        invoke(
            "exec",
            GRID
            + """
o=panel()
m=o.modifiers.new(name="Press",type="SOLIDIFY")
m.thickness=.005
m.use_even_offset=True
inner=panel('Inside',-.01)
h=[dict(vertex=mid,offset=.002)]
r=optimize('P',handles=h,radius=.44,preserve_thickness=True,tolerance=2.e-5,
           thickness=[dict(base='P',surface='Inside',preserve=True,side=-1,tolerance=.00002)])
assert r['wall']['max_error']<2.e-5 and r['layers'][0]['max_error']<.00002
assert data('Inside')[mid,2]>-.009 and len(o.modifiers)==1
p,q=data(),data('Inside')
rejected(lambda: optimize('P',handles=h,quality={'variation_rms':0},
                           thickness=[dict(base='P',surface='Inside',minimum=.013,side=-1)]))
assert np.array_equal(p,data()) and np.array_equal(q,data('Inside'))
""",
        )

    def test_calibrated_normals_and_rejections(self):
        invoke(
            "exec",
            GRID
            + """
o=panel()
lights=np.array([[1,0,1],[-1,0,1],[0,1,1],[0,-1,1],[0,0,1]])
samples=[]
for i in ids[5:20:2,5:20:2].ravel():
    n=np.array([-.35*x.flat[i],-.24*y.flat[i],1.])
    samples.append(dict(vertex=int(i),intensity=(.6*lights@n/np.linalg.norm(n)).tolist()))
samples += [dict(vertex=1,intensity=[0,0,0,0,0])]
photos=dict(lights=lights,samples=samples,weight=80)
r=bl_shape.reconstruct(**photos)
assert r['rejected']==1 and len(r['normal_targets'])==64 and r['relative_intensity_rms']<1.e-10
rejected(lambda:bl_shape.reconstruct([[1,0,1]]*5,samples=samples))
rejected(lambda:bl_shape.reconstruct(lights,samples=samples,saturation=.1))
r=optimize('P',photometry=photos,lock_boundary=False,length=.14,axis=[0,0,1])
assert r['final']['normal_rms_degrees']<r['initial']['normal_rms_degrees']*.15, r
assert np.ptp(data()[:,2])>.025
""",
        )

    def test_registered_exposures(self):
        invoke(
            "exec",
            GRID
            + """
import tempfile
from pathlib import Path
panel()
lights=[[1,0,1],[-1,0,1],[0,1,1],[0,-1,1]]
with tempfile.TemporaryDirectory() as folder:
    paths=[]
    before=len(bpy.data.images)
    for i,v in enumerate([.4,.6,.5,.5]):
        image=bpy.data.images.new('Measured',width=6,height=6)
        image.colorspace_settings.name='Non-Color'
        image.pixels[:]=[v,v,v,1.]*36
        image.filepath_raw=str(Path(folder)/('measurement%d.png'%i))
        image.file_format='PNG'
        image.save()
        paths.append(image.filepath_raw)
        bpy.data.images.remove(image)
    view=dict(matrix=[[1,0,0,.5],[0,-1,0,.5],[0,0,0,1]])
    result=bl_shape.reconstruct(lights,name='P',images=paths,view=view,vertices=[mid])
    assert len(bpy.data.images)==before
    normal=np.array(result['normal_targets'][0]['normal'])
    assert np.allclose(normal/normal[2],[-.2,0,1],atol=.01), normal
""",
        )


if __name__ == "__main__":
    unittest.main()
