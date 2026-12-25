"""blender -b --factory-startup -P export.py -- <folder> <version> <unit>...
Write <folder>/7274IS<unit>/7274IS<unit>-WIP.vrm and -motion.glb from 7274IS<unit>-jointed.blend. Run WIP13/rigid.py on the folder afterwards."""
import bpy,sys,hashlib,numpy as np
from mathutils import Matrix
from pathlib import Path
a=sys.argv[sys.argv.index('--')+1:];out=Path(a[0]).resolve();ver=a[1]
if not hasattr(bpy.types.Armature,'vrm_addon_extension'):
    assert bpy.ops.preferences.addon_enable(module='bl_ext.blender_org.vrm')=={'FINISHED'}
for n in a[2:]:
    tag='7274IS'+n;d=out/tag;f=d/(tag+'-jointed.blend')
    bpy.ops.wm.open_mainfile(filepath=str(f),use_scripts=False,load_ui=False);s=bpy.context.scene
    ar,=[o for o in s.objects if o.type=='ARMATURE'];assert np.abs(np.array(ar.matrix_world)-np.eye(4)).max()<1e-7
    assert (s.frame_start,s.frame_end,s.render.fps)==(1,205,24)
    s.frame_set(88);bpy.context.view_layer.update()
    ms=[o for o in s.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and len(o.data.polygons)]
    bpy.ops.object.select_all(action='DESELECT')
    for o in [ar]+ms: o.select_set(True);assert o.select_get(),o.name
    bpy.context.view_layer.objects.active=ar;ar.data.vrm_addon_extension.vrm1.meta.version=ver
    assert bpy.ops.export_scene.gltf(filepath=str(d/(tag+'-motion.glb')),export_format='GLB',use_selection=True,export_animations=True,export_animation_mode='SCENE',export_force_sampling=True,export_frame_range=True,export_optimize_animation_size=True)=={'FINISHED'}
    ar.animation_data.action=None
    for p in ar.pose.bones: p.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    assert bpy.ops.export_scene.vrm(filepath=str(d/(tag+'-WIP.vrm')),use_addon_preferences=False,export_only_selections=True,armature_object_name=ar.name,export_gltf_animations=False,ignore_warning=True)=={'FINISHED'}
    print('VRM',tag,len(ms),hashlib.sha256(f.read_bytes()).hexdigest()[:12],flush=True)
