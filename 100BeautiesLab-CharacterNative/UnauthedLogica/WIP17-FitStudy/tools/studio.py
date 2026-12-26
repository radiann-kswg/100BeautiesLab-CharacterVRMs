"""Render 21 exact poses of the kit with Cycles/OptiX. No retouching or compositing."""
import bpy,sys,math
from pathlib import Path
from mathutils import Matrix,Vector,Euler
import numpy as np
W=Path(__file__).resolve().parents[1]
s=bpy.context.scene
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene;s.render.engine='CYCLES'
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
dev=[d.name for d in prefs.devices if d.use];assert dev
print('GPU',dev,flush=True)
s.cycles.device='GPU';s.cycles.samples=28;s.cycles.use_denoising=True;s.cycles.denoiser='OPTIX'
s.cycles.max_bounces=4;s.render.resolution_x=2320;s.render.resolution_y=2660;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=.39
s.world=bpy.data.worlds.new('Sky');s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.69,.83,1,1)
s.world.node_tree.nodes.get('Background').inputs[1].default_value=.58
bpy.ops.object.camera_add(location=(0,-4,0),rotation=(math.pi/2,0,0))
cam=s.camera=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=2.66
def surface(name,rgb,emit=True):
    ma=bpy.data.materials.new(name);ma.use_nodes=True
    nd=ma.node_tree
    if emit:
        p=nd.nodes.new('ShaderNodeEmission');p.inputs[0].default_value=(*rgb,1)
        nd.links.new(p.outputs[0],nd.nodes['Material Output'].inputs[0])
    else:
        p=nd.nodes.get('Principled BSDF');p.inputs[0].default_value=(*rgb,1)
    return ma
ink=surface('Ink',(.009,.027,.046));teal=surface('Sea',(.005,.18,.19));gray=surface('Dividers',(.32,.42,.49))
paper=surface('Paper',(.60,.695,.74),False)
def slab(x,y,z,w,h,mat):
    bpy.ops.mesh.primitive_cube_add(size=1,location=(x,y,z));obj=bpy.context.object;obj.dimensions=(w,.006,h);obj.data.materials.append(mat)
slab(0,.23,0,2.8,3,paper)
def text(x,z,words,size,color=ink,center=False):
    curve=bpy.data.curves.new('Caption','FONT');curve.body=words;curve.size=size
    curve.font=bpy.data.fonts.load('C:/Windows/Fonts/bahnschrift.ttf',check_existing=True)
    curve.align_x='CENTER' if center else 'LEFT';curve.align_y='CENTER'
    obj=bpy.data.objects.new('Caption',curve);s.collection.objects.link(obj)
    obj.location=(x,-.25,z);obj.rotation_euler.x=math.pi/2;obj.visible_shadow=False
    curve.materials.append(color)
for a,z,power,tint in [(-22,-32,2.2,(1,.94,.85)),(14,65,1.5,(.68,.83,1))]:
    bpy.ops.object.light_add(type='SUN',location=(0,-3,3))
    l=bpy.context.object;l.rotation_euler=Euler((math.radians(50+a),0,math.radians(z)))
    l.data.angle=math.radians(23);l.data.energy=power;l.data.color=tint
text(-1.066,1.218,'7274     /     RIGID MOTION STUDIES',.085)
text(.673,1.222,'WIP 17     /     KIT  01',.040,teal)
xx=(-.32,.242,.804)
text(-1.063,1.086,'MECHANISM',.038,teal)
for x,label in zip(xx,['01     STOWED','42     IN MOTION','88     DEPLOYED']):text(x,1.086,label,.038,teal,True)
rows=[('A','Double slide','76 + 76 mm',18,18),('B','Level lift','88 mm    /    84 deg',18,-20),
 ('C','Z fold','2 x 180 deg',21,-20),('D','Radial array','3 x 126 deg',18,-20),
 ('E','Wheel return','180 deg',15,36),('F','Shell doors','2 x 110 deg',23,-25),('G','Dock & lock','112 + 22 mm',24,-32)]
if __name__=='__main__' and '--movie' in sys.argv:
    exec(compile((W/'tools/movie.py').read_text(),str(W/'tools/movie.py'),'exec'))
    sys.exit(0)
for i,(k,name,measure,rx,rz) in enumerate(rows):
    z=.867-i*.321
    slab(0,-.24,z+.161,2.12,.001,gray)
    text(-1.065,z+.047,k,.084,teal);text(-.94,z+.047,name,.058)
    text(-.94,z-.035,measure,.042,teal)
    with bpy.data.libraries.load(str(W/f'Modules/{k}/{k}.blend'),link=False) as (src,dst):
        dst.collections=[c for c in src.collections if c.startswith(k+' |')]
    col,=dst.collections;s.collection.children.link(col)
    rot=Matrix.Rotation(math.radians(rx),4,'X')@Matrix.Rotation(math.radians(rz),4,'Z')
    shots=[];coords=[]
    for f in (1,42,88):
        s.frame_set(f);bpy.context.view_layer.update()
        snap=[]
        for obj in col.objects:
            if obj.type!='MESH':continue
            xf=rot@obj.matrix_world
            coords.extend([xf@v.co for v in obj.data.vertices])
            snap.append((obj.data,xf))
        shots.append(snap)
    s.collection.children.unlink(col)
    points=np.array(coords);center=Vector((points.max(0)+points.min(0))*.5)
    scale=min(.484/np.ptp(points[:,0]),.277/np.ptp(points[:,2]),.38/np.ptp(points[:,1]))
    for x,snap in zip(xx,shots):
        for mesh,xf in snap:
            obj=bpy.data.objects.new('Sample',mesh);s.collection.objects.link(obj)
            obj.matrix_world=Matrix.Translation(Vector((x,0,z)))@Matrix.Scale(scale,4)@Matrix.Translation(-center)@xf
    print(k,round(scale,3),flush=True)
slab(0,-.24,-1.222,2.12,.001,gray)
text(-1.06,-1.274,'UNAUTHED LOGICA     /     24 FPS     +     205 KEYS',.032)
text(.48,-1.274,'SCALE MATCHED WITHIN EACH ROW',.032,teal)
s.render.filepath=str(W/'mechanisms.png')
bpy.ops.render.render(write_still=True)
