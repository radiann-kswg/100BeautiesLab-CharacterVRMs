"""Apply clocked WIP16 armature transformations to the new 381 inlays and sockets."""
import bpy, numpy as np, sys
from pathlib import Path
from mathutils import Vector,Matrix
U=Path(__file__).resolve().parents[2]
src=U/'WIP16/series16/7274IS181/7274IS181-jointed.blend'
layers,out=sys.argv[sys.argv.index('--')+1:]
target=Path(out).resolve()/'7274IS381/7274IS381-jointed.blend'
assert not target.exists()
if not hasattr(bpy.types.Armature,'vrm_addon_extension'):
    assert bpy.ops.preferences.addon_enable(module='bl_ext.blender_org.vrm')=={'FINISHED'}
bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False,load_ui=False)
s=bpy.context.scene;s.frame_set(88)
rig,=[o for o in s.objects if o.type=='ARMATURE']
rig.name=rig.data.name='7274IS381'
meta=rig.data.vrm_addon_extension.vrm1.meta
meta.vrm_name='7274IS381 / rigid mechanism study';meta.version='WIP17-pilot'
s['Source']='WIP16 181 plate arm, ground correction retained'
for ob in s.objects:
    if ob.name in ('Seat no 181','V2_no 181'):ob.name=ob.name.replace('181','381')
def attach(name,pts,tri,group,mat):
    # data in posed world mm -> donor bone's bind space in metres
    bone=rig.pose.bones[group]
    inv=np.asarray(bone.bone.matrix_local@bone.matrix.inverted())
    vs=(pts*.001)@inv[:3,:3].T+inv[:3,3]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vs.tolist(),[],tri);mesh.update()
    mesh.materials.append(bpy.data.materials[mat])
    o=bpy.data.objects.new(name,mesh)
    s.collection.objects.link(o)
    o.vertex_groups.new(name=group).add(list(range(len(vs))),1,'REPLACE')
    o.modifiers.new('Rigid','ARMATURE').object=rig
    return o
bpy.context.view_layer.update()
for name,x in np.load(layers).items():
    old=s.objects.get(name)
    if old:
        group=old.vertex_groups[0].name;material=old.data.materials[0].name
        bpy.data.objects.remove(old,do_unlink=True)
    else:
        assert name=='Select S0 S1 S2'
        group='Guide001';material='v2_amber'
    vs,indices=np.unique(x.reshape(-1,3).round(6),axis=0,return_inverse=True)
    faces=indices.reshape(-1,3)
    faces=faces[(faces[:,0]!=faces[:,1])&(faces[:,1]!=faces[:,2])&(faces[:,0]!=faces[:,2])]
    attach(name,vs,faces.tolist(),group,material)
def turn(name,profile,mat):
    # Revolve a closed profile. The outer ring has a bored centre and a bevel.
    pts=[];tri=[];N=32
    for r,h in profile:
        for j in range(N):
            t=2*np.pi*j/N
            pts.append(origin+normal*h+r*(a*np.cos(t)+b*np.sin(t)))
    for i in range(len(profile)):
        k=(i+1)%len(profile)
        for j in range(N):
            l=(j+1)%N
            tri.append([i*N+j,i*N+l,k*N+l,k*N+j])
    attach('381 '+port+' '+name,np.array(pts),tri,group,mat)
for side,group,port in [(1,'Guide009','nG'),(-1,'Guide007','nP')]:
    origin=np.array([side*48,76.65,353.])
    normal=np.array([side*.268,1.,-.077]);normal/=np.linalg.norm(normal)
    a=np.cross([0.,0.,1.],normal);a/=np.linalg.norm(a)
    b=np.cross(normal,a)
    turn('bezel',[(5.9,-.55),(10.4,-.55),(10.4,1.7),(8.6,3.4),(6.5,3.4),(5.9,2.8)],'v2_navy')
    turn('contact',[(4.1,-.4),(5.92,-.4),(5.92,2.8),(5.3,3.25),(4.1,3.25)],'v2_brass')
    turn('well',[(.02,-.35),(4.12,-.35),(4.12,.6),(.02,.6)],'v2_black')
    turn('signal',[(.02,.58),(2.48,.58),(2.48,1.1),(.02,1.1)],'v2_cyan' if side>0 else 'v2_amber')
bpy.context.view_layer.update()
assert s.frame_start==1 and s.frame_end==205
target.parent.mkdir(parents=True,exist_ok=True)
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)=={'FINISHED'}
