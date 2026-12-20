# SPDX-License-Identifier: GPL-2.0-or-later
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

from test_cli import EXE, ROOT


def run_scene(code, **env):
    with tempfile.TemporaryDirectory() as d:
        path = Path(d) / "probe.py"
        path.write_text("import bpy\nbpy.ops.wm.read_factory_settings(use_empty=True)\n" + code,
                        encoding="utf8")
        child_env = dict(os.environ)
        child_env.pop("BLENDERCLI_ANIMATION", None)
        child_env.update(env)
        p = subprocess.run([EXE, path], cwd=ROOT, capture_output=True, text=True, timeout=120,
                           env=child_env)
        if p.returncode:
            raise AssertionError((p.stdout + p.stderr)[-2000:])
        return p.stdout + p.stderr


class TestAnimation(unittest.TestCase):
    def test_budget_and_temporary_join(self):
        result = run_scene("""
import bl_animation as ba
bpy.ops.object.armature_add()
rig = bpy.context.object
obs = []
for i in range(3):
    bpy.ops.mesh.primitive_cube_add()
    ob = bpy.context.object
    ob.modifiers.new('Rig','ARMATURE').object=rig
    m = ob.modifiers.new('Surface','SUBSURF')
    m.render_levels=2
    m.show_viewport=False
    ob.vertex_groups.new(name='Bone').add(list(range(8)),1.,'REPLACE')
    obs.append(ob)
obs[-1].location.x=3
names=[o.name for o in obs]
assert ba.subdivision_budget()['modifiers']==3
try:
    ba.subdivision_budget(budget_mib=1)
except MemoryError:
    pass
else:
    raise AssertionError('budget ignored')
for o in obs:
    o.modifiers[-1].use_limit_surface=False
assert ba.subdivision_budget(budget_mib=1)['estimate_mib']<1
counts=(len(bpy.data.objects),len(bpy.data.meshes))
try:
    with ba.render_batches(names) as report:
        assert report['sources']==2 and report['batches']==1,report
        assert [o.hide_render for o in obs]==[True,True,False]
        raise ValueError('intentional')
except ValueError as exc:
    assert str(exc)=='intentional'
assert counts==(len(bpy.data.objects),len(bpy.data.meshes))
assert all(not o.hide_render and len(o.data.vertices)==8 for o in obs)
with ba.render_batches() as plan:
    assert plan['sources']==2,plan
bpy.context.view_layer.use_pass_object_index=True
with ba.render_batches() as plan:
    assert plan['sources']==0,plan
print('RESTORED')
""")
        self.assertIn('RESTORED', result)

    @unittest.skipUnless(os.getenv("BLENDERCLI_TEST_OPTIX"), "OptiX hardware required")
    def test_deform_then_flip(self):
        result = run_scene("""
s=bpy.context.scene
bpy.ops.object.camera_add(location=(0,0,6))
s.camera=bpy.context.object
s.render.engine='CYCLES'
s.render.resolution_x=s.render.resolution_y=64
s.render.resolution_percentage=100
s.render.use_persistent_data=True
s.cycles.samples=1
s.cycles.use_denoising=False
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
for dev in prefs.devices:dev.use=dev.type=='OPTIX'
s.cycles.device='GPU'
m=bpy.data.meshes.new('Quad')
obj=bpy.data.objects.new('Surface',m)
s.collection.objects.link(obj)
for frame in range(1,5):
    if frame in (1,3):
        m.clear_geometry()
        faces=[(0,1,2),(0,2,3)] if frame==1 else [(0,1,3),(1,2,3)]
        m.from_pydata([(-1,-1,0),(1,-1,0),(1,1,.3),(-1,1,0)],[],faces)
    m.vertices[0].co.z=frame*.1
    m.update()
    s.render.use_motion_blur=frame==4
    s.frame_set(frame)
    bpy.ops.render.render()
""", BLENDERCLI_RENDER_TRACE="1")
        modes = re.findall(r'CLI_CYCLES frame=\d+ dynamic=(\d+)', result)
        self.assertEqual(modes, ['1','1','1','0'], result[-1600:])
        refits = re.findall(r'CLI_BVH objects=\d+ refit_candidates=(\d+)', result)
        self.assertEqual(refits[:3], ['0','1','0'], result[-1600:])
