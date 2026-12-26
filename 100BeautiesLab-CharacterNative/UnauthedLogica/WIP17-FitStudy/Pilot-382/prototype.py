"""Apply clocked WIP16 armature transformations to the new 382 inlays and sockets."""
import bpy, numpy as np, sys, json, math
from pathlib import Path
from mathutils import Vector,Matrix
U=Path(__file__).resolve().parents[2]
src=U/'WIP09-Blender-Shared/JointLedger/series/182/7274IS182-jointed.blend'
layers,out=sys.argv[sys.argv.index('--')+1:]
target=Path(out).resolve()/'7274IS382/7274IS382-jointed.blend'
assert not target.exists()
if not hasattr(bpy.types.Armature,'vrm_addon_extension'):
    assert bpy.ops.preferences.addon_enable(module='bl_ext.blender_org.vrm')=={'FINISHED'}
bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False,load_ui=False)
s=bpy.context.scene;s.frame_set(88)
rig,=[o for o in s.objects if o.type=='ARMATURE']
rig.name=rig.data.name='7274IS382'
meta=rig.data.vrm_addon_extension.vrm1.meta
meta.vrm_name='7274IS382 / rigid mechanism study';meta.version='WIP17-pilot'
s['Source']='WIP16 182 ankle correction retained'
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
        assert name.startswith('Cbus ')
        part='V2_hip beam' if name.startswith('Cbus rail') else name[5:]
        group=s.objects[part].vertex_groups[0].name;material='v2_brass'
    if name.endswith('pod window'):material='v2_ivory'
    if name in ('V2_L no','V2_R no'):material='v2_dark'
    vs,indices=np.unique(x.reshape(-1,3).round(6),axis=0,return_inverse=True)
    faces=indices.reshape(-1,3)
    faces=faces[(faces[:,0]!=faces[:,1])&(faces[:,1]!=faces[:,2])&(faces[:,0]!=faces[:,2])]
    attach(name.replace('no 182','no 382'),vs,faces.tolist(),group,material)
def turn(name,profile,mat):
    # Revolve a closed profile. The outer ring has a bored centre and a bevel.
    pts=[];tri=[];N=32
    for r,h in profile:
        for j in range(N):
            t=2*np.pi*j/N
            pts.append(origin+normal*h+.75*r*(a*np.cos(t)+b*np.sin(t)))
    for i in range(len(profile)):
        k=(i+1)%len(profile)
        for j in range(N):
            l=(j+1)%N
            tri.append([i*N+j,i*N+l,k*N+l,k*N+j])
    attach('382 '+port+' '+name,np.array(pts),tri,group,mat)
for side,group,port in [(1,'Guide006','Cn4'),(-1,'Guide006','OVR')]:
    origin=np.array([side*33,-140.95,335.])
    normal=np.array([0.,-1.,0.]);normal/=np.linalg.norm(normal)
    a=np.cross([0.,0.,1.],normal);a/=np.linalg.norm(a)
    b=np.cross(normal,a)
    turn('bezel',[(5.9,-.55),(10.4,-.55),(10.4,1.7),(8.6,3.4),(6.5,3.4),(5.9,2.8)],'v2_dark')
    turn('contact',[(4.1,-.4),(5.92,-.4),(5.92,2.8),(5.3,3.25),(4.1,3.25)],'v2_brass')
    turn('well',[(.02,-.35),(4.12,-.35),(4.12,.6),(.02,.6)],'v2_black')
    turn('signal',[(.02,.58),(4.05,.58),(4.05,2.15),(.02,2.15)],'v2_cyan' if side>0 else 'v2_amber')
bpy.context.view_layer.update()
assert s.frame_start==1 and s.frame_end==205
# Add a vertical-only allowance on the two keys around each donor subframe contact.
lookup=json.loads((Path(__file__).resolve().parents[1]/'host-space.json').read_text(encoding='utf8'))
lift={}
for key,d in lookup['units']['382']['sampled_lift_mm'].items():
    for f in [math.floor(float(key)),math.ceil(float(key))]:
        for frame in (f,206-f):lift[frame]=max(lift.get(frame,0),d+.003)
curves=rig.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
assert abs((rig.matrix_world@rig.data.bones['hips'].matrix_local)[2][1]-1)<1e-6
up,=[c for c in curves if c.data_path=='pose.bones["hips"].location' and c.array_index==1]
assert len(up.keyframe_points)==205 and max(lift.values())<=.09901
for f,d in lift.items():
    pt=up.keyframe_points[f-1]
    assert pt.co.x==f
    pt.co.y+=d*.001
up.update()
s['382 vertical allowance mm']=json.dumps(lift)
target.parent.mkdir(parents=True,exist_ok=True)
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)=={'FINISHED'}
