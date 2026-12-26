"""Create a local editable A, then reopen and compare bones, mesh and keys to the VRM."""
import bpy,json,sys
from mathutils import Vector
from pathlib import Path
import numpy as np

sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[1]
src=root.parents[1]/'Blender/Axis'
sys.path.insert(0,str(src))
import make as axis

def build():
    out=root/'7274IS06'
    desc=json.loads((out/'drive.json').read_bytes())
    model=out/'7274IS06-Armored-WIP.vrm'
    assert axis.digest(model)==desc['output']
    v=axis.File(model)
    source=src/out.name/'7274IS06-Armored-jointed.blend'
    dest=out/source.name
    scene,rig=axis.read(source)
    cache=root.parents[5]/'.cache/stance-selected/drive'
    resplit=json.loads((cache/'parts.json').read_bytes())
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode='EDIT')
    for key,(x,y,z) in desc['offsetsMm'].items():
        b=rig.data.edit_bones[key]
        assert not b.use_connect
        d=Vector((x,-z,y))*.001
        b.head+=d
        b.tail+=d
    bpy.ops.object.mode_set(mode='OBJECT')
    collection=bpy.data.collections.new('Drive 06 A')
    scene.collection.children.link(collection)
    for node in v.nodes:
        if 'mesh' not in node: continue
        name=node['name']
        key,material,p=axis.unpack(v,node)
        obj=scene.objects.get(name)
        if name not in resplit:
            mesh=obj.data
            idx=np.empty(len(mesh.loops),'i')
            mesh.loops.foreach_get('vertex_index',idx)
            coords=np.empty(len(mesh.vertices)*3,'f')
            mesh.vertices.foreach_get('co',coords)
            coords=coords.reshape(-1,3)
            if axis.discrepancy(p,coords[idx])>1.e-6:
                coords[idx]=p
                mesh.vertices.foreach_set('co',coords.ravel())
                mesh.update()
            continue
        ranges=resplit.pop(name)
        verts,faces=[],[]
        for _,first,n in ranges:
            pts=p[first*3:(first+n)*3]
            corners,indices=np.unique(pts,axis=0,return_inverse=True)
            faces.extend((indices.reshape(-1,3)+len(verts)).tolist())
            verts.extend(corners.tolist())
        mesh=bpy.data.meshes.new(name+' A')
        mesh.from_pydata(verts,[],faces)
        mesh.update()
        assert not mesh.validate(clean_customdata=False),name
        mesh.materials.append(bpy.data.materials[material])
        if obj is None:
            obj=bpy.data.objects.new(name,mesh)
            collection.objects.link(obj)
            obj.modifiers.new('Rigid','ARMATURE').object=rig
        else:
            obj.data=mesh
        obj['area']=obj['mount']=key
        obj['parts']=json.dumps(ranges,separators=(',',':'))
        group=obj.vertex_groups.get(key) or obj.vertex_groups.new(name=key)
        group.add(range(len(verts)),1,'REPLACE')
    assert not resplit
    bpy.context.view_layer.update()
    axis.compare(scene,rig,v)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=True)
    scene,rig=axis.read(dest)
    check=axis.compare(scene,rig,v)
    for obj in scene.objects:
        if obj.type=='MESH':
            assert all(len(p.groups)==1 and p.groups[0].group==0 and p.groups[0].weight==1 for p in obj.data.vertices)
    check.update(sourceBlend=axis.digest(source),blend=axis.digest(dest),vrm=desc['output'],blender=bpy.app.version_string)
    print(check,flush=True)
    (out/'verify-blend.json').write_text(json.dumps(check,indent=2)+'\n',encoding='utf8')

if __name__=='__main__':build()
