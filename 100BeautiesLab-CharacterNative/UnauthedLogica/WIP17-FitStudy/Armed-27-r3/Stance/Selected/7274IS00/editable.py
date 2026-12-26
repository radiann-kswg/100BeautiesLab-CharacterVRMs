"""Load a fresh r3 copy. Keep every original part and both actions, add C and check."""
import bpy,sys,json
import numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
r3=here.parents[2]
sys.path.insert(0,str(r3/'Blender/Axis'))
import make as axis
name='7274IS00-Armored-'
path=here/(name+'WIP.vrm')
old=r3/'Axis'/here.name/path.name
src=r3/'Blender/Axis'/here.name/(name+'jointed.blend')
out=here/src.name
desc=json.loads((here/'candidate.json').read_bytes())
assert axis.digest(path)==desc['output'] and axis.digest(old)==desc['source']
assembly='00 C | Front edge'

def add(scene,rig,v):
    col=bpy.data.collections.new(assembly)
    scene.collection.children.link(col)
    for row in desc['sections']:
        key=row['name']
        node,=[n for n in v.nodes if n['name']==key]
        bone,material,positions=axis.unpack(v,node)
        assert bone=='chest' and material==row['material']
        vertices=[];faces=[];ranges=[]
        for i,total in enumerate(row['triangles']):
            begin=len(faces)
            pos=positions[begin*3:(begin+total)*3]
            unique,ix=np.unique(pos,axis=0,return_inverse=True)
            faces.extend((ix.reshape(-1,3)+len(vertices)).tolist())
            vertices.extend(unique.tolist())
            ranges.append([f'Front C {material} {i+1}',begin,total])
        assert len(faces)*3==len(positions)
        mesh=bpy.data.meshes.new(key)
        mesh.from_pydata(vertices,[],faces)
        mesh.update()
        assert not mesh.validate(clean_customdata=False)
        mesh.materials.append(bpy.data.materials[material])
        obj=bpy.data.objects.new(key,mesh)
        col.objects.link(obj)
        obj.vertex_groups.new(name=bone).add(range(len(vertices)),1,'REPLACE')
        obj.modifiers.new('Rigid','ARMATURE').object=rig
        obj['mount']=obj['area']=bone
        obj['parts']=json.dumps(ranges,separators=(',',':'))
    bpy.context.view_layer.update()

def attachment():
    def tri(obj):
        mesh=obj.data
        idx=np.empty(len(mesh.loops),'i')
        p=np.empty(len(mesh.vertices)*3,'f')
        mesh.loops.foreach_get('vertex_index',idx)
        mesh.vertices.foreach_get('co',p)
        return p.reshape(-1,3)[idx].reshape(-1,3,3)
    def tree(p):
        return BVHTree.FromPolygons(p.reshape(-1,3).tolist(),np.arange(p.size//3).reshape(-1,3).tolist(),all_triangles=True)
    # The base of the central frame meets the original flat frame face.
    original=tree(tri(bpy.data.objects['chest Frame']))
    pieces={}
    for obj in bpy.data.collections[assembly].objects:
        pts=tri(obj)
        for label,start,count in json.loads(obj['parts']):
            part=pts[start:start+count]
            pieces[label]=tree(part)
            if 'IS Frame' in label:
                rim=np.unique(part.reshape(-1,3),axis=0)
                rim=rim[np.abs(rim[:,1]+.351)<1e-6]
                assert len(rim)==8
                gap=max(original.find_nearest(p)[3] for p in rim)*1000
                assert gap<.001,gap
                linked=[label]
    assert len(pieces)==6
    for name in linked:
        for k,t in pieces.items():
            if k not in linked and pieces[name].overlap(t):linked.append(k)
    assert set(linked)==set(pieces),linked
    return dict(joined=len(linked),mountCorners=len(rim),mountMaxGapMm=gap)

def main():
    v=axis.File(path)
    scene,rig=axis.read(src)
    before=axis.compare(scene,rig,axis.File(old))
    if '--check' not in sys.argv:
        if out.exists():raise FileExistsError(out)
        add(scene,rig,v)
        axis.compare(scene,rig,v)
        print('Contact',attachment(),flush=True)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=True)
    scene,rig=axis.read(out)
    report=axis.compare(scene,rig,v)
    assert report['actions']==before['actions']
    assert report['triangles']==before['triangles']+344
    for o in scene.objects:
        if o.type=='MESH':
            assert all(len(v.groups)==1 and v.groups[0].group==0 and v.groups[0].weight==1 for v in o.data.vertices)
    report.update(contact=attachment(),sourceBlend=axis.digest(src),blend=axis.digest(out),
                  sourceVrm=desc['source'],vrm=desc['output'],blender=bpy.app.version_string)
    if '--check' in sys.argv:
        assert report==json.loads((here/'blend-proof.json').read_bytes())
    else:(here/'blend-proof.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(report,flush=True)
if __name__=='__main__':main()
