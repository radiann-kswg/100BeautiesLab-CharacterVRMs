"""72IUS dock study. Run in Blender with run.ps1. All construction in Blender mm."""
import sys, math, json, re
from pathlib import Path
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
src=here.parents[2]/'72IUSAutomatons'
cache=here.parents[4]/'.cache/72ius-vrm-r02'
sys.path[:0]=[str(here),str(src)]
import vrm_io as io
from vrm_io import sha,js,dump,AX,vec
num,task,variant=sys.argv[sys.argv.index('--')+1:]
assert num in ('8214','8216') and re.fullmatch('[A-Za-z0-9_-]+',variant)
guard=num=='8214'
out=here/variant/num
unit='72IUS'+num
model=unit+'-Armored-Dock'
blend=out/(model+'.blend')
vrm=out/(model+'-WIP.vrm')
version='WIP-IUS350-Dock-r01'
index=src/'models.json'
if sha(index)!='221aed39a26b8659d9375bbbacccdba81b8e3def6ad823e07d17b108a7cccc0f':
    index=cache/'models-r01.json'
assert sha(index)=='221aed39a26b8659d9375bbbacccdba81b8e3def6ad823e07d17b108a7cccc0f'
sources={'models.json':sha(index)}
def source(entry):
    p=src/entry['file']
    if not p.exists() or sha(p)!=entry['sha256']:p=cache/p.name
    assert sha(p)==entry['sha256'],p
    sources[entry['file']]=entry['sha256']
    return p
normal,armed=[m for m in js(index)['models'] if m['unit']==unit]
raw=source(armed['source'])
ref=source(armed['vrm'])
closed=source(normal['vrm'])
motions={m['role']:source(m) for m in normal['motions']+armed['motions']}
sources['vrm_io.py']=sha(src/'vrm_io.py')
seat=643 if guard else 231
y0=362 if guard else 0
width=190
travel=432 if guard else 540
count=3 if guard else 2
def smooth(f,a,b):
    x=min(1,max(0,(min(f,206-f)-a)/(b-a)))
    return x*x*(3-2*x)
def offset(name,f):
    if name.startswith('DockLeaf'):
        return ((1 if name.endswith('L') else -1)*width*smooth(f,4,33),0,0)
    n=count if name=='DockTray' else int(name[-1])
    return (0,travel*n/count*smooth(f,37,88),0)
