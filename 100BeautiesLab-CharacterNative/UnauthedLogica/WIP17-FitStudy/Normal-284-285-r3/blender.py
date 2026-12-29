"""Create an editable rigid armature in Blender 5.3, then reread its complete motion.
blender -b --factory-startup -t 2 --python-exit-code 1 -P blender.py --
"""
import bpy
import bmesh
import hashlib
import json
import numpy as np
import os, sys
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
from pathlib import Path
assert bpy.app.background and not bpy.data.filepath and sys.argv[-1]=='--'
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
sys.dont_write_bytecode=True
from export import animation, rotate, payload, sha, geo

def build(m):
    name=m['model']
    dest=here/'Models'/name/(name+'-R3.blend')
    if os.getenv('FOLD28_READ_ONLY'):
        poses={g:(p,r) for g,p,r in animation(m)}
        labels=[f"{i:03d} {p['name']}" for i,p in enumerate(m['parts'])]
        return check(dest,m,poses,labels)
    if dest.exists():
        token=os.getenv('REBUILD_FOLD28')
        recorded=json.loads((here/'blender.json').read_text('utf8'))
        if token!=name or sha(dest)!=recorded[name[-3:]]['blend']:
            raise FileExistsError(dest)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.context.preferences.filepaths.save_version=0
    sc=bpy.context.scene
    sc.unit_settings.system='METRIC'
    sc.unit_settings.scale_length=.001
    sc.unit_settings.length_unit='MILLIMETERS'
    sc.cycles.device='CPU'
    sc.frame_start,sc.frame_end=1,205
    sc.render.fps=24
    sc.render.engine='BLENDER_WORKBENCH'
    for f,title in zip([1,88,*payload['frames']],['Core','Normal','Close','Release','Lift','Stack','Knees','Rotate','Approach','Sphere','Core']):
        sc.timeline_markers.new(title,frame=f)
    mats={}
    for k,c in payload['colors'].items():
        mat=bpy.data.materials.new(k)
        mat.diffuse_color=(*((np.array(list(bytes.fromhex(c[1:]))) /255)**2.2),1.)
        mat.use_nodes=True
        mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=mat.diffuse_color
        mats[k]=mat
    sk=bpy.data.armatures.new(name)
    arm=bpy.data.objects.new(name,sk)
    sc.collection.objects.link(arm)
    sk.display_type='STICK'
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    root=sk.edit_bones.new('hips')
    root.head=(0,0,240)
    root.tail=(0,30,240)
    poses={g:(p,r) for g,p,r in animation(m)}
    for g,(p,r) in poses.items():
        b=sk.edit_bones.new('R3_'+g)
        b.parent=root
        b.head=Vector(p[87]); b.tail=b.head+Vector((0,25,0))
    bpy.ops.object.mode_set(mode='OBJECT')
    for g,(p,r) in poses.items():
        b=arm.pose.bones.get('R3_'+g)
        b.rotation_mode='XYZ'
        for i in range(205):
            b.location=p[i]-p[87]
            b.rotation_euler=(np.deg2rad(r[i]-r[87]),0,0)
            b.keyframe_insert('location',frame=i+1,group=b.name)
            b.keyframe_insert('rotation_euler',frame=i+1,group=b.name)
    for action in bpy.data.actions:
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for key in curve.keyframe_points:key.interpolation='LINEAR'
                        curve.update()
    labels=[]
    for i,p in enumerate(m['parts']):
        g=p['g'];pos,r=poses[g]
        points=(np.array(p['v'])-m['groups'][g]['pivot'])@rotate(r[87]).T+pos[87]
        label=f"{i:03d} {p['name']}"
        labels.append(label)
        mesh=bpy.data.meshes.new(label)
        mesh.from_pydata(points.tolist(),[],p['f'])
        mesh.update()
        bm=bmesh.new(); bm.from_mesh(mesh)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges) and bm.calc_volume(signed=True)>0
        bm.free()
        obj=bpy.data.objects.new(label,mesh)
        sc.collection.objects.link(obj)
        obj.data.materials.append(mats[p['paint']])
        obj.parent=arm
        group=obj.vertex_groups.new(name='R3_'+g)
        group.add(list(range(len(points))),1,'REPLACE')
        obj.modifiers.new('Rigid','ARMATURE').object=arm
    sc.frame_set(88)
    arm.select_set(False)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                v=area.spaces.active
                v.shading.color_type='MATERIAL'
                v.overlay.show_overlays=False
                reg=v.region_3d
                reg.view_location=(0,0,330)
                reg.view_rotation=Vector((.26,-1,.15)).to_track_quat('Z','Y')
                reg.view_distance=1460
                reg.view_perspective='ORTHO'
                v.clip_end=20000
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
    return check(dest,m,poses,labels)

def check(dest,m,poses,labels):
    name=m['model']
    bpy.ops.wm.open_mainfile(filepath=str(dest))
    sc=bpy.context.scene
    objs=[bpy.data.objects.get(n) for n in labels]
    for o in objs:
        bm=bmesh.new()
        bm.from_mesh(o.data)
        assert all(e.is_manifold and e.is_contiguous for e in bm.edges) and bm.calc_volume(signed=True)>0
        bm.free()
    err=0.;contacts=[];closed=[]
    for f in range(1,206):
        sc.frame_set(f)
        dep=bpy.context.evaluated_depsgraph_get()
        v=[]
        for o,p in zip(objs,m['parts']):
            e=o.evaluated_get(dep)
            points=np.empty(len(e.data.vertices)*3,dtype='f')
            e.data.vertices.foreach_get('co',points)
            xyz=points.reshape(-1,3)
            g=p['g'];pos,r=poses[g]
            expected=(np.array(p['v'])-m['groups'][g]['pivot'])@rotate(r[f-1]).T+pos[f-1]
            err=max(err,float(np.linalg.norm(xyz-expected,axis=1).max()))
            v.append(xyz)
        if f in (1,205):
            closed.append(float(np.linalg.norm(np.vstack(v)-[0,0,174.7],axis=1).max()))
        lo=np.array([a.min(0) for a in v]);hi=np.array([a.max(0) for a in v])
        near=(lo[:,None]<=hi[None,:]).all(-1)
        trees={}
        for a,b in zip(*np.where(np.triu(near&near.T,1))):
            for i in (a,b):
                if i not in trees:trees[i]=BVHTree.FromPolygons(v[i].tolist(),m['parts'][i]['f'],all_triangles=True)
            if trees[a].overlap(trees[b]): contacts.append([f,int(a),int(b)])
    print(name,len(contacts),contacts[:4],err,closed,flush=True)
    assert err<.001 and max(closed)<175 and not contacts
    return dict(blender=bpy.app.version_string, geometry=sha(geo), blend=sha(dest),frames=205,
                meshes=len(objs),groups=len(poses), manifold=True, maxErrorMm=err,radii=closed,
                surfaceIntersections=contacts,pairsPerFrame=len(objs)*(len(objs)-1)//2)
if os.getenv('REBUILD_FOLD28'):
    out=json.loads((here/'blender.json').read_text('utf8'))
    for k,m in payload['units'].items():
        if m['model']==os.environ['REBUILD_FOLD28']:out[k]=build(m)
else:
    out={k:build(m) for k,m in payload['units'].items()}
(here/'blender.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf8')
