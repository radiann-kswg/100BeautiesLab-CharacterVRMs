"""Executed by studio.py -- --movie to share the same studio, assets and lights."""
for ob in list(s.objects):
    if ob.type=='FONT' or (ob.type=='MESH' and gray in list(ob.data.materials)):bpy.data.objects.remove(ob,do_unlink=True)
cam.data.ortho_scale=2.36
s.render.resolution_x=1920;s.render.resolution_y=1080;s.render.fps=24;s.frame_start=1;s.frame_end=204
s.render.use_persistent_data=True
s.cycles.samples=9
s.cycles.max_bounces=3
text(-1.096,.563,'7274    /    MOTION  LIBRARY',.067)
text(.506,.565,'WIP 17     +     ONE CYCLE     /     24 FPS',.035,teal)
for h in [.48,-.04]:slab(0,-.231,h,2.17,.0015,gray)
for i,(k,name,measure,rx,rz) in enumerate(rows):
    x=(-.825+.55*i) if i<4 else (-.73+.73*(i-4));z=.265 if i<4 else -.269
    with bpy.data.libraries.load(str(W/f'Modules/{k}/{k}.blend'),link=False) as (src,dst):
        dst.collections=[c for c in src.collections if c.startswith(k+' |')]
    col,=dst.collections;s.collection.children.link(col)
    R=Matrix.Rotation(math.radians(rx),4,'X')@Matrix.Rotation(math.radians(rz),4,'Z')
    bounds=[]
    for f in range(1,89,2):
        s.frame_set(f)
        for obj in col.objects:
            if obj.type=='MESH':
                mat=R@obj.matrix_world
                bounds.extend([mat@Vector(v) for v in obj.bound_box])
    pts=np.array(bounds);center=Vector((pts.max(0)+pts.min(0))*.5)
    scale=min((.44 if i<4 else .592)/np.ptp(pts[:,0]),.346/np.ptp(pts[:,2]),.382/np.ptp(pts[:,1]))
    holder=bpy.data.objects.new('Stage '+k,None);s.collection.objects.link(holder)
    holder.matrix_world=Matrix.Translation(Vector((x,0,z)))@Matrix.Scale(scale,4)@Matrix.Translation(-center)@R
    parent,=[o for o in col.objects if not o.parent];parent.parent=holder
    text(x,z-.226,k+'    /    '+name.upper(),.039,ink,True)
    text(x,z-.272,measure,.031,teal,True)
s.frame_set(1)
if '--proof' in sys.argv:
    s.render.resolution_percentage=52
    s.frame_set(42);s.render.filepath=str(Path(sys.argv[-1]).resolve())
    bpy.ops.render.render(write_still=True)
else:
    s.render.image_settings.media_type='VIDEO'
    s.render.image_settings.file_format='FFMPEG';s.render.ffmpeg.format='MPEG4'
    s.render.ffmpeg.codec='H264';s.render.ffmpeg.audio_codec='NONE'
    s.render.ffmpeg.constant_rate_factor='HIGH';s.render.ffmpeg.ffmpeg_preset='GOOD'
    s.render.filepath=str(W/'motion.mp4')
    bpy.ops.render.render(animation=True)
