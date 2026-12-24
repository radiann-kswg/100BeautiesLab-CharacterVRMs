"""Blender Workbench comparison from evaluated meshes, never from edited renders."""
import bpy
import math
import sys
from pathlib import Path
from mathutils import Matrix, Vector
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'WIP13'))
from capture import build_empty
import json, numpy as np
from capture import Capture
def studio():
    global s,camera,ink,accent
    bpy.ops.wm.read_homefile(use_empty=True)
    s=bpy.context.scene
    s.world=bpy.data.worlds.new("Studio")
    s.render.engine='BLENDER_WORKBENCH'
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.compression=80
    s.render.dither_intensity=0
    s.render.resolution_percentage=100
    s.render.resolution_x=2240
    s.render.resolution_y=1560
    s.world.color=(.78,.852,.91)
    s.view_settings.view_transform='Standard'
    v=s.display.shading
    v.light='STUDIO'
    v.studio_light='paint.sl'
    v.color_type='MATERIAL'
    v.show_shadows=False
    v.show_specular_highlight=True
    v.show_cavity=True
    v.cavity_type='BOTH'
    v.curvature_ridge_factor=1.05
    v.curvature_valley_factor=1.25
    v.show_object_outline=False
    v.object_outline_color=(.065,.095,.115)
    s.display.render_aa='8'
    camera=bpy.data.cameras.new('Camera')
    cam=bpy.data.objects.new('Camera',camera)
    s.collection.objects.link(cam)
    s.camera=cam
    camera.type='ORTHO'
    camera.ortho_scale=2.52
    cam.location=(0,-4,0)
    cam.rotation_euler.x=math.pi/2
    ink=bpy.data.materials.new("Ink")
    ink.diffuse_color=(.009,.032,.048,1)
    accent=bpy.data.materials.new("Accent")
    accent.diffuse_color=(.016,.23,.24,1)

def caption(x,z,string,size,mat=None,align='CENTER'):
    d=bpy.data.curves.new("Label","FONT")
    d.body=string
    d.align_x=align
    d.align_y="CENTER"
    d.size=size
    d.materials.append(mat or ink)
    o=bpy.data.objects.new("Label",d)
    s.collection.objects.link(o)
    o.rotation_euler.x=math.pi/2
    o.location=(x,-.48,z)

def take(root):
    global capture
    capture=Capture(root)
    (root/'capture.json').write_text(json.dumps(dict(sha256=capture.source,source=root.name+'-WIP.vrm',meshes=len(capture.bind),fps=24),indent=2))
def pose(f,x,z,size,az,el,only=None):
    poses=capture.mats(f-1)
    turn=np.array(Matrix.Rotation(math.radians(el),3,'X')@Matrix.Rotation(math.radians(-az),3,'Z'))
    lo=np.array([1e4]*3);hi=-lo
    records=[]
    for k,t in capture.V.items():
        if only and not only(k):continue
        M=poses[capture.bind[k]]
        p=((t@M[:3,:3].T+M[:3,3])[:,[0,2,1]]*[1,-1,1])@turn.T
        lo=np.minimum(lo,p.min(0));hi=np.maximum(hi,p.max(0))
        records.append((k,p))
    scale=size/max((hi-lo)[0],(hi-lo)[2])
    used={}
    for k,p in records:
        col=capture.color[k]
        if col not in used:
            ma=bpy.data.materials.new('Albedo');ma.diffuse_color=col;used[col]=ma
        m=bpy.data.meshes.new(k)
        coords=(p-(lo+hi)/2)*scale+[x,0,z]
        m.from_pydata(coords.tolist(),[],capture.F[k])
        m.materials.append(used[col])
        m.update()
        m.polygons.foreach_set("use_smooth",np.ones(len(m.polygons),dtype=bool))
        m.set_sharp_from_angle(angle=.52)
        s.collection.objects.link(bpy.data.objects.new(k,m))
def shot(file,w,h,span):
    s.render.resolution_x=w;s.render.resolution_y=h;camera.ortho_scale=span
    s.render.filepath=str(file.resolve())
    bpy.ops.render.render(write_still=True)
def plate(n,armed=False):
    folder=Path("series14")/("Armored" if armed else "")/("7274IS"+n+("-Armored" if armed else ""))
    name="7274IS"+n
    take(folder)
    studio()
    if armed:
        caption(-1.41,.627,name,.096,ink,'LEFT')
        caption(1.41,.627,'ARMORED    /    CORE BAY     +     1 : 1     /     WIP 14',.042,accent,'RIGHT')
        for i,(f,az,el,tag) in enumerate([(1,29,9,'LOCKED'),(88,42,16,'CORE OUT'),(205,152,10,'REAR')]):
            x=(i-1)*.963
            pose(f,x,.015,.899,az,el)
            caption(x,-.532,f'{f:03d}    /    '+tag,.039,ink)
        caption(-1.41,-.655,'UNAUTHED LOGICA    /    100BeautiesLab.    /    RadianN_kswg',.028,accent,'LEFT')
        caption(1.41,-.655,'VRM 1.0    /    24 FPS',.028,accent,'RIGHT')
        shot(folder/'vrm-armored-mechanism-20261224.png',2010,1005,3)
        return
    caption(-1.41,.724,name,.096,ink,'LEFT')
    caption(1.41,.724,'CORE DEPLOY    /    RIGID BODY     +     24 FPS     /     WIP 14',.042,accent,'RIGHT')
    pose(88,-.882,.013,1.05,25,11)
    caption(-.882,-.617,'088     /     STANDARD',.043,accent)
    for i,(frame,az,el,tag) in enumerate([(1,0,0,'FRONT'),(1,43,20,'CORE'),(1,180,0,'REAR'),(1,0,90,'TOP'),(42,27,11,'DEPLOY'),(88,147,15,'BACK')]):
        x=.532+(i%3-1)*.58
        pose(frame,x,.374-.66*(i//3),.495,az,el)
        caption(x,.06-.66*(i//3),f'{frame:03d}    /    '+tag,.034,ink)
    caption(-1.41,-.753,'UNAUTHED LOGICA    /    100BeautiesLab.    /    RadianN_kswg',.028,accent,'LEFT')
    caption(1.41,-.753,'VRM 1.0     /     BODY PARTS ONLY',.028,accent,'RIGHT')
    shot(folder/'vrm-transformation-20261224.png',2160,1188,3)
    studio()
    pose(1,0,0,.86,26,14)
    shot(folder/'vrm-core-20261224.png',1050,1050,1)
    studio()
    pose(88,0,0,.88,26,10)
    shot(folder/(folder.name+'-WIP.png'),1080,1080,1)
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    for n in args[1:]:plate(n,args[0]=='arm')
