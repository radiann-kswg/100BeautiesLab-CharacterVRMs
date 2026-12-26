"""Build editable host scenes from Paired r3, then check bones and clips on reopening."""
from pathlib import Path
import sys,json
import bpy
import numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
selected=Path(__file__).resolve().parents[1]
source=selected.parents[1]/'Blender/Paired'
sys.path.insert(0,str(source))
import assemble as a

def linked(col):
    """Every added part must have a surface path into the original model."""
    def tree(v):
        return BVHTree.FromPolygons(v.reshape(-1,3).tolist(),np.arange(v.size//3).reshape(-1,3).tolist(),all_triangles=True)
    added={o.name:tree(a.geo(o)) for o in col.objects}
    stack=[tree(np.concatenate([a.geo(o) for o in bpy.context.scene.objects
                                if o.type=='MESH' and o.name not in added]))]
    while stack:
        surface=stack.pop()
        for name in list(added):
            if surface.overlap(added[name]):stack.append(added.pop(name))
    assert not added,list(added)

def stance(rig,vrm):
    # Apply only rest-pose deltas from the VRM. No animation offsets.
    bones=rig.data.bones
    inverse=vrm.get(vrm.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    goals={vrm.nodes[i]['name']:a.V@(-m[:3,3]) for i,m in zip(vrm.joints,inverse)}
    legs={}
    for side in ('left','right'):
        for part in ('UpperLeg','LowerLeg','Foot'):
            name=side+part
            legs[name]=Vector(goals[name])-bones[name].head_local
    for obj in bpy.context.scene.objects:
        if obj.type=='MESH' and obj.vertex_groups[0].name in legs:
            assert obj.matrix_world==Matrix.Identity(4)
            obj.data.transform(Matrix.Translation(legs[obj.vertex_groups[0].name]))
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    edit=rig.data.edit_bones
    ends={name:edit[name].tail.copy()+dv for name,dv in legs.items()}
    for name,last in ends.items():
        assert not edit[name].use_connect
        edit[name].head=Vector(goals[name])
        edit[name].tail=last
    bpy.ops.object.mode_set(mode='OBJECT')

def build(unit):
    key=a.tag(unit)
    dest=selected/key
    src=source/key/(key+'-Armored-jointed.blend')
    vrm=dest/(key+'-Armored-WIP.vrm')
    desc=json.loads((dest/'assemblies.json').read_bytes())
    d=a.File(vrm)
    assert a.digest(vrm)==desc['result']
    a.open_blend(src)
    base=a.signature()
    rig=bpy.data.objects[key+'-Armored']
    if unit=='LE2':
        stance(rig,d)
    col=bpy.data.collections.new('Stance '+unit+' '+desc['variant'])
    bpy.context.scene.collection.children.link(col)
    count=0
    for entry in desc['sections']:
        name=entry['node']
        node=next(x for x in d.nodes if x.get('name')==name)
        bone,mat,p,normals=a.read_asset(d,node)
        assert bone==entry['mount'] and mat==entry['material']
        offset=0
        for size in entry['parts']:
            end=offset+size
            count+=1
            a.make_part(col,rig,name,'Stance',offset,count,bone,mat,p[offset:end],normals[offset:end])
            offset=end
        assert offset==len(p)
    path=dest/src.name
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=True)
    a.open_blend(path)
    assert a.signature()==base
    linked(bpy.data.collections['Stance '+unit+' '+desc['variant']])
    delta,degrees=a.check(unit,d)
    assert delta<.0005
    rig=bpy.data.objects[key+'-Armored']
    ib=d.get(d.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    bone_error=max(np.linalg.norm(a.V@m[:3,3]+np.array(rig.data.bones[d.nodes[i]['name']].head_local))*1000 for i,m in zip(d.joints,ib))
    assert bone_error<.001,bone_error
    clips=a.motion(unit,d)
    proof=dict(model=key,blend=a.digest(path),source=a.digest(src),vrm=desc['result'],addedParts=count,unlinkedParts=0,
               maxBindAxisErrorMm=delta,maxNormalErrorDegrees=degrees,maxRestBoneErrorMm=float(bone_error),
               actionSignatures=base,clips=clips)
    (dest/'blend-proof.json').write_text(json.dumps(proof,indent=1)+'\n',encoding='utf8')
    print(key,count,delta,bone_error,flush=True)

if __name__=='__main__':
    for unit in ('LE2','LR1'): build(unit)
