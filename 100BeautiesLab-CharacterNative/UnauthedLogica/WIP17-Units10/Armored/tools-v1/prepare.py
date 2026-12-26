import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import *
start()
font=bpy.data.fonts.load(sys.argv[-2])
layout={}
for text in [unit,'АМ-ЛГ 7274ИС'+unit,'72','74']:
    curve=bpy.data.curves.new('Mark','FONT')
    curve.font=font;curve.body=text;curve.resolution_u=4;curve.size=100
    obj=bpy.data.objects.new('Mark',curve)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    m=obj.to_mesh()
    m.calc_loop_triangles()
    layout[text]=[[list(m.vertices[i].co[:2]) for i in tri.vertices] for tri in m.loop_triangles]
    obj.to_mesh_clear()
(scratch/'type.json').write_text(json.dumps(layout))
with bpy.data.libraries.load(str(study),link=False) as (a,b):b.collections=[unit]
for o in b.collections[0].objects:bpy.context.scene.collection.objects.link(o)
dg=bpy.context.evaluated_depsgraph_get()
shift=V(({'82':-4400,'89':-2200,'189':0}[unit],0,0))
faces={}
for side,i in sides:
    part,axis,u,p=field(i)
    for ob in b.collections[0].objects:
        if ob.name.split(' ',1)[1].split('.')[0]!=part or (ob.location.x-shift.x)*i<0:continue
        ev=ob.evaluated_get(dg);m=ev.data
        poly=max(m.polygons,key=lambda f:f.area if f.normal.dot(axis)>.999 else 0)
        v=[ev.matrix_world@m.vertices[k].co-shift-p for k in poly.vertices]
        print(side,[(round(a.dot(u),2),round(a.z,2),a.dot(axis)) for a in v])
        assert max(abs(a.dot(axis)) for a in v)<.001
        faces[side]=[(a.dot(u),a.z) for a in v]
(scratch/'faces.json').write_text(json.dumps(faces))
doc=decode(corefile)[0]
print(list(doc['extensions']['VRMC_vrm']['humanoid']['humanBones']))
parts=list(core())
print(len(parts),sum(len(f) for _,_,f,_ in parts),sum(len(f) for k,_,f,_ in parts if reduced(k,len(f))),max(np.linalg.norm(v,axis=1).max() for _,v,_,_ in parts),[k for k,*_ in parts if 'LTI' in k])
