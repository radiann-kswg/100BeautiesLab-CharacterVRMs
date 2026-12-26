"""Restore the two generations of service fittings in the native editable scene."""
import sys
import json
import hashlib
from collections import defaultdict
from pathlib import Path

import bpy
import numpy as np

sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
r3=here.parents[1]
study=r3.parent
sys.path.insert(0,str(study/'Armed-27/Tools'))
from packet import digest,origin,packet,tag,File

numbers='181 381 182 382 LE2 LR1 LR3'.split()
V=np.array([[1.,0,0],[0,0,-1],[0,1,0]])
C=np.eye(4)
C[:3,:3]=V


def open_blend(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'


def records(n):
    src=next(origin(n).glob('*-jointed.blend'))
    baseline=next(src.parent.glob('*-WIP.vrm'))
    fitted=packet(n)
    target=r3/'Paired'/tag(n)/fitted.name
    details=json.loads((target.parent/'details.json').read_bytes())
    assert digest(target)==details['result'] and digest(fitted)==details['source']
    paths=src,baseline,fitted,target
    initial,second,third=map(File,paths[1:])
    for a,b in ((initial,second),(second,third)):
        assert a.bin==b.bin[:len(a.bin)]
        for k in ['nodes','meshes','accessors','bufferViews']:
            assert a.doc[k]==b.doc[k][:len(a.doc[k])],(n,k)
        for k in ['skins','animations','materials','extensions']:
            assert a.doc[k]==b.doc[k],(n,k)
    return paths,third,len(initial.nodes),len(second.nodes),details['assemblies']


def service(n):
    # Same approved selection as Armed-27/Tools/fittings.py. In particular,
    # exclude the optional larger fittings from the 181 / 381 studies.
    path=study/'Armed-Detail/Fit'/n/(n+'-service.blend')
    open_blend(path)
    rows=defaultdict(list)
    for o in bpy.data.collections['Service fittings '+n].objects:
        if n in ('181','381') and not o.name.startswith(('Service Pin','Service Keeper')): continue
        mesh=o.data
        mesh.calc_loop_triangles()
        verts=np.empty((len(mesh.vertices),3),'f')
        faces=np.empty((len(mesh.loop_triangles),3),'i')
        mesh.vertices.foreach_get('co',verts.ravel())
        mesh.loop_triangles.foreach_get('vertices',faces.ravel())
        w=np.asarray(o.matrix_world)
        p=verts[faces]@w[:3,:3].T+w[:3,3]
        rows[o['mount'],mesh.materials[0].name].append((o.name,p))
    return rows


def read_asset(d,node):
    p,=d.doc['meshes'][node['mesh']]['primitives']
    a=p['attributes']
    f=d.get(p['indices']).reshape(-1,3)
    k=d.get(a['JOINTS_0'])[:,0]
    assert k.min()==k.max() and (d.get(a['WEIGHTS_0'])==[1,0,0,0]).all()
    bone=d.nodes[d.joints[k[0]]]['name']
    mat=d.doc['materials'][p['material']]['name']
    return bone,mat,(d.get(a['POSITION'])@V.T)[f],(d.get(a['NORMAL'])@V.T)[f]


def make_part(col,rig,mesh_name,part,offset,number,bone,mat,p,normals):
    # Weld only within a fitting so touching moving parts remain independent.
    xyz,rev=np.unique(p.reshape(-1,3),axis=0,return_inverse=True)
    name=f'{number:03d} {bone} {part}'
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(xyz.tolist(),[],rev.reshape(-1,3).tolist())
    mesh.update()
    mesh.materials.append(bpy.data.materials[mat])
    mesh.polygons.foreach_set('use_smooth',np.ones(len(p),dtype=bool))
    mesh.normals_split_custom_set(normals.reshape(-1,3).tolist())
    obj=bpy.data.objects.new(name,mesh)
    col.objects.link(obj)
    obj['area']=bone
    obj['mount']=bone
    obj['parts']=json.dumps([[part,0,len(p)]])
    obj['vrm_source_mesh']=mesh_name
    obj['vrm_first_triangle']=offset
    obj.vertex_groups.new(name=bone).add(list(range(len(xyz))),1.,'REPLACE')
    obj.modifiers.new('Armature','ARMATURE').object=rig


def add(n,rig,d,first,nextrow,detail,old):
    index={item['mesh']:item for item in detail}
    scene=bpy.context.scene
    collections=[]
    for step in ('Service fittings ','R3 fittings '):
        coll=bpy.data.collections.new(step+n)
        scene.collection.children.link(coll)
        collections.append(coll)
    counts=[0,0]
    for j,node in enumerate(d.nodes[first:],first):
        name=node['name']
        bone,mat,p,normals=read_asset(d,node)
        assert bone in rig.data.bones
        gen=int(j>=nextrow)
        if gen:
            row=index.pop(name)
            assert (row['bone'],row['material'])==(bone,mat)
            parts=[(r['part'],r['triangles']) for r in row['parts']]
        else:
            existing=old.pop((bone,mat))
            parts=[(label,len(v)) for label,v in existing]
            assert np.max(np.abs(np.concatenate([v for _,v in existing])-p))<1e-6
        offset=0
        for label,count in parts:
            end=offset+count
            counts[gen]+=1
            make_part(collections[gen],rig,name,label,offset,counts[gen],bone,mat,p[offset:end],normals[offset:end])
            offset=end
        assert len(p)==offset
    assert not index and not old
    return counts


def signature():
    # F-curve coordinates, endpoints and interpolation must survive save/reload.
    desc={}
    for a in bpy.data.actions:
        sig=hashlib.sha256()
        count=0
        for layer in a.layers:
            for strip in layer.strips:
                for group in strip.channelbags:
                    for f in group.fcurves:
                        count+=1
                        sig.update(f'{f.data_path}.{f.array_index}'.encode())
                        for key in ('co','handle_left','handle_right'):
                            buf=np.empty(2*len(f.keyframe_points),'f')
                            f.keyframe_points.foreach_get(key,buf)
                            sig.update(buf.tobytes())
                        buf=np.empty(len(f.keyframe_points),'i')
                        f.keyframe_points.foreach_get('interpolation',buf)
                        sig.update(buf.tobytes())
        desc[a.name]=[count,sig.hexdigest()]
    return desc


def geo(o):
    m=o.data
    m.calc_loop_triangles()
    v=np.empty((len(m.vertices),3),'f')
    f=np.empty((len(m.loop_triangles),3),'i')
    m.vertices.foreach_get('co',v.ravel())
    m.loop_triangles.foreach_get('vertices',f.ravel())
    return v[f]


def link(n,paths,d,first,nextrow,detail,save):
    old=service(n)
    src=paths[0]
    open_blend(src)
    rig=bpy.data.objects[tag(n)+'-Armored']
    base=signature()
    counts=add(n,rig,d,first,nextrow,detail,old)
    print('ADDED',n,counts,flush=True)
    path=here/tag(n)/src.name
    if save:
        path.parent.mkdir(parents=True,exist_ok=True)
        assert not path.exists(),path
        bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=True)
        open_blend(path)
    assert signature()==base
    return counts,base


