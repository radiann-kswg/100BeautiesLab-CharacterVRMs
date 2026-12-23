# Keep the model on the ground: add to the root bone's location so that the lowest vertex never goes below z=0.
import bpy,sys,numpy as np
from mathutils import Vector
src,out=sys.argv[1],sys.argv[2]
bpy.ops.wm.open_mainfile(filepath=src);s=bpy.context.scene
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
roots=[b.name for b in arm.data.bones if b.parent is None];print('roots',roots)
ms=[o for o in bpy.data.objects if o.type=='MESH' and not o.hide_render]
def minz():
    dg=bpy.context.evaluated_depsgraph_get();z=1e9
    for o in ms:
        e=o.evaluated_get(dg);m=e.to_mesh()
        if len(m.vertices):
            co=np.empty(len(m.vertices)*3);m.vertices.foreach_get('co',co);co=co.reshape(-1,3)
            M=np.array(e.matrix_world);z=min(z,float((co@M[:3,:3].T+M[:3,3])[:,2].min()))
        e.to_mesh_clear()
    return z
NF=205;mz=[]
for f in range(1,NF+1): s.frame_set(f);mz.append(minz())
mz=np.array(mz);print('min z before (mm): min %.1f at f%d; frames below -0.5mm: %d'%(mz.min()*1000,mz.argmin()+1,(mz<-0.0005).sum()))
if '--check' in sys.argv: sys.exit()
add=np.maximum(0,-mz)
a=bpy.data.actions['CoreDeploy'];fcs=[fc for l in a.layers for st in l.strips for cb in st.channelbags for fc in cb.fcurves]
for rn in roots:
    b=arm.data.bones[rn];Rm=(arm.matrix_world.to_3x3()@b.matrix_local.to_3x3()).inverted()
    dl=[Rm@Vector((0,0,float(x))) for x in add]
    for ax in range(3):
        fc=[c for c in fcs if c.data_path=='pose.bones["%s"].location'%rn and c.array_index==ax]
        if not fc:
            if max(abs(d[ax]) for d in dl)<1e-9: continue
            raise SystemExit('no location curve on root '+rn+' axis %d'%ax)
        fc=fc[0];base=[fc.evaluate(f) for f in range(1,NF+1)]
        if len(fc.keyframe_points)!=NF:
            fc.keyframe_points.clear();fc.keyframe_points.add(NF)
        for i,k in enumerate(fc.keyframe_points):
            v=base[i]+dl[i][ax];k.co=(i+1,v);k.handle_left=(i+0.67,v);k.handle_right=(i+1.33,v);k.interpolation='LINEAR'
        fc.update()
mz2=[]
for f in range(1,NF+1): s.frame_set(f);mz2.append(minz())
mz2=np.array(mz2);print('min z after (mm): min %.2f max %.2f'%(mz2.min()*1000,mz2.max()*1000))
bpy.ops.wm.save_as_mainfile(filepath=out,copy=True,compress=True)
