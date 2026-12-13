# SPDX-License-Identifier: GPL-2.0-or-later
"""Compare an isolated 8 mm panel edit in Direct and stock Blender, including save/reopen."""
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / 'scripts/modules'))
from bl_shape import command
from bl_shape.audit import evaluated
from bl_shape.deform import snapshot

here = root / 'out/panel-study'
here.mkdir(exist_ok=True, parents=True)
source = root / 'out/cars/huracan/huracan.blend'
tag = Path(bpy.app.binary_path).resolve().parent.name
temp = here / (tag + '-edit.blend')


def surface():
    with evaluated('Bonnet') as (_, xyz, _):
        return xyz.copy()


def rest():
    def digest(o):
        v = np.empty(len(o.data.vertices) * 3, dtype='f')
        o.data.vertices.foreach_get('co', v)
        return hashlib.sha256(v.tobytes() + np.array(o.matrix_world).tobytes()).digest()

    return {o.name: digest(o) for o in bpy.context.scene.objects if o.type == 'MESH' and o.name != 'Bonnet'}


bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=False)
bpy.context.view_layer.update()
others = rest()
state = snapshot('Bonnet')
p = state.before
mid = np.linalg.norm(p - [1.815, 0, .66], axis=1).argmin()
target = p[mid] + [0., 0., .008]
tr = state.tris
sides = np.vstack([tr[:, [0,1]], tr[:, [1,2]], tr[:, [2,0]]])
edges, counts = np.unique(np.sort(sides, axis=1), axis=0, return_counts=True)
boundary = np.unique(edges[counts == 1])
result = command('shape', 'fit', dict(objects=['Bonnet'], source=[p[mid].tolist()],
                 target=[target.tolist()], radius=.23, strict=True))
edited = snapshot('Bonnet').before
shell = surface()
delta = np.linalg.norm(edited - p, axis=1)
assert abs(delta[mid] - .008) < 1e-6 and delta[boundary].max() == 0.0
assert rest() == others
bpy.ops.wm.save_as_mainfile(filepath=str(temp), copy=True, compress=True)
bpy.ops.wm.open_mainfile(filepath=str(temp), load_ui=False)
bpy.context.view_layer.update()
readback = snapshot('Bonnet').before
shell2 = surface()
assert np.allclose(edited, readback, atol=1e-6, rtol=0)
assert np.allclose(shell, shell2, atol=1e-6, rtol=0)
assert rest() == others
report = dict(version=bpy.app.version_string, source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
              base=len(p), evaluated=len(shell), moved=int((delta > 1e-7).sum()), boundary=len(boundary),
              other_meshes=len(others), rim_max_mm=float(delta[boundary].max()*1000),
              actual_mm=float(delta[mid]*1000), readback_mm=float(abs(edited-readback).max()*1000),
              shell_readback_mm=float(abs(shell-shell2).max()*1000), fit=result)
(here / (tag + '.json')).write_text(json.dumps(report, indent=2), encoding='utf8')
np.savez(here / (tag + '.npz'), before=p, edited=readback, shell=shell2)
print('PANEL_EDIT', json.dumps(report), flush=True)
