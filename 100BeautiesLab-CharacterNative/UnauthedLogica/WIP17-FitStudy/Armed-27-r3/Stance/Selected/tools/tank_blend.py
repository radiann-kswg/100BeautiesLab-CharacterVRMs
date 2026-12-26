"""Rebuild the editable ID1 tracked prototype from the original rig and selected VRM.
Run in an isolated Blender using --factory-startup --disable-autoexec --offline-mode -t 1.
"""
from pathlib import Path
import sys,json
import bpy
from mathutils import Vector
import numpy as np

sys.dont_write_bytecode=True
selected=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(selected.parents[1]/'Blender/Axis'))
import make as axis

key='755IU-ID1'
folder=selected/key
vrm=folder/(key+'-Armored-WIP.vrm')
source=selected.parents[3]/'755IUAutomatons/Armed'/key/(key+'-Armored-jointed.blend')
destination=folder/source.name
proof=folder/'blend-proof.json'

def expand_rig(rig,v):
    parents={j:i for i,n in enumerate(v.nodes) for j in n.get('children',())}
    inv=v.get(v.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    assert np.allclose(inv[:,:3,:3],np.eye(3))
    pivots=axis.to_blender(-inv[:,:3,3])
    original={b.name:b.head_local.copy() for b in rig.data.bones}
    assert len(original)==40 and set(original).issubset(v.lut)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    edit=rig.data.edit_bones
    names=[]
    for i,j in enumerate(v.joints):
        name=v.nodes[j]['name']
        if name in original:
            assert np.allclose(original[name],pivots[i],atol=1e-6)
            continue
        assert v.nodes[parents[j]]['name']=='hips'
        b=edit.new(name)
        assert name==b.name
        b.head=Vector(pivots[i])
        b.tail=b.head+Vector((0,.02,0))
        b.parent=edit['hips']
        b.use_connect=False
        names.append(name)
    bpy.ops.object.mode_set(mode='OBJECT')
    for name in names:rig.pose.bones[name].rotation_mode='QUATERNION'
    return set(names)

def add_drive(rig,v,added):
    clip,=[c for c in v.doc['animations'] if c['name']=='TrackDrive']
    assert clip['name'] not in bpy.data.actions
    action=bpy.data.actions.new(clip['name'])
    action.use_fake_user=True
    slot=action.slots.new(id_type='OBJECT',name=rig.name)
    bag=action.layers.new('TrackDrive').strips.new(type='KEYFRAME').channelbags.new(slot)
    touched=set()
    for channel in clip['channels']:
        target=channel['target']
        n=v.nodes[target['node']]
        touched.add(n['name'])
        assert n['name'] in added
        tr=clip['samplers'][channel['sampler']]
        frames=v.get(tr['input']).ravel()*24+1
        assert tr.get('interpolation','LINEAR')=='LINEAR'
        xyz=v.get(tr['output'])
        if target['path']=='translation':
            prop='location'
            values=axis.to_blender(xyz-np.asarray(n['translation']))
        else:
            assert target['path']=='rotation'
            prop='rotation_quaternion'
            values=xyz[:,[3,0,2,1]]*[1,1,-1,1]
        path=rig.pose.bones[n['name']].path_from_id(prop)
        for i,y in enumerate(values.T):
            fc=bag.fcurves.new(path,index=i)
            pts=fc.keyframe_points
            pts.add(len(frames))
            pts.foreach_set('co',np.column_stack((np.rint(frames),y)).astype('f').ravel())
            linear=pts[0].bl_rna.properties['interpolation'].enum_items['LINEAR'].value
            pts.foreach_set('interpolation',np.full(len(frames),linear,'i'))
            fc.update()
    assert touched==added,(len(added),added-touched)
    return len(bag.fcurves)

def components(v):
    for node in v.nodes:
        if 'mesh' not in node:continue
        pr,=v.doc['meshes'][node['mesh']]['primitives']
        attr=pr['attributes']
        assert np.all(v.get(attr['WEIGHTS_0'])==[1,0,0,0])
        ix=v.get(pr['indices']).ravel()
        joints=v.get(attr['JOINTS_0'])[ix,0]
        assert np.all(joints.reshape(-1,3)==joints[::3,None])
        pos=axis.to_blender(v.get(attr['POSITION'])[ix])
        norm=axis.to_blender(v.get(attr['NORMAL'])[ix])
        material=v.doc['materials'][pr['material']]['name']
        yield node['name'],material,pos,norm,joints

def corners(mesh):
    idx=np.empty(len(mesh.loops),'i')
    mesh.loops.foreach_get('vertex_index',idx)
    xyz=np.empty(len(mesh.vertices)*3,'f')
    mesh.vertices.foreach_get('co',xyz)
    return idx,xyz.reshape(-1,3)

def sync(scene,rig,v,keys):
    objects={o.name:o for o in scene.objects if o.type=='MESH'}
    collection=bpy.data.collections.new('ID1 | TrackDrive')
    scene.collection.children.link(collection)
    changed=[]
    for name,mat,pos,norm,joints in components(v):
        obj=objects.pop(name,None)
        if obj and len(obj.data.loops)==len(pos) and len(obj.vertex_groups)==1:
            ids,pts=corners(obj.data)
            if (np.all(joints==joints[0]) and obj.vertex_groups[0].name==keys[joints[0]]
                    and obj.data.materials[0].name==mat):
                diff=pos-pts[ids]
                if np.max(np.abs(diff))<1.e-6:continue
                if np.max(np.ptp(diff,axis=0))<1.e-6:
                    pts[ids]=pos
                    obj.data.vertices.foreach_set('co',pts.ravel())
                    obj.data.update()
                    continue
        # A batched mesh may contain geometry belonging to many different bones.
        # Weld only within a rigid group; never weld touching moving parts.
        changed.append(name)
        # Each saddle has four 20-triangle blocks. Adjacent blocks deliberately
        # share a flat mating face, so their vertices must stay independent.
        block=np.arange(len(pos))//60 if name.endswith('Saddle') else np.zeros(len(pos))
        data,ix=np.unique(np.column_stack((joints,pos,block)),axis=0,return_inverse=True)
        mesh=bpy.data.meshes.new(name+' | Drive')
        mesh.from_pydata(data[:,1:4].tolist(),[],ix.reshape(-1,3).tolist())
        mesh.update()
        assert not mesh.validate(clean_customdata=False),name
        mesh.materials.append(bpy.data.materials[mat])
        if obj is None:
            obj=bpy.data.objects.new(name,mesh)
            assert obj.name==name
            collection.objects.link(obj)
            obj.modifiers.new('Rigid','ARMATURE').object=rig
            obj['area']='TrackDrive'
        else:
            obj.vertex_groups.clear()
            obj.data=mesh
        for j in np.unique(joints):
            vg=obj.vertex_groups.new(name=keys[j])
            vg.add(np.flatnonzero(data[:,0]==j).tolist(),1.,'REPLACE')
        # Preserve glTF per-corner normals on the new geometry only.
        mesh.polygons.foreach_set('use_smooth',np.ones(len(mesh.polygons),bool))
        mesh.normals_split_custom_set(norm.tolist())
        mesh.update()
        boundary=np.r_[0,np.flatnonzero(np.diff(joints[::3])!=0)+1,len(joints)//3]
        obj['parts']=json.dumps([[keys[joints[int(a)*3]],int(a),int(b-a)]
                                 for a,b in zip(boundary,boundary[1:])],separators=(',',':'))
    # Only the isolated in-memory copy is altered. The original remains on disk.
    for obj in objects.values():bpy.data.objects.remove(obj,do_unlink=True)
    bpy.context.view_layer.update()
    return changed

def verify_slots(scene,v):
    errors={}
    for node in v.nodes:
        if 'mesh' not in node:continue
        prim,=v.doc['meshes'][node['mesh']]['primitives']
        mat=v.doc['materials'][prim['material']]
        if not mat.get('emissiveTexture'):continue
        name=node['name']
        mesh=scene.objects[name].data
        assert len(mesh.uv_layers)==1 and 'TEXCOORD_0' in prim['attributes'],name
        indices=v.get(prim['indices']).ravel()
        coords=v.get(prim['attributes']['TEXCOORD_0'])[indices]
        coords[:,1]=1-coords[:,1]
        actual=np.array([loop.uv[:] for loop in mesh.uv_layers.active.data])
        errors[name]=axis.discrepancy(coords,actual)
        assert errors[name]<1.e-6,(name,errors[name])
    assert len(errors)==4
    return errors

def compare(scene,rig,v,keys,changed):
    objects={o.name:o for o in scene.objects if o.type=='MESH'}
    max_dist=0.;min_dot=1.;triangles=0;groups=0;batched=0
    for name,mat,pos,norm,joints in components(v):
        obj=objects.pop(name)
        assert np.allclose(obj.matrix_world,np.eye(4))
        assert (len(obj.modifiers)==1 and obj.modifiers[0].type=='ARMATURE' and
                obj.modifiers[0].object==rig)
        mesh=obj.data
        assert len(mesh.materials)==1 and mesh.materials[0].name==mat,(name,mat)
        ix,xyz=corners(mesh)
        distance=axis.discrepancy(pos,xyz[ix])
        assert distance<1.e-6,(name,distance)
        max_dist=max(max_dist,distance)
        remap=np.asarray([keys.index(g.name) for g in obj.vertex_groups])
        groups+=len(remap)
        batched+=int(len(remap)>1)
        assignments=np.fromiter((p.groups[0].group if len(p.groups)==1 and p.groups[0].weight==1
                                  else -1 for p in mesh.vertices),dtype='i')
        assert assignments.min()>=0 and np.array_equal(remap[assignments][ix],joints),name
        if name in changed:
            normals=np.empty(len(mesh.loops)*3,'f')
            mesh.corner_normals.foreach_get('vector',normals)
            dot=np.einsum('ij,ij->i',normals.reshape(-1,3),norm).min()
            assert dot>.9999,(name,dot)
            min_dot=min(min_dot,float(dot))
        triangles+=len(mesh.polygons)
    assert not objects
    pivots,actions=axis.check_actions(v,rig)
    return dict(triangles=triangles,rigidGroups=groups,multiBoneMeshes=batched,boneCount=len(keys),
                slotUVMaxError=verify_slots(scene,v),
                maxVertexMm=max_dist*1000,maxPivotMm=pivots,newNormalMinDot=min_dot,actions=actions)

def verify_drive(scene,rig,v,keys):
    """Compare evaluated mesh corners to the VRM in representative track poses."""
    clip,=[c for c in v.doc['animations'] if c['name']=='TrackDrive']
    dynamic=set()
    channels={}
    for ch in clip['channels']:
        i=ch['target']['node']
        dynamic.add(v.joints.index(i))
        channels[i,ch['target']['path']]=v.get(clip['samplers'][ch['sampler']]['output']).astype(float)
    inv=v.get(v.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1).astype(float)
    root=np.array(v.nodes[v.lut['hips']]['translation'])
    # TrackDrive exclusively moves the new direct children of hips.
    samples=[]
    for name,_,pos,_,joints in components(v):
        if not (set(np.unique(joints))&dynamic):continue
        obj=scene.objects[name]
        ix,_=corners(obj.data)
        samples.append((obj,ix,pos[:,[0,2,1]]*[1,1,-1],joints))
    assert samples
    action=bpy.data.actions['TrackDrive']
    rig.animation_data.action=None
    for bone in rig.pose.bones:
        bone.location=(0,0,0)
        bone.rotation_quaternion=(1,0,0,0)
    rig.animation_data.action=action
    rig.animation_data.action_slot=action.slots[0]
    report={}
    initial={}
    loop=0.
    for frame in (1,2,5,37,73,145,217,288,289):
        scene.frame_set(frame)
        depsgraph=bpy.context.evaluated_depsgraph_get()
        transforms=np.tile(np.eye(4),(len(keys),1,1))
        for j in dynamic:
            i=v.joints[j]
            pos=channels.get((i,'translation'))
            translation=v.nodes[i]['translation'] if pos is None else pos[frame-1]
            q=channels[i,'rotation'][frame-1]
            x,y,z,w=q/np.linalg.norm(q)
            t=np.eye(4)
            t[:3,:3]=[[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                       [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                       [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]]
            t[:3,3]=root+translation
            transforms[j]=t@inv[j]
        greatest=0.
        for obj,ix,pos,j in samples:
            mesh=obj.evaluated_get(depsgraph).data
            xyz=np.empty(len(mesh.vertices)*3,'f')
            mesh.vertices.foreach_get('co',xyz)
            actual=xyz.reshape(-1,3)[ix]
            target=np.einsum('ijk,ik->ij',transforms[j,:3,:3],pos)+transforms[j,:3,3]
            error=float(np.linalg.norm(axis.to_blender(target)-actual,axis=1).max())*1000
            greatest=max(greatest,error)
            if frame==1:initial[obj.name]=actual
            if frame==289:loop=max(loop,float(np.linalg.norm(initial[obj.name]-actual,axis=1).max())*1000)
        assert greatest<.002,(frame,greatest)
        report[str(frame)]=greatest
    assert loop<.002
    return dict(meshes=len(samples),sampleMaxMm=report,loopMaxMm=loop)

def run():
    v=axis.File(vrm)
    keys=[v.nodes[j]['name'] for j in v.joints]
    if '--check' in sys.argv:
        desc=json.loads(proof.read_bytes())
        assert desc['vrm']==axis.digest(vrm)
        assert desc['blend']==axis.digest(destination)
        assert desc['source']==axis.digest(source)
        added_count=desc['addedBones']
        count=desc['driveCurves']
        changed=desc['rebuiltMeshes']
    else:
        scene,rig=axis.read(source)
        added=expand_rig(rig,v)
        count=add_drive(rig,v,added)
        added_count=len(added)
        changed=sync(scene,rig,v,keys)
        print('Drive prepared',len(keys),len(changed),count,flush=True)
        compare(scene,rig,v,keys,changed)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(destination),compress=True,relative_remap=True)
    scene,rig=axis.read(destination)
    report=compare(scene,rig,v,keys,changed)
    report.update(source=axis.digest(source),vrm=axis.digest(vrm),blend=axis.digest(destination),
                  addedBones=added_count,driveCurves=count,rebuiltMeshes=changed,blender=bpy.app.version_string,
                  evaluatedTrackDrive=verify_drive(scene,rig,v,keys))
    proof.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('Verified',report['actions'],flush=True)

if __name__=='__main__':run()
