"""Prepare the r3 part index or transfer the selected shapes to editable rig copies."""
from pathlib import Path
import sys
import json
import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
out = Path(__file__).resolve().parents[1]
r3 = out.parents[1]
cache = r3.parents[3]/'.cache/stance-selected/ports'
sys.path.insert(0,str(r3/'Blender/Axis'))
from make import read, compare, unpack, digest, tag, File, to_blender


def renew(obj, key, mat, points, spans):
    """Weld vertices within individual parts, preserving part names and boundaries."""
    vertices, faces = [], []
    for label, first, count in spans:
        assert first == len(faces)
        v, inv = np.unique(points[first*3:(first+count)*3],axis=0,return_inverse=True)
        faces.extend((inv.reshape(-1,3)+len(vertices)).tolist())
        vertices.extend(v.tolist())
    assert len(faces)*3 == len(points)
    mesh = bpy.data.meshes.new(obj.name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    assert not mesh.validate(clean_customdata=False),obj.name
    mesh.materials.append(bpy.data.materials[mat])
    old = obj.data
    obj.data = mesh
    if old and old.users==0:
        bpy.data.meshes.remove(old)
    obj['parts'] = json.dumps(spans,separators=(',',':'))
    if not obj.vertex_groups:
        obj.vertex_groups.new(name=key)
    assert len(obj.vertex_groups)==1 and obj.vertex_groups[0].name==key
    obj.vertex_groups[0].add(range(len(vertices)),1,'REPLACE')


def edit(scene, rig, n, before, after):
    ranges = json.loads((cache/(n+'-ranges.json')).read_bytes())
    collection = bpy.data.collections.new('Stance '+tag(n))
    scene.collection.children.link(collection)
    collection.color_tag = 'COLOR_04'
    for i,node in enumerate(after.nodes):
        if 'mesh' not in node:
            continue
        key,mat,points = unpack(after,node)
        name = node['name']
        if i >= len(before.nodes):
            obj = bpy.data.objects.new(name,bpy.data.meshes.new(name))
            obj['area'] = obj['mount'] = key
            collection.objects.link(obj)
            obj.modifiers.new('Rigid','ARMATURE').object = rig
        else:
            obj = scene.objects[name]
        if name in ranges:
            renew(obj,key,mat,points,ranges.pop(name))
        else:
            prior = unpack(before,before.nodes[i])[2]
            delta = points-prior
            assert np.ptp(delta,axis=0).max()<1e-6
            if np.any(delta):
                data = obj.data.vertices
                v = np.empty(len(data)*3,dtype='f')
                data.foreach_get('co',v)
                v.reshape(-1,3)[:] += delta.mean(0)
                data.foreach_set('co',v)
                obj.data.update()
    assert not ranges
    if n=='89':
        bpy.context.view_layer.objects.active = rig
        bpy.ops.object.mode_set(mode='EDIT')
        bind = after.get(after.skin['inverseBindMatrices'])
        for j,point in zip(after.joints,to_blender(-bind[:,12:15])):
            b = rig.data.edit_bones[after.nodes[j]['name']]
            assert not b.use_connect
            move = Vector(point)-b.head
            b.head += move
            b.tail += move
        bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()


def make(n, mode):
    src = next((r3/'Blender/Axis'/tag(n)).glob('*.blend'))
    scene, rig = read(src)
    if mode=='--extract':
        cache.mkdir(parents=True,exist_ok=True)
        groups = {o.name:json.loads(o['parts']) for o in scene.objects if o.type=='MESH'}
        (cache/(n+'.json')).write_text(json.dumps(groups),encoding='utf8')
        return
    path = out/tag(n)
    output = path/src.name
    base = next((r3/'Axis'/tag(n)).glob('*.vrm'))
    vrm = path/base.name
    info = json.loads((path/'ports.json').read_bytes())
    assert digest(base)==info['source'] and digest(vrm)==info['output']
    before, after = File(base), File(vrm)
    old = compare(scene,rig,before)
    if mode in ('--make','--rebuild'):
        if output.exists() and (mode!='--rebuild' or
                digest(output)!=json.loads((path/'check.json').read_bytes())['blend']):
            raise FileExistsError(output)
        edit(scene,rig,n,before,after)
        compare(scene,rig,after)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True,relative_remap=True)
    scene, rig = read(output)
    new = compare(scene,rig,after)
    assert old['actions'] == new['actions'] and new['triangles']==info['triangles']
    for o in scene.objects:
        if o.type=='MESH':
            assert all(len(v.groups)==1 and v.groups[0].weight==1 for v in o.data.vertices)
    report = dict(model=tag(n),blender=bpy.app.version_string,sourceBlend=digest(src),
                  vrm=digest(vrm),blend=digest(output),**new)
    check = path/'check.json'
    if mode in ('--make','--rebuild'):
        check.write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    else:
        assert json.loads(check.read_bytes())==report
    print('Verified',n,new,flush=True)


if __name__=='__main__':
    mode,*ids = sys.argv[sys.argv.index('--')+1:]
    assert mode in ['--extract','--make','--rebuild','--check']
    for n in ids or ['89','189']:
        assert n in ('89','189')
        make(n,mode)