def check(n,d):
    groups=defaultdict(list)
    for o in bpy.context.scene.objects:
        if o.type=='MESH':
            groups[o.get('vrm_source_mesh',o.name)].append(o)
    err=0.
    angle=0.
    for node in d.nodes:
        if 'mesh' not in node:continue
        name=node['name']
        bone,mat,p,normals=read_asset(d,node)
        obj=sorted(groups.pop(name),key=lambda item:item.get('vrm_first_triangle',0))
        verts=np.concatenate([geo(o) for o in obj])
        assert p.shape==verts.shape,(n,name,p.shape,verts.shape)
        dist=float(np.abs(p-verts).max())*1000
        if dist>.0005:print('MISMATCH',name,dist,flush=True)
        err=max(err,dist)
        if node['name'].startswith('Service '):
            vn=[]
            for o in obj:
                assert all(len(v.groups)==1 and v.groups[0].weight==1 for v in o.data.vertices)
                value=np.empty((len(o.data.loops),3),'f')
                o.data.corner_normals.foreach_get('vector',value.ravel())
                vn.append(value)
            base=normals.reshape(-1,3)
            actual=np.concatenate(vn).astype(float)
            # Blender stores split normals in a quantized tangent basis.
            cross=np.linalg.norm(np.cross(actual,base),axis=1)
            dot=(actual*base).sum(1)
            angle=max(angle,float(np.degrees(np.arctan2(cross,dot)).max()))
        for o in obj:
            assert len(o.vertex_groups)==1 and o.vertex_groups[0].name==bone
            assert o.data.materials[0].name==mat
            assert o.modifiers[0].type=='ARMATURE' and o.modifiers[0].object.name==tag(n)+'-Armored'
    assert not groups,list(groups.keys())[:5]
    print('DELTA',n,err,angle,flush=True)
    return err,angle


def rotations(q):
    x,y,z,w=np.moveaxis(q/np.linalg.norm(q,axis=1,keepdims=True),-1,0)
    return np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),
                     2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),
                     2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1).reshape(-1,3,3)


