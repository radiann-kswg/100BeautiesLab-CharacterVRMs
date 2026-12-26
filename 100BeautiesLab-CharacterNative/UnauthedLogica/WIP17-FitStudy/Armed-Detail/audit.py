"""Inspect the actual saved Blender copies and compare against the originating mesh data."""
from pathlib import Path
from hashlib import sha256
from collections import Counter
import bpy,bmesh,numpy as np,json,sys

def load(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    return list(bpy.context.scene.objects)
def signature(o):
    me=o.data
    if o.type=='MESH':
        v=np.empty(3*len(me.vertices),dtype='f')
        ix=np.empty(len(me.loops),dtype=np.int32)
        me.vertices.foreach_get('co',v)
        me.loops.foreach_get('vertex_index',ix)
        data=sha256(v.tobytes()+ix.tobytes()).hexdigest()
    else:data=me.name
    return o.type,data,tuple(m.name for m in me.materials if m),tuple(g.name for g in o.vertex_groups)
def actions():
    # Named slots with layered action curves in Blender 5.3.
    return sorted((a.name,fc.data_path,fc.array_index,tuple(tuple(pt.co) for pt in fc.keyframe_points))
        for a in bpy.data.actions for layer in a.layers for strip in layer.strips
        for bag in strip.channelbags for fc in bag.fcurves)
def audit(root,path):
    n=path.parent.name
    fit=json.loads((path.parent/'fit.json').read_text())
    rig='other' in fit
    if rig:src=root/('Armored/7274IS'+n if n.isdigit() else '755IU/Armored/'+n)/fit['source']
    else:src=root/'roughArmed2'/Path(fit['source']).stem/fit['source']
    assert sha256(src.read_bytes()).hexdigest()==fit['hash'],('changed rough',n)
    source=load(src)
    if not rig:source=list(bpy.data.collections[n].objects)
    rows={o.name:signature(o) for o in source if o.type in ('MESH','CURVE')}
    original=actions()
    objects=load(path)
    current={o.name:signature(o) for o in objects if o.type in ('MESH','CURVE') and not o.get('mount')}
    assert rows==current,(n,len(rows),len(current))
    if rig:assert original==actions()
    additions=[o for o in objects if o.get('mount')]
    tri=0
    for obj in additions:
        assert obj.type=='MESH' and not obj.data.shape_keys
        bm=bmesh.new()
        try:
            bm.from_mesh(obj.data)
            assert all(e.is_manifold and e.is_contiguous for e in bm.edges),obj.name
            assert bm.calc_volume(signed=True)>0,obj.name
            assert all(len(f.verts)==3 and f.calc_area()>0 for f in bm.faces)
            tri+=len(bm.faces)
        finally:bm.free()
    assert tri==fit['added'] and not fit['detached'] and not fit.get('other')
    assert tri+fit['base']<=(250000 if rig else 120000)
    print('OK',n,len(rows),len(additions),tri,flush=True)
    return dict(sha256=sha256(path.read_bytes()).hexdigest(),original_objects=len(rows),extra_objects=len(additions),
                added_triangles=tri,material_and_mesh_match=True,action_curves=len(original),closed_additions=True)
root,out=map(lambda v:Path(v).resolve(),sys.argv[-2:])
result={f.parent.name:audit(root,f) for f in sorted(out.glob('Fit/*/*-service.blend'))}
assert len(result)==27
(out/'audit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