def build():
    out.mkdir(parents=True,exist_ok=False)
    bpy.ops.wm.open_mainfile(filepath=str(raw),load_ui=False)
    sc=bpy.context.scene
    sc.frame_set(1)
    sc.frame_end=301
    sc.render.threads_mode='FIXED';sc.render.threads=1
    bpy.context.preferences.filepaths.save_version=0
    if hasattr(bpy.context.preferences.filepaths,'file_preview_type'):
        bpy.context.preferences.filepaths.file_preview_type='NONE'
    objs=bpy.data.objects
    fixed=objs['Apse' if guard else 'Carriage']
    stock=[o for o in sc.objects if o.type=='MESH' and o.parent==fixed]
    coll=bpy.data.collections.new('Dock r01')
    sc.collection.children.link(coll)
    def joint(label,parent=fixed,world=(0,0,0)):
        o=objs.new(label,None);coll.objects.link(o)
        o.parent=parent;o.location=parent.matrix_world.inverted()@Vector(world)
        o.empty_display_size=8
        bpy.context.view_layer.update()
        return o
    leaves={j:joint('DockLeaf.'+('L' if j>0 else 'R'),fixed,(j*36,y0,seat+175)) for j in (-1,1)}
    trays=[fixed]+[joint('DockStage'+str(i),fixed,(0,y0,seat)) for i in range(1,count)]+[joint('DockTray',fixed,(0,y0,seat))]
    joint('DockSocket',trays[-1],(0,y0,seat))
    def box(label,parent,p,size,material='Tempered steel',bevel=0.6):
        bm=bmesh.new()
        bmesh.ops.create_cube(bm,size=1,matrix=Matrix.Translation(Vector(p))@Matrix.Diagonal((*size,1)))
        if bevel:bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=2,affect='EDGES',clamp_overlap=True)
        me=bpy.data.meshes.new(label);bm.to_mesh(me);bm.free()
        me.materials.append(bpy.data.materials[material])
        o=objs.new(label,me);coll.objects.link(o)
        if parent:o.parent=parent;o.matrix_parent_inverse=parent.matrix_world.inverted()
        return o
    def cut(o,lo,hi,op='INTERSECT'):
        lo=np.array(lo);hi=np.array(hi)
        cutter=box('tool',None,(lo+hi)/2,hi-lo,bevel=0)
        mod=o.modifiers.new('seam','BOOLEAN');mod.operation=op;mod.solver='EXACT';mod.object=cutter
        bpy.context.view_layer.update()
        me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        o.modifiers.clear();o.data=me
        objs.remove(cutter,do_unlink=True)
        if len(me.polygons)==0:
            objs.remove(o,do_unlink=True);return False
        return True
    def attach(o,parent):
        m=o.matrix_world.copy();o.parent=parent;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_world=m
    def portion(o,parent,lo,hi,suffix,op='INTERSECT'):
        new=o.copy();new.data=o.data.copy();coll.objects.link(new)
        new.name=o.name+' '+suffix
        if not cut(new,lo,hi,op):return
        attach(new,parent)
    for o in stock:
        label=o.name.split(' • ')[1].split('.')[0]
        if label=='Seat':
            attach(o,trays[-1])
            continue
        if guard:
            if label not in ('Porcelain apse','Equator','Apse hoop','Apse lancet'):continue
            if label in ('Porcelain apse','Apse hoop'):
                if not cut(o,(-68,293,510),(68,476,646),'DIFFERENCE'):continue
            # A narrow fixed meridian at the chest keeps the organ untouched.
            portion(o,fixed,(-600,-400,0),(600,350.4,1200),'front')
            for j,parent in leaves.items():
                portion(o,parent,(.65 if j>0 else -600,351.6,0),(600 if j>0 else -.65,900,1200),parent.name)
            objs.remove(o,do_unlink=True)
        else:
            # Back of the bell: separate the moving apron below a fixed collar.
            # Keep the full front, wheel units and front supports.
            co=vec(o.data.vertices,'co',3).astype(float)
            m=np.array(o.matrix_world);co=co@m[:3,:3].T+m[:3,3]
            if label=='Spandrel' and co[:,1].min()>0:
                cut(o,(-230,-500,0),(230,175,400))
            if label in ('Floor','Cradle'):
                cut(o,(-76,-77,218.4),(76,400,228.8),'DIFFERENCE')
                cut(o,(-39,-21,112),(39,400,226),'DIFFERENCE')
            if label=='Cradle':
                # Upper cradle rim rides with the doors above the spandrels.
                portion(o,fixed,(-450,69.4,228),(450,450,500),'base','DIFFERENCE')
                for j,parent in leaves.items():
                    portion(o,parent,(.65 if j>0 else -500,70.6,229.4),
                            (500 if j>0 else -.65,500,500),parent.name)
                objs.remove(o,do_unlink=True)
            if label not in ('Skirt','Ivory hem','Edge','Rib','Lancet','Lead'):continue
            if co[:,1].max()<69.4:continue
            if co[:,1].min()>70.6 and co[:,2].max()<603.4 and np.min(abs(co[:,0]))>.65 and np.ptp(np.sign(co[:,0]))==0:
                attach(o,leaves[int(np.sign(co[0,0]))]);continue
            portion(o,fixed,(-550,69.4,0),(550,550,605),'front','DIFFERENCE')
            for j,parent in leaves.items():
                portion(o,parent,(.65 if j>0 else -500,70.6,0),(500 if j>0 else -.65,500,603.4),parent.name)
            objs.remove(o,do_unlink=True)
    # Split-shell runners and captured shoes. An open throat underneath allows the neck to travel.
    if guard:
        box('Dock header',fixed,(0,373,1033),(500,16,14),'Silver',1.8)
        for j,leaf in leaves.items():
            x=j*40
            box('Header bracket',fixed,(j*248,346,1033),(10,44,12),'Indigo enamel',1.5)
            box('End stop',fixed,(j*247,373,1033),(6,23,21),'Polished edge',1)
            box('Shoe bridge',leaf,(x,373,1044),(22,28,6),'Indigo enamel')
            for k in (-1,1):
                box('Shoe cheek',leaf,(x,373+k*12,1031),(22,4,22),'Tempered steel')
            box('Shoe foot',leaf,(x,373,1022),(22,28,5),'Indigo enamel')
            box('Leaf tenon',leaf,(x,373,1008),(16,12,30),'Silver',1)
    else:
        for j,leaf in leaves.items():
            # Guide below the rear hem, split at centre for the two travelling posts.
            box('Rear track',fixed,(j*191,282,163),(226,7,10),'Silver',.9)
            box('Rail stop',fixed,(j*301,282,163),(6,11,14),'Polished edge',.8)
            box('Rail root',fixed,(j*79,238,163),(10,94,10),'Tempered steel')
            box('Root hanger',fixed,(j*79,197,177),(10,15,31),'Indigo enamel')
            box('Rear shoe',leaf,(j*96,282,172),(16,15,6),'Silver')
            box('Rear shoe base',leaf,(j*96,282,154),(16,15,6),'Silver')
            for k in (-1,1):
                box('Rear shoe cheek',leaf,(j*96,282+k*6.5,163),(16,3,18),'Tempered steel')
            box('Hem shoe',leaf,(j*96,286,183),(14,15,22),'Indigo enamel')
            box('Rim bridge',leaf,(j*108,208,256),(13,94,12),'Tempered steel',1)
            box('Rim foot',leaf,(j*108,254,254),(21,15,22),'Silver',1)
    # Nested channels, one progressive translation per stage, final pair carries the seat.
    z=600 if guard else 157
    length=198 if guard else 350
    mid=321 if guard else 0
    for j in (-1,1):
        x=j*28
        if guard:
            box('Keel',fixed,(j*53,252,623),(10,26,102),'Indigo enamel',2)
            box('Cross foot',fixed,(j*36,252,578),(42,26,10),'Tempered steel',1)
        else:
            for y in (-114,-44):
                box('Floor rail hanger',fixed,(j*47,y,180),(6,15,26),'Tempered steel',1)
        for i,parent in enumerate(trays):
            w=38-8*i;h=36-4*i
            mat=['Tempered steel','Silver','Indigo enamel','Polished edge'][i]
            if i<count:
                box('Slide web',parent,(x,mid,z+18-h+1.35),(w,length,2.7),mat,.45)
                for k in (-1,1):
                    box('Slide wall',parent,(x+k*(w/2-1.35),mid,z+18-h/2),(2.7,length,h),mat,.45)
            else:
                box('Tongue',parent,(x,mid,z+18-h/2),(w,length,h),mat,1)
                box('Seat post',parent,(x,y0,z+18+(seat-4-z-18)/2),(12,28,seat-4-z-18),'Silver',.8)
    for part in [*leaves.values(),*trays[1:]]:
        zero=part.location.copy()
        for f in range(1,206):
            part.location=zero+Vector(offset(part.name,f))
            part.keyframe_insert('location',frame=f+96)
        for layer in part.animation_data.action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for k in curve.keyframe_points:k.interpolation='LINEAR'
    for name,f in [('Guard',1),('Closed',97),('Open',129),('Out',184),('Return',214),('Shut',301)]:
        sc.timeline_markers.new(name,frame=f)
    sc.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
    # Redirect the original writer entirely in memory. The original source tree stays read-only.
    io.info=lambda n,a:(out,model,vrm,blend)
    io.TS=ref
    # Original exporter scales a 139 cm reference; 8214's reference is already 152 cm.
    if guard:io.TS=src.parents[2]/'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/72TSAutomatons/Armed/72TS4030/72TS4030-Armored-WIP.vrm'
    sources['humanoidTemplate']=sha(io.TS)
    io.V=version;io.version=lambda a:version
    io.samples=lambda n,a:{'tray':list(range(97,302)),'cycle':list(range(1,97))}
    io.export(num,True)
    dump(out/'sources.json',sources,True)
if task in ('build','all'):build()
if task in ('check','render','all'):
    from inspect_dock import verify
    verify(sys.modules[__name__],task in ('render','all'))
