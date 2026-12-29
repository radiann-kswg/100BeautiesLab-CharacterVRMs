"""Build the paired Blender action, VRM1 and Unity sidecar from the 12:44 repair.
Blender -b --factory-startup -t 2 --python-exit-code 1 -P skin.py --
The mesh/material block is adapted from Armed-284-285-r07/build.py.
"""
import ast,sys,json,struct,hashlib,runpy
from collections import defaultdict
from pathlib import Path
from math import radians
import bpy
import numpy as np
from mathutils import Vector as V, Matrix as M, Quaternion as Q

sys.dont_write_bytecode=True
home=Path(__file__).resolve().parent

assert bpy.app.background and not bpy.data.filepath
sys.path.insert(0,str(home))
from style import get
# Reuse the Armed-27 writer without executing its unit-specific source configuration.
writer=home.parent/'Armed-27/Tools/export.py'
corefile=home.parent/'Armed-27/Models/7274IS93/7274IS93-Armored-WIP.vrm'
mod=ast.parse(writer.read_text('utf8'))
mod.body=[n for n in mod.body if isinstance(n,ast.FunctionDef) and n.name in ('export','mtoon')]
exec(compile(mod,str(writer),'exec'))
O=V((0,0,0))
def decode(path):
    b=path.read_bytes()
    d=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
    d['extensions']['VRMC_vrm']['meta']['version']='WIP17-Fuse-R08'
    return d,None
def path(suffix):return home/(model+'-'+suffix)
def lamp_keys():return []
def weights(frame):return []
def glow(mat):return mat in ('Output','Logic','Orange','Glow')
def write(suffix,obj):
    if suffix!='lights.json':
        path('motion.json').write_text(json.dumps(obj,separators=(',',':'))+'\n',encoding='utf8')



def group():
    keys,objs,vv,tt,mm,moves,worst=get()
    data=defaultdict(list)
    palette={}
    bind={};parents={};tracks={}
    def joint(n,p,parent):
        bind[n]=V(p)*.001
        parents[n]=parent
    joint('hips',(0,30,911),None)
    joint('spine',(0,30,1250),'hips')
    joint('chest',(0,30,1711),'spine')
    joint('neck',(0,0,1976),'chest')
    joint('head',(0,0,2200),'neck')
    for side,j in [('left',1),('right',-1)]:
        joint(side+'Shoulder',(330*j,20,1841),'chest')
        joint(side+'UpperArm',(612*j,20,1841),side+'Shoulder')
        joint(side+'LowerArm',(912*j,20,1841),side+'UpperArm')
        joint(side+'Hand',(1160*j,20,1841),side+'LowerArm')
        joint(side+'UpperLeg',(165*j,30,876),'hips')
        joint(side+'LowerLeg',(272*j,30,591),side+'UpperLeg')
        joint(side+'Foot',(372*j,30,130),side+'LowerLeg')
    groups={}
    for i,label in enumerate(keys):
        motion=moves[:,i]
        xyz=vv[i]
        a,b,c=xyz[tt[i]].transpose(1,0,2)
        faces=tt[i][np.linalg.norm(np.cross(b-a,c-a),axis=1)>.00001]
        mat=mm[i];palette[mat.name]=list(mat.diffuse_color)
        # Merge only pure translations. Every rotating part keeps its own interpolation centre.
        tag=(label[:3],motion[:,:3,3].round(3).astype('f').tobytes()) if np.max(abs(motion[:,:3,:3]-np.eye(3)))<1e-6 else (label[:3],motion.round(4).astype('f').tobytes())
        if tag not in groups:
            bone='D'+label.replace(' #','_').replace(' ','_')
            groups[tag]=bone
            center=(xyz.max(0)+xyz.min(0))*.5
            joint(bone,center,'hips')
            rot=[];loc=[]
            for m in motion:
                q=M(m).to_quaternion().normalized()
                if rot and q.dot(rot[-1])<0:q=-q
                rot.append(q)
                loc.append(V((m[:3,:3]@center+m[:3,3]-center)*.001))
            for prop,vals in [('rotation',rot),('translation',loc)]:
                tracks[bone,prop]=vals+vals[-2::-1]
        data[groups[tag],mat.name].append((label,xyz,faces))
    return data,palette,bind,parents,[('Fuse_Separate',601,tracks)]