def motion(n,d):
    rig=bpy.data.objects[tag(n)+'-Armored']
    scene=bpy.context.scene
    parents={c:i for i,node in enumerate(d.nodes) for c in node.get('children',[])}
    offsets=d.get(d.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    extras=[o for o in scene.objects if o.get('vrm_source_mesh')]
    jobs=[(o,geo(o),d.lut[o['mount']]) for o in extras]
    result={}
    assert scene.render.fps==24
    for clip in d.doc['animations']:
        name=clip['name']
        action=bpy.data.actions[name]
        # Inactive channels from a preceding action must not affect the next one.
        rig.animation_data.action=None
        for bone in rig.pose.bones:
            bone.location=(0,0,0)
            bone.rotation_quaternion=(1,0,0,0)
        rig.animation_data.action=action
        rig.animation_data.action_slot=action.slots[0]
        curves={(f.data_path,f.array_index):f for f in action.layers[0].strips[0].channelbags[0].fcurves}
        samples={}
        diff=0.
        for ch in clip['channels']:
            key=ch['target']
            j=key['node']
            bone=d.nodes[j]['name']
            prop=key['path']
            q=d.get(clip['samplers'][ch['sampler']]['output']).astype(float)
            samples[j,prop]=q
            frames=len(q)
            fprop='location' if prop=='translation' else 'rotation_quaternion'
            path=f'pose.bones["{bone}"].{fprop}'
            f=[curves.pop((path,i)) for i in range(q.shape[1])]
            value=np.array([[channel.evaluate(idx) for idx in range(1,frames+1)] for channel in f]).T
            if prop=='translation':
                error=value@V+np.asarray(d.nodes[j]['translation'])-q
            else:
                error=rotations(np.c_[value[:,1:]@V,value[:,0]])-rotations(q)
            diff=max(diff,float(np.max(abs(error))))
        assert diff<1e-5 and not curves,(name,diff,len(curves))
        def pose(j):
            if j in transforms:return transforms[j]
            T=np.tile(np.eye(4),(frames,1,1))
            T[:,:3,3]=samples.get((j,'translation'),d.nodes[j]['translation'])
            if (j,'rotation') in samples:
                T[:,:3,:3]=rotations(samples[j,'rotation'])
            transforms[j]=pose(parents[j])@T if j in parents else T
            return transforms[j]
        transforms={}
        S={j:C@pose(j)@off@C.T for j,off in zip(d.joints,offsets)}
        marks={205:[1,33,88,118,205],96:[1,24,48,72,96],145:[1,36,76,120,145]}[frames]
        max_mm=0.
        for fr in marks:
            scene.frame_set(fr)
            dg=bpy.context.evaluated_depsgraph_get()
            for o,bind,j in jobs:
                ev=o.evaluated_get(dg)
                actual=geo(ev)
                T=S[j][fr-1]
                expected=bind@T[:3,:3].T+T[:3,3]
                delta=float(np.linalg.norm(actual-expected,axis=2).max())*1000
                max_mm=max(max_mm,delta)
        print('POSE',name,frames,diff,max_mm,flush=True)
        assert max_mm<.005,(name,max_mm)
        result[name]=dict(frame_count=frames,channels=len(samples),
                          max_channel_error=diff,sampled=marks,
                          max_fitting_error_mm=max_mm)
    return result


def run(n,mode):
    paths,d,a,b,labels=records(n)
    path=here/tag(n)/paths[0].name
    if mode=='verify':
        open_blend(paths[0])
        sig=signature()
        open_blend(path)
        counts=[len(bpy.data.collections[g+n].objects) for g in ['Service fittings ','R3 fittings ']]
        assert signature()==sig
    else:
        counts,sig=link(n,paths,d,a,b,labels,mode=='write')
    delta,degrees=check(n,d)
    assert delta<.0001
    clips=motion(n,d)
    if mode!='trial':
        report=dict(unit=tag(n),blend=digest(path),source_blend=digest(paths[0]),
                    base_vrm=digest(paths[1]),previous_vrm=digest(paths[2]),paired_vrm=digest(paths[3]),
                    previous_fittings=counts[0],r3_fittings=counts[1],
                    triangles=sum(d.doc['accessors'][p['indices']]['count']//3
                                  for mesh in d.doc['meshes'] for p in mesh['primitives']),
                    max_bind_axis_error_mm=delta,max_fitting_normal_error_deg=degrees,action_signatures=sig,clips=clips)
        (path.parent/'proof.json').write_text(json.dumps(report,indent=1)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    mode=args.pop(0)
    assert mode in ('trial','write','verify')
    for n in args or numbers:
        assert n in numbers
        run(n,mode)
