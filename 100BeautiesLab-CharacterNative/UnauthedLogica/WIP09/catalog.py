"""Render posed geometry, never a collage of thumbnails. Run with -- SERIES_ROOT [--catalog]."""
import math,json,sys,bpy
from pathlib import Path
from collections import defaultdict
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree

base=Path(sys.argv[sys.argv.index("--")+1]).resolve()
arm=base/"Armored"
catalog="--catalog" in sys.argv
spec=json.loads((arm/"7274-armored-wip.json").read_text(encoding="utf8"))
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

if not catalog:raise ValueError("Use dock07.py for docking")
else:
    lineup=[]
    for entry in sorted(spec["models"],key=lambda x:int(x["id"][6:])):
        n=entry["id"][6:]
        lineup.append((n,read(n,False),None if "--cores" in sys.argv else read(n,True)))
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
if "--cores" in sys.argv:
    s.render.resolution_x=3620
    s.render.resolution_y=2460
    camera.ortho_scale=12.8
    caption(-5.99,3.91,"7274    /    CORE MODE",.32,ink,"LEFT")
    caption(5.99,3.9,"VRM     /     FRAME  001     +     WIP  09",.145,accent,"RIGHT")
    lookup={n:a for n,a,_ in lineup}
    labels={"00":"NAND   2 x 4","20":"NAND   4 x 2","30":"NAND   8 x 1","11":"AND   3 x 3","27":"NOR   3 x 3","05":"NOT   x 6","06":"INV DRIVER   x 6","07":"BUFFER   x 6","14":"SCHMITT   x 6","112":"JK   x 2","273":"D   x 8","181":"4 BIT ALU","182":"CARRY"}
    for row,seq in enumerate([("00","20","30","11","27"),("05","06","07","14"),("112","273","181","182")]):
        for col,n in enumerate(seq):
            x=(col-(len(seq)-1)*.5)*(2.5 if row==0 else 2.82)
            z=2.42-2.51*row
            view(lookup[n],n,x,z,0,0,5.55)
            caption(x-.93,z-1.13,'IS'+n,.145,ink,"LEFT")
            caption(x+.93,z-1.135,labels[n],.10,accent,"RIGHT")
    caption(-5.99,-4.067,"UNAUTHED LOGICA    /    100BeautiesLab.    +    RadianN_kswg",.112,ink,"LEFT")
    caption(5.99,-4.067,"1 : 1     /     RIGID DEPLOYMENT     +     24 FPS",.107,accent,"RIGHT")
    s.render.filepath=str(base/"7274-cores.png")
elif "--faces" in sys.argv:
    # Compare only the carriers that determine the helmet and breast silhouette.
    # At this level every pair has a separate display scale, never used in export.
    s.render.resolution_x=4100
    s.render.resolution_y=2370
    camera.ortho_scale=14.2
    caption(-6.74,3.65,"7274    /    LOGIC   MOTIFS",.332,ink,"LEFT")
    caption(6.74,3.64,"HEAD   +   BREASTPLATE      /      WIP   09",.167,accent,"RIGHT")
    caption(-6.74,3.16,"LEFT     STANDARD        /        RIGHT     ARMORED                      FIT TO CELL     +     LIMBS AND SHOULDERS OMITTED",.129,accent,"LEFT")
    lookup={n:(a,b) for n,a,b in lineup}
    logic={"00":"4 x NAND 2","20":"2 x NAND 4","30":"1 x NAND 8","11":"3 x AND 3","27":"3 x NOR 3","05":"6 x NOT","06":"6 x INV DRIVER","07":"6 x BUFFER","14":"6 x SCHMITT","112":"2 x JK","273":"8 x D","181":"4 BIT ALU","182":"CARRY"}
    for row,seq in enumerate([("00","20","30","11","27"),("05","06","07","14"),("112","273","181","182")]):
        for col,n in enumerate(seq):
            x=(col-(len(seq)-1)*.5)*(2.73 if row==0 else 3.32)
            z=2.03-2.225*row
            for armed,g in enumerate(lookup[n]):
                allowed={"head","neck","spine","NeckSlide","Antenna"}
                if armed:allowed.update({"Bay_L","Bay_R","chest"})
                else:allowed.update({"chest","hips","Number_plate_shell3","Number_plate_shell2","Number_plate_shell1"})
                face={k:v for k,v in g.items() if not k.startswith("Core_") and (v[3] in allowed or "aerial" in v[3].lower())}
                points=[v for vs,_,_,_ in face.values() for v in vs]
                dz=max(v.z for v in points)-min(v.z for v in points)
                dx=max(v.x for v in points)-min(v.x for v in points)
                view(face,n+str(armed),x+(.59 if armed else -.59),z,5,4,min(1.445/dz,1.08/dx))
            caption(x,z-.971,"IS"+n+"      /      "+logic[n],.158,accent)
    caption(-6.74,-3.80,"UNAUTHED LOGICA     /     100BeautiesLab.     /     (C) RadianN_kswg",.113,ink,"LEFT")
    s.render.filepath=str(base/"7274-faces.png")
