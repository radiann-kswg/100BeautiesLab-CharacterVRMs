def coordinates(n):
    out=[]
    for o in data[n]:
        a=np.empty(len(o.data.vertices)*3,'f'); o.data.vertices.foreach_get('co',a); out.append(a.reshape(-1,3))
    return np.vstack(out)
vs={n:coordinates(n) for n in parts}
def bottom(f):
    return min(float((v@np.array(m[2][:3])+m[2][3]).min()) for n,v in vs.items() if n.startswith(('Bell','Base','Pier','Stay')) for m in [motion[n](f)])
rise=610+bottom(88)-125-82+float(vs['Halo'][:,1].min())
print('rise',rise,'root',-bottom(88),flush=True)
# A common lift keeps the lowest evaluated casting on Z=0.
poses={}
for f in range(1,89):
    dz=-bottom(f)
    poses[f]={n:T(0,0,dz)@motion[n](f) for n in parts}
for f in range(1,206):
    for n,xf in poses[min(f,88,206-f)].items():
        ob=parts[n]; q=xf.to_quaternion()
        if q.dot(ob.rotation_quaternion)<0: q.negate()
        ob.location=xf.translation; ob.rotation_quaternion=q
        for prop in ('location','rotation_quaternion'): ob.keyframe_insert(data_path=prop,frame=f)
for act in bpy.data.actions:
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for pt in curve.keyframe_points: pt.interpolation='LINEAR'
for f,label in [(1,'Core'),(44,'Transition'),(88,'Normal'),(118,'Return'),(205,'Core')]: sc.timeline_markers.new(label,frame=f)
print('parts',len(parts),'meshes',sum(map(len,data.values())),'triangles',sum(len(o.data.loop_triangles) for obs in data.values() for o in obs),flush=True)
sc.frame_set(88); setup(sc)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active; sp.clip_end=10000; sp.region_3d.view_distance=1000; sp.region_3d.view_location=(0,0,300); sp.overlay.show_overlays=False
            sp.shading.color_type='MATERIAL'; sp.region_3d.view_rotation=sc.camera.rotation_euler.to_quaternion()
bpy.ops.wm.save_as_mainfile(filepath=str(D/'72IUS8214.blend'),compress=True)
if 'check' in sys.argv:
    bpy.ops.wm.open_mainfile(filepath=str(D/'72IUS8214.blend'))
    from inspect8214 import check
    check(D,'quick' in sys.argv)

