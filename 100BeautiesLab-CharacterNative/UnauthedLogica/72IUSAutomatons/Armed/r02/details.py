"""Match the accepted hatch F91 camera and inspect each loaded seat from below."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parents[2]
gallery=base/'vrm_gallery.py'
# Reuse only the gallery setup and the saved-VRM viewer, as in the candidate's photo.py.
source=gallery.read_text('utf8').split('def sheets():',1)[0]
studio={'__file__':str(gallery)}
exec(compile(source,str(gallery),'exec'),studio)
s=studio['s']
r=s.render
View=studio['View']
from read_rig import *
from mathutils import Vector
cam=s.camera
s.cycles.samples=32
s.cycles.max_bounces=4
s.cycles.diffuse_bounces=2
r.resolution_x=r.resolution_y=1056
def take(path,eye,target,span):
    cam.location=Vector(target)+Vector(eye).normalized()*4
    cam.rotation_euler=Vector(eye).to_track_quat('Z','Y').to_euler()
    cam.data.ortho_scale=span
    r.filepath=str(path)
    bpy.ops.render.render(write_still=True)
for num in HEIGHT:
    folder,_,armed,_=info(num,True)
    normal=info(num,False)[2]
    report=js(folder/'vrm-check.json')
    assert sha(armed)==report['files'][armed.name] and sha(normal)==report['fit']['normalSHA256']
    a=View(num,True,0);n=View(num,False,0)
    frame=91 if num.startswith('6') else 88
    i=frame-1
    for v,matrices in ((a,a.tray[i]),(n,a.socket[i]@n.pose[0])):
        v.label.hide_render=True
        for ob,mat in zip(v.objects,matrices,strict=True):
            ob.matrix_world=Matrix(mat.tolist())
    centre=a.socket[i,:3,3]
    take(folder/'seat.png',(1,.45,-.31),centre+[0,-.041,.015],.40)
    if num.startswith('6'):
        z=.72144 if num=='6264' else .76144
        take(folder/'wall.png',(1,.88,.19),(0,.466,z+.079),.836)
    for view in (a,n):
        for ob in (*view.objects,view.label):
            bpy.data.objects.remove(ob,do_unlink=True)
