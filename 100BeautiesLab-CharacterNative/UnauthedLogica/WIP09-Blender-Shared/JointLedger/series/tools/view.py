# contact sheet: view.py <blend> <out.png> <frames,..> <dx,dy,dz;..> [res] [scale] [cz]
import bpy,sys,os
from mathutils import Vector
src,out,fr,vw=sys.argv[1:5];res=int(sys.argv[5]) if len(sys.argv)>5 else 420;sc=float(sys.argv[6]) if len(sys.argv)>6 else .92;cz=float(sys.argv[7]) if len(sys.argv)>7 else .40
bpy.ops.wm.open_mainfile(filepath=src);s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=int(os.environ.get('SPP','10'));s.cycles.use_denoising=True;s.cycles.device='CPU';s.render.resolution_x=s.render.resolution_y=res;s.render.resolution_percentage=100;s.render.film_transparent=False;s.render.use_persistent_data=True;s.cycles.max_bounces=4
w=s.world or bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;w.node_tree.nodes['Background'].inputs[0].default_value=(0.75,0.77,0.8,1);w.node_tree.nodes['Background'].inputs[1].default_value=1.0
cd=bpy.data.cameras.new('c');cd.type='ORTHO';cam=bpy.data.objects.new('c',cd);s.collection.objects.link(cam);s.camera=cam;cd.ortho_scale=sc;T=os.environ.get('TMPDIR','/tmp')
fs=[int(x) for x in fr.split(',')];vs=[tuple(map(float,v.split(','))) for v in vw.split(';')];ims={}
for f in fs:
    s.frame_set(f)
    for j,v in enumerate(vs):
        d=Vector(v).normalized();t=Vector((0,0,cz));cam.location=t+d*5;cam.rotation_euler=(-d).to_track_quat('-Z','Y').to_euler();p='%s/v%d-%d-%d.png'%(T,os.getpid(),f,j);s.render.filepath=p;bpy.ops.render.render(write_still=True);ims[f,j]=p
from PIL import Image,ImageDraw
W=Image.new('RGB',(res*len(fs),res*len(vs)))
for i,f in enumerate(fs):
    for j in range(len(vs)): m=Image.open(ims[f,j]).convert('RGB');W.paste(m,(i*res,j*res));os.remove(ims[f,j])
    ImageDraw.Draw(W).text((i*res+8,6),'f%d'%f,fill=(20,20,20))
W.save(out)
