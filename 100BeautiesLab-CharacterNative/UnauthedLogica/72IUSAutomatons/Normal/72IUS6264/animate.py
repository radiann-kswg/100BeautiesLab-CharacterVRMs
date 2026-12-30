from steering import CORNERS, steer, command, source
sc.frame_end=271
sweep=json.loads((D/'sweep.json').read_text(encoding='utf8'))
assert sweep['inner_deg']>=abs(command(110))
def coordinates(n):
    out=[]
    for o in data[n]:
        a=np.empty(len(o.data.vertices)*3,'f'); o.data.vertices.foreach_get('co',a); out.append(a.reshape(-1,3))
    return np.vstack(out)
vs={n:coordinates(n) for n in parts}
def bottom(f):
    return min(float((v@np.array(m[2][:3])+m[2][3]).min()) for n,v in vs.items() if n.startswith(('Drum','Base','Wheel','Pier','Stay')) for m in [motion[n](f)])
rise=590+bottom(88)-float((vs['Shelf4']@np.array(motion['Shelf4'](88)[2][:3])+motion['Shelf4'](88)[2][3]).max())
shelfHeight+=rise
print('rise',rise,'root',-bottom(88),flush=True)
# A common lift keeps the lowest evaluated casting on Z=0.
poses={}
for f in range(1,89):
    dz=-bottom(f)
    poses[f]={n:T(0,0,dz)@motion[n](f) for n in parts}
for f in range(1,272):
    for n,xf in poses[min(f,88,272-f)].items():
        if n.startswith('Wheel') and command(f):
            xf=steer(int(n[5:]),command(source(f)))@xf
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
for f,label in [(1,'Core'),(44,'Transition'),(88,'Normal'),(110,'Right lock'),(136,'Straight'),(158,'Left lock'),(182,'Straight'),(184,'Return'),(271,'Core')]: sc.timeline_markers.new(label,frame=f)
print('parts',len(parts),'meshes',sum(map(len,data.values())),'triangles',sum(len(o.data.loop_triangles) for obs in data.values() for o in obs),flush=True)
sc.frame_set(88); setup(sc)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            sp=area.spaces.active; sp.clip_end=10000; sp.region_3d.view_distance=1000; sp.region_3d.view_location=(0,0,300); sp.overlay.show_overlays=False
            sp.shading.color_type='MATERIAL'; sp.region_3d.view_rotation=sc.camera.rotation_euler.to_quaternion()
bpy.ops.wm.save_as_mainfile(filepath=str(D/(D.name+'.blend')),compress=True)
if 'check' in sys.argv:
    bpy.ops.wm.open_mainfile(filepath=str(D/(D.name+'.blend')))
    from inspection import check
    check(D,'quick' in sys.argv)

