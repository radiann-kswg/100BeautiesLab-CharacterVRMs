# Remove the cover pivots: re-attach each cover segment to a body bone so that frame 1 (core mode) is unchanged.
# usage: python coverless_apply.py <src.blend> <out.blend> <plan.json>
# plan.json: {"<PivotBone>": "<existing bone>" | {"new": "<new bone>", "like": "<bone to copy rest pose and motion from>"}}
import bpy,sys,json
src,out,plan=sys.argv[1],sys.argv[2],json.load(open(sys.argv[3],encoding='utf-8'))
bpy.ops.wm.open_mainfile(filepath=src);s=bpy.context.scene
arm=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]
act=arm.animation_data.action
def bags(): return [cb for l in act.layers for st in l.strips for cb in st.channelbags]
# 1. new bones that copy another bone's rest pose and motion (a separate rigid body that rides the same path)
new={v['new']:v['like'] for v in plan.values() if isinstance(v,dict)}
if new:
    bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
    for n,like in new.items():
        e=arm.data.edit_bones[like];b=arm.data.edit_bones.new(n);b.head=e.head;b.tail=e.tail;b.roll=e.roll;b.parent=e.parent;b.use_deform=True
    bpy.ops.object.mode_set(mode='OBJECT')
    for n,like in new.items():
        pa,pb=arm.pose.bones[like],arm.pose.bones[n];pb.rotation_mode=pa.rotation_mode
        pb.location=pa.location;pb.rotation_quaternion=pa.rotation_quaternion;pb.rotation_euler=pa.rotation_euler;pb.scale=pa.scale
        pre='pose.bones["%s"].'%like
        for cb in bags():
            for fc in [c for c in cb.fcurves if c.data_path.startswith(pre)]:
                g=cb.fcurves.new('pose.bones["%s"].'%n+fc.data_path[len(pre):],index=fc.array_index);g.keyframe_points.add(len(fc.keyframe_points))
                for k,q in zip(fc.keyframe_points,g.keyframe_points):
                    q.co=k.co;q.handle_left=k.handle_left;q.handle_right=k.handle_right;q.interpolation=k.interpolation;q.handle_left_type=k.handle_left_type;q.handle_right_type=k.handle_right_type
                g.extrapolation=fc.extrapolation;g.update()
# 2. move the vertices so that, riding on the new bone, the segment sits where it sat at frame 1
s.frame_set(1);bpy.context.view_layer.update()
def P(n): return arm.pose.bones[n].matrix@arm.data.bones[n].matrix_local.inverted()
A=arm.matrix_world;n_obj=0
for piv,t in plan.items():
    tn=t['new'] if isinstance(t,dict) else t
    T=P(tn).inverted()@P(piv)
    for o in [o for o in bpy.data.objects if o.type=='MESH' and [g.name for g in o.vertex_groups]==[piv]]:
        M=o.matrix_world.inverted()@A@T@A.inverted()@o.matrix_world
        o.data.transform(M);o.data.update();o.vertex_groups[0].name=tn;n_obj+=1
# 3. the pivots are no longer needed
left=[o.name for o in bpy.data.objects if o.type=='MESH' and any(g.name in plan for g in o.vertex_groups)]
assert not left,left
bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode='EDIT')
for piv in plan: arm.data.edit_bones.remove(arm.data.edit_bones[piv])
bpy.ops.object.mode_set(mode='OBJECT')
nfc=0
for cb in bags():
    for fc in [c for c in cb.fcurves if any(c.data_path.startswith('pose.bones["%s"].'%p) for p in plan)]: cb.fcurves.remove(fc);nfc+=1
print('re-attached objects',n_obj,'| pivots removed',len(plan),'| curves removed',nfc,'| new bones',list(new),'| bones now',len(arm.data.bones))
bpy.ops.wm.save_as_mainfile(filepath=out,copy=True,compress=True)
