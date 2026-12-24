"""Render posed geometry, never a collage of thumbnails. Run with -- SERIES_ROOT [--catalog]."""
import math,json,sys,bpy
from pathlib import Path
from collections import defaultdict
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

base=Path(sys.argv[sys.argv.index("--")+1]).resolve()
arm=base/"Armored"
catalog="--catalog" in sys.argv
spec=json.loads((arm/"7274-armored-wip.json").read_text(encoding="utf8")) if catalog else {}
palette={}
sys.path.insert(0,str(Path(__file__).parent))
from capture import Capture
def read(num,armed):
    tag="7274IS"+num+("-Armored" if armed else "")
    return Capture((arm if armed else base)/tag).at(1 if armed or '--cores' in sys.argv else 88,not armed)
def studio():
    bpy.ops.wm.read_homefile(use_empty=True)
    global s
    s=bpy.context.scene
    s.world=bpy.data.worlds.new("Studio")

def emit(geo,label,transform):
    chunk=defaultdict(lambda:([],[]))
    for verts,polys,k,_ in geo.values():
        points,faces=chunk[k]
        index=len(points)
        points.extend(transform@v for v in verts)
        faces.extend(tuple(j+index for j in f) for f in polys)
    for key,(points,faces) in chunk.items():
        m=bpy.data.meshes.new(label)
        m.from_pydata(points,[],faces)
        m.update()
        ob=bpy.data.objects.new(label,m)
        s.collection.objects.link(ob)
        if key not in palette:
            mat=bpy.data.materials.new("Shell")
            mat.diffuse_color=key
            if not catalog:
                mat.use_nodes=True
                shader=next(node for node in mat.node_tree.nodes if node.type=="BSDF_PRINCIPLED")
                shader.inputs["Base Color"].default_value=key
                shader.inputs["Metallic"].default_value=.22 if key[0]>.5 else .34
                shader.inputs["Roughness"].default_value=.42
            palette[key]=mat
        m.materials.append(palette[key])

studio()
s.render.engine='BLENDER_WORKBENCH'
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=80
s.render.dither_intensity=0
s.render.resolution_percentage=100
s.render.resolution_x=2352
s.render.resolution_y=1392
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
v.show_object_outline=True
v.object_outline_color=(.065,.095,.115)
s.display.render_aa='8'
camera=bpy.data.cameras.new('Camera')
cam=bpy.data.objects.new('Camera',camera)
s.collection.objects.link(cam)
s.camera=cam
camera.type='ORTHO'
camera.ortho_scale=4.90
cam.location=(0,-12,0)
cam.rotation_euler.x=math.pi/2

ink=bpy.data.materials.new("Ink")
ink.diffuse_color=(.009,.032,.048,1)
accent=bpy.data.materials.new("Accent")
accent.diffuse_color=(.016,.23,.24,1)
def caption(x,z,string,size,mat=ink,align='CENTER'):
    d=bpy.data.curves.new("Label","FONT")
    d.body=string
    d.align_x=align
    d.align_y="CENTER"
    d.size=size
    d.materials.append(mat)
    o=bpy.data.objects.new("Label",d)
    s.collection.objects.link(o)
    o.rotation_euler.x=math.pi/2
    o.location=(x,-4,z)

def view(parts,name,x,z,az,el,scale=1):
    mat=Matrix.Rotation(math.radians(el),4,'X') @ Matrix.Rotation(math.radians(-az),4,'Z') @ Matrix.Scale(scale,4)
    vs=[mat@v for verts,_,_,_ in parts.values() for v in verts]
    mid=Vector([(min(v[i] for v in vs)+max(v[i] for v in vs))/2 for i in range(3)])
    emit(parts,name,Matrix.Translation(Vector((x,0,z))-mid) @ mat)

camera.ortho_scale=4.88
s.render.resolution_x=2928;s.render.resolution_y=1010
def fit(g,tag,x,z,angle,h,w):
    mat=Matrix.Rotation(math.radians(angle),4,'X')
    vs=[mat@v for verts,_,_,_ in g.values() for v in verts]
    dims=[max(p[i] for p in vs)-min(p[i] for p in vs) for i in range(3)]
    view(g,tag,x,z,0,angle,min(h/dims[2],w/dims[0]))
def board(n):
    for ob in list(s.objects):
        if ob.type!='CAMERA':bpy.data.objects.remove(ob,do_unlink=True)
    m='7274IS'+n
    a=Capture(base/m)
    b=Capture(arm/(m+'-Armored'))
    data=a.at(1);normal=a.at(88,True);suit=b.at(1)
    head={k:v for k,v in normal.items() if v[3]=='head' or 'aerial' in v[3].lower()}
    shell={k:v for k,v in suit.items() if v[3]=='head' and not k.startswith('Core_')}
    badge='Crown' if n=='182' else 'ID'
    tag={k:v for k,v in suit.items() if k in (badge+' Penchant',badge+' plaque')}
    mark=next(k for k in normal if k.startswith(('LTI_V2_L ','LTI_Arm181.L.pauldron')))
    shoulder={k:v for k,v in normal.items() if k in (mark,mark[4:])}
    if n=='182':
        tag={k:v for k,v in suit.items() if k in ('ModelRU182','left mantle','left vent0','left vent1','left vent2','left carry0','left carry1','left carry2')}
    assert tag and head and shell and shoulder
    caption(-2.29,.693,m,.117,ink,"LEFT")
    caption(2.29,.690,"TOP VIEW     /     VRM  11          +          PENCHANTMANUFACTURE",.052,accent,"RIGHT")
    fit(data,'core',-1.90,.00,90,.91,.91)
    fit(head,'head',-.95,.00,90,.82,.83)
    rotate=Matrix.Rotation(-math.pi/2,4,'Z')
    strip={k:([rotate@v for v in pts],f,c,bone) for k,(pts,f,c,bone) in shoulder.items()}
    fit(strip,'shoulder',0,.00,90,.8,.88)
    fit(shell,'armor',.96,.00,90,.82,.82)
    fit(tag,'type',1.91,.00,0,.88,.88)
    for x,t in [(-1.90,'CORE    /    001'),(-.95,'HEAD    /    088'),(0,'LEFT SHOULDER    /    088'),(.96,'ARMORED    /    001'),(1.91,'ARMOR ID    /    FRONT')]:
        caption(x,-.601,t,.048,ink)
    caption(-2.29,-.743,'100BeautiesLab.     /     RadianN_kswg      +      UNAUTHED LOGICA',.036,accent,'LEFT')
    caption(2.29,-.743,'INDEPENDENT SCALES     /     ARMOR ID  FRONT',.036,accent,'RIGHT')
    s.render.filepath=str(base/m/'vrm-top-20261223.png')
    bpy.ops.render.render(write_still=True)
for n in sys.argv[sys.argv.index('--')+2:]:board(n)