else:
    # Uniform orthographic scale. No extra camera pitch, so both the measured
    # silhouette height and distance to ground remain readable on every row.
    s.render.resolution_x=4000
    s.render.resolution_y=3140
    camera.ortho_scale=11.6
    caption(-5.42,4.04,"7274   /   AUTOMATA",.32,ink,"LEFT")
    caption(5.42,4.035,"13 PAIRS    /    ONE SCALE    +    09",.164,accent,"RIGHT")
    caption(-5.42,3.67,"STANDARD    /    MAIN UNIT                                      ARMORED    /    ARMAMENT UNIT",.113,accent,"LEFT")
    caption(5.42,3.67,"HEIGHT IN mm       /       MASS IN kg       /       27   +16 / +60 mm HOVER",.106,ink,"RIGHT")
    lookup={n:(a,b) for n,a,b in lineup}
    specs={r["id"][6:]:r for r in spec["models"]}
    def rule(x,z,wide,thick=.004):
        ob=bpy.data.meshes.new("Datum")
        ob.from_pydata([(x+u*wide/2,.98,z+v*thick/2) for u,v in ((-1,-1),(1,-1),(1,1),(-1,1))],[],[(0,1,2,3)])
        ob.materials.append(accent)
        s.collection.objects.link(bpy.data.objects.new("Datum",ob))
    def measured(g,label,x,z,angle,h,offset):
        m=Matrix.Rotation(math.radians(-angle),4,'Z')
        points=[m@v for vs,_,_,_ in g.values() for v in vs]
        low=min(v.z for v in points)
        height=max(v.z for v in points)-low
        assert abs(low*1000-offset)<.02 and abs(height*1000-h)<.02,(label,low,height)
        mid=(max(v.x for v in points)+min(v.x for v in points))*.5
        emit(g,label,Matrix.Translation(Vector((x-mid,0,z))) @ m)
    for row,seq in enumerate([("00","05","06","07","14"),("11","27","20","30"),("112","273","181","182")]):
        base_z=1.72-row*2.565
        for col,n in enumerate(seq):
            x=(col-(len(seq)-1)*.5)*(2.18 if row==0 else 2.65)
            d=specs[n]
            normal,case=lookup[n]
            sep=.94 if row==0 else 1.09
            off=d.get("hover_mm",0)
            cx=x-.55*sep
            ax=x+.39*sep
            measured(normal,n,cx,base_z,37 if d["legs"]==4 else 24,d["standard_mm"]-(16 if off else 0),16 if off else 0)
            measured(case,n+" case",ax,base_z,38 if d["legs"]==4 else 27,d["height_mm"],off)
            rule(x,base_z-.004,1.96 if row==0 else 2.26)
            caption(cx,base_z+1.274,"IS"+n,.195,ink)
            caption(cx,base_z+1.027,("HOVER   x3" if off else "WHEELS" if n=="181" else "9 WHEELS" if n=="30" else "6 WHEELS" if n=="06" else "8 WHEELS" if n=="273" else "QUAD" if d["legs"]==4 else "TRIPOD" if d["legs"]==3 else "BIPED"),.097,accent)
            caption(cx,base_z-.196,str(d["standard_mm"])+"  /  "+str(d["main_kg"]),.133,accent)
            caption(ax,base_z-.196,str(d["height_mm"])+"  /  "+str(d["armament_kg"]),.133,ink)
    caption(-5.42,-4.15,"UNAUTHED LOGICA     /     100BeautiesLab.     /     (C) RadianN_kswg",.109,ink,"LEFT")
    caption(5.42,-4.15,"2026.12.23       /       MECHANICAL STUDY       +       WIP",.105,ink,"RIGHT")
    s.render.filepath=str(base/"7274-lineup.png")
bpy.ops.render.render(write_still=True)
