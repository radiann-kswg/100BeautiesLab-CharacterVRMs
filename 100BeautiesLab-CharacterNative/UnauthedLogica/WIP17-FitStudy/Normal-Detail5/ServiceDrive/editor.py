"""Blender 5.3 background build and cold re-open test. Source data stays untouched."""
import bpy,sys,hashlib,json,shutil,struct
from pathlib import Path
from mathutils import Vector
here=Path(__file__).resolve().parent
tmp=Path.cwd()/'.cache/service-drive/edit'
tmp.mkdir(parents=True,exist_ok=True)
dest=here/'Blender'
dest.mkdir(exist_ok=True)
def sceneinfo(model):
    rigs=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    meshes=[o for o in bpy.context.scene.objects if o.type=='MESH']
    rig=max(rigs,key=lambda o:len(o.data.bones))
    print('REPORT',model,len(rigs),len(meshes),len(rig.data.bones),[a.name for a in bpy.data.actions],flush=True)
    return rig,meshes
def build(n):
    model='7274IS'+n
    src=here/'Models'/model/(model+'-WIP.vrm')
    blob=src.read_bytes()
    glb=tmp/(model+'.glb')
    glb.write_bytes(blob)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    scene.render.fps=24
    scene.render.fps_base=1.0
    scene.unit_settings.system='METRIC'
    scene.unit_settings.length_unit='MILLIMETERS'
    scene.frame_start=1;scene.frame_end=205
    bpy.ops.import_scene.gltf(filepath=str(glb),import_pack_images=True,merge_vertices=False,
                             bone_heuristic='BLENDER',import_shading='NORMALS')
    rig,meshes=sceneinfo(model)
    for helper in meshes:
        if helper.name=='Icosphere' and not helper.modifiers:
            helper.hide_render=True
            helper.hide_set(True)
    rig.name=model+' | Mechanical'
    rig.data.display_type='STICK'
    rig.show_in_front=False
    scene['source_sha256']=hashlib.sha256(blob).hexdigest()
    scene['model']=model
    rig['instructions']='24 fps  |  1 Core  |  88-118 Deployed  |  205 Core  |  NLA tracks muted for active Action editing'
    scene.render.fps=24
    bpy.context.preferences.filepaths.save_version=0
    for a in bpy.data.actions:
        a.use_fake_user=True
        delta=1-a.frame_range[0]
        for layer in a.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for fc in bag.fcurves:
                        for key in fc.keyframe_points:
                            key.co.x+=delta
                            key.handle_left.x+=delta
                            key.handle_right.x+=delta
                        fc.update()
        assert abs(a.frame_range[0]-1)<1e-4
    for tr in rig.animation_data.nla_tracks:
        for strip in tr.strips:strip.frame_start+=1
    for track in rig.animation_data.nla_tracks:track.mute=True
    action=next(a for a in bpy.data.actions if 'CoreDeploy' in a.name)
    rig.animation_data.action=action
    rig.animation_data.action_slot=action.slots[0]
    for i,name in [(1,'Core'),(88,'Deployed'),(118,'Return'),(205,'Core end')]:scene.timeline_markers.new(name,frame=i)
    scene.frame_set(88)
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=rig
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                v=area.spaces.active
                v.clip_start=.001
                v.region_3d.view_location=(0,0,.3)
                v.region_3d.view_distance=1.15
                v.shading.color_type='MATERIAL'
                v.overlay.show_extras=False
                v.overlay.show_bones=False
    bpy.ops.wm.save_as_mainfile(filepath=str(dest/(model+'-Service.blend')),compress=True)
    print('SAVED',n,flush=True)
for n in sys.argv[sys.argv.index('--')+1:]:build(n)
