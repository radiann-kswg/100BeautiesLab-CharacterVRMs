"""Blender --background -P ground_181.py -- <new series directory>.
Keep the fold-v3 joint sequence. Raise only the root on eight below-floor keys.
"""
import bpy, hashlib, sys
from pathlib import Path

tag = '7274IS181'
source = Path(__file__).resolve().parents[2] / 'WIP09-Blender-Shared/JointLedger/fold3' / (tag+'-WIP-jointed-fold-v3.blend')
target = Path(sys.argv[sys.argv.index('--')+1]).resolve() / tag / (tag+'-jointed.blend')
assert not target.exists()
assert hashlib.sha256(source.read_bytes()).hexdigest() == '643bdb845a17e1b2155821e06bec7be5e9f3a2fc290ab4187ebb25d8a9784aa3'
if not hasattr(bpy.types.Armature, 'vrm_addon_extension'):
    assert bpy.ops.preferences.addon_enable(module='bl_ext.blender_org.vrm') == {'FINISHED'}
bpy.ops.wm.open_mainfile(filepath=str(source), use_scripts=False, load_ui=False)
s = bpy.context.scene
rig, = [o for o in s.objects if o.type == 'ARMATURE']
assert [p.name for p in rig.pose.bones if not p.parent] == ['hips']
assert abs((rig.matrix_world @ rig.data.bones['hips'].matrix_local)[2][1]-1) < 1e-7
curves = rig.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
up, = [c for c in curves if c.data_path=='pose.bones["hips"].location' and c.array_index==1]
assert len(up.keyframe_points)==205
# Original floor readings (microns) at F9..12: -42.41, -101.09, -159.76, -218.45.
for f, microns in enumerate((43, 102, 160, 219), 9):
    for k in (f, 206-f):
        p = up.keyframe_points[k-1]
        assert p.co.x==k
        p.co.y += microns / 1e6
up.update()
rig.data.vrm_addon_extension.vrm1.meta.version='WIP16'
s['WIP16 floor correction'] = 'hips Z only, F9-12 +43/102/160/219 um, reversed F194-197'
s.frame_set(88)
target.parent.mkdir(parents=True, exist_ok=True)
assert bpy.ops.wm.save_as_mainfile(filepath=str(target), compress=True) == {'FINISHED'}
