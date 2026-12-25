# dockstill.py <dock07.py> <181.blend> <182.blend> <out.blend> <frame>: the combined machine as a still, for pictures
import bpy,sys,re,math,numpy as np
from mathutils import Matrix,Vector
import os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)));import dockmotion;code=dockmotion.code(sys.argv[1])
exec(compile(code,'dock','exec'));f=int(sys.argv[5]);d={k:np.array(m) for k,m in transforms(f).items()}
def bake(p,alice,out,tag):
    bpy.ops.wm.open_mainfile(filepath=p);bpy.context.scene.frame_set(1);arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0];P={q.name:np.array(q.matrix)@np.linalg.inv(np.array(arm.data.bones[q.name].matrix_local)) for q in arm.pose.bones}
    for o in list(bpy.data.objects):
        if o.type!='MESH' or o.name.startswith('Core_'): bpy.data.objects.remove(o);continue
        bn=o.vertex_groups[0].name;M=d[owner(alice,o.name,bn)]@P[bn];o.modifiers.clear();o.parent=None;o.matrix_world=Matrix.Identity(4);o.vertex_groups.clear()
        if o.data.shape_keys: o.shape_key_clear()
        if o.data.users>1: o.data=o.data.copy()
        o.data.transform(Matrix(M));o.name=tag+o.name
    bpy.ops.wm.save_as_mainfile(filepath=out)
bake(sys.argv[3],False,sys.argv[4]+'.b.blend','182 ');bake(sys.argv[2],True,sys.argv[4],'181 ')
with bpy.data.libraries.load(sys.argv[4]+'.b.blend') as (s,t): t.objects=[n for n in s.objects if n.startswith('182 ')]
for o in t.objects: bpy.context.scene.collection.objects.link(o)
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[4]);V=np.array([v for o in bpy.data.objects if o.type=='MESH' for v in o.bound_box]);print('bbox',V.min(0),V.max(0))