def build():
    global model
    model='7274IS284-285-FuseR08'
    data,palette,bind,parents,clips=group()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    sc=bpy.context.scene
    sc.render.fps=24
    sc.unit_settings.system='METRIC'
    sc.unit_settings.length_unit='MILLIMETERS'
    arm=bpy.data.objects.new(model,bpy.data.armatures.new(model))
    sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)

    bpy.ops.object.mode_set(mode='EDIT')
    for name,head in bind.items():
        b=arm.data.edit_bones.new(name)
        b.head=head;b.tail=head+V((0,.025,0))
        if parents[name]:b.parent=arm.data.edit_bones[parents[name]]
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.data.display_type='STICK'
    mats={}
    for kind,rgba in palette.items():
        mat=bpy.data.materials.new('IS '+kind)
        mat.use_nodes=True
        mat.diffuse_color=rgba
        bs=mat.node_tree.nodes['Principled BSDF'].inputs
        bs['Base Color'].default_value=rgba
        bs['Metallic'].default_value=.38 if kind=='Steel' else .18
        bs['Roughness'].default_value=.4
        if kind in ('Output','Glow'):
            bs['Emission Color'].default_value=rgba
            bs['Emission Strength'].default_value=.36 if kind=='Output' else 1.1
        mats[kind]=mat
    objs=[]
    for (bone,kind),parts in data.items():
        verts=[];faces=[];ranges=[]
        for name,xyz,fs in parts:
            used,remap=np.unique(fs,return_inverse=True)
            ranges.append([name,len(faces),len(fs)])
            faces.extend((remap.reshape(-1,3)+len(verts)).tolist())
            verts.extend(xyz[used].tolist())
        mesh=bpy.data.meshes.new(bone+' '+kind)
        mesh.from_pydata((np.array(verts,dtype='f')*.001).tolist(),[],faces)
        mesh.update()
        mesh.polygons.foreach_set('use_smooth',np.ones(len(faces),dtype=bool))
        mesh.set_sharp_from_angle(angle=.58)
        mesh.materials.append(mats[kind])
        obj=bpy.data.objects.new(mesh.name,mesh)
        sc.collection.objects.link(obj)
        obj['parts']=json.dumps(ranges)
        obj.vertex_groups.new(name=bone).add(range(len(verts)),1,'REPLACE')
        obj.modifiers.new('Rigid','ARMATURE').object=arm
        objs.append(obj)
    for (bone,prop),values in clips[0][2].items():
        pb=arm.pose.bones[bone]
        attr='location' if prop=='translation' else 'rotation_quaternion'
        for f,value in enumerate(values,1):
            setattr(pb,attr,value)
            pb.keyframe_insert(attr,frame=f,group=bone)
    action=arm.animation_data.action
    action.name='Fuse_Separate'
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for p in fc.keyframe_points:p.interpolation='LINEAR'
    sc.frame_start=1;sc.frame_end=601;sc.frame_set(301)
    sc['source']='12:44 repair';sc['unit']=model
    for frame,name in [(1,'Stand'),(26,'Lift'),(49,'Align'),(178,'Seated'),(195,'Locked'),(230,'Matrix'),(301,'Fused'),(407,'Unlock'),(424,'Lift off'),(601,'Return')]:
        sc.timeline_markers.new(name,frame=frame)
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active
            sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL'
            sp.region_3d.view_location=V((0,0,1.13));sp.region_3d.view_distance=4.4
            sp.region_3d.view_rotation=V((.55,-1,.4)).to_track_quat('Z','Y')
            sp.region_3d.view_perspective='ORTHO'
    bpy.ops.wm.save_as_mainfile(filepath=str(path('WIP.blend')),compress=True)
    export(objs,bind,parents,clips)
    print('DONE',model,len(objs),sum(len(o.data.polygons) for o in objs),len(bind),'bones')

build()
