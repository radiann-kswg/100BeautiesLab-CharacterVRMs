"""Run with run.ps1. All distances in the editing scene are millimetres."""
import sys, math, json, hashlib
from pathlib import Path
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
SRC=D.parents[2]/'72IUSAutomatons'
sys.path.insert(0,str(SRC))
import vrm_io as io
from vrm_io import bpy, np, sha, js, dump, AX, Matrix, vec
from mathutils import Vector as V
import bmesh
unit,mode=sys.argv[sys.argv.index('--')+1:]
assert unit in ('6264','62256')
dest=D/unit
dest.mkdir(exist_ok=True)
model='72IUS'+unit+'-Armored-Dock-r01'
blend=dest/(model+'.blend')
vrm=dest/(model+'-WIP.vrm')
version='WIP-IUS350-Dock-r01'
def file(role):return dest/(model+'-'+role+'.json')
sources={}
cache=D.parents[4]/'.cache/72ius-vrm-r02'
manifest=cache/'models-r01.json'
if not manifest.exists():manifest=SRC/'models.json'
assert sha(manifest)=='221aed39a26b8659d9375bbbacccdba81b8e3def6ad823e07d17b108a7cccc0f'
for rec in js(manifest)['models']:
    if rec['unit']!='72IUS'+unit: continue
    assert rec['version']=='WIP-IUS350-r01'
    for item in [rec['vrm'],rec['source'],*rec['motions']]:
        p=SRC/item['file']
        if p.suffix=='.vrm' and (cache/p.name).exists():p=cache/p.name
        if rec['form']=='Normal' and p.suffix=='.vrm':normalVRM=p
        sources[item['file']]=sha(p)
        assert sources[item['file']]==item['sha256'],str(p)
normal=io.info(unit,False)
armed=io.info(unit,True)
assert len(sources)==9
sources['models-r01.json']=sha(manifest)
sources['reference/72TS4030-Armored-WIP.vrm']=sha(io.TS)
for path in ('vrm_io.py','vrm_gallery.py','Armed/common.py','Armed/studio.py'):
    sources[path]=sha(SRC/path)
sources['72TS-Sweep-Normal-r06/gpu_check.py']=sha(D.parents[1]/'72TS-Sweep-Normal-r06/gpu_check.py')
def readpose(g,clip):
    names=[n['name'] for n in g['nodes']]
    data={}
    for t in clip['tracks']:
        kind='rotation' if t['rotation'] else 'translation'
        data[names.index(t['bone']),kind]=np.array(t['data'],'f').reshape(clip['frames'],-1)*io.reflect(kind)
    return data
def skin(g,get,clip,first=False):
    keys=readpose(g,clip)
    poses=np.array([io.world(g['nodes'],{k:t[i] for k,t in keys.items()})[:-1] for i in range(1 if first else clip['frames'])])
    ibm=get(g['skins'][0]['inverseBindMatrices']).astype(float).reshape(-1,4,4).transpose(0,2,1)
    return poses@ibm
def shell():
    d,name,p,_=normal
    g,get=io.load(normalVRM)
    mats=skin(g,get,js(d/(name+'-motion.json')),True)[0]
    for pr in g['meshes'][0]['primitives']:
        a=pr['attributes']
        w=get(a['WEIGHTS_0'])
        assert (w==[1,0,0,0]).all()
        mx=mats[get(a['JOINTS_0'])[:,0]]
        rot=mx[:,:3,:3]
        co=(np.einsum('nij,nj->ni',rot,get(a['POSITION']))+mx[:,:3,3])@AX*1000
        ns=np.einsum('nij,nj->ni',rot,get(a['NORMAL']))@AX
        yield co-[0,0,175],ns,get(pr['indices']).reshape(-1,3),g['materials'][pr['material']]
def trim(o,axis,value,side):
    bm=bmesh.new();bm.from_mesh(o.data)
    norm=V(axis)*side
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
        plane_co=V(axis)*value,plane_no=norm,dist=.00005,clear_inner=True)
    edges=[e for e in bm.edges if e.is_boundary]
    if edges:bmesh.ops.triangle_fill(bm,edges=edges,use_beauty=True)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True)>0,o.name
    bm.to_mesh(o.data);bm.free();o.data.update()
def ease(i,a,b):
    t=max(0,min(1,(i-a)/(b-a)))
    return t*t*(3-2*t)
def build():
    bpy.ops.wm.open_mainfile(filepath=str(armed[3]),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    sc=bpy.context.scene
    sc.render.threads_mode='FIXED';sc.render.threads=1
    sc.frame_set(1)
    base=sc.objects['Apse']
    cent=V(sc['core_mm'])
    assert (base.matrix_world.translation-cent).length<.001
    col=base.users_collection[0]
    # Shift the original defence curves intact to frames 206..301.
    for ob in sc.objects:
        ad=ob.animation_data
        if ad and ad.action:
            for layer in ad.action.layers:
                for strip in layer.strips:
                    for bag in strip.channelbags:
                        for fc in bag.fcurves:
                            for k in fc.keyframe_points:
                                k.co.x+=205;k.handle_left.x+=205;k.handle_right.x+=205
                            fc.update()
    def joint(name,p):
        o=bpy.data.objects.new(name,None);col.objects.link(o)
        o.empty_display_size=7;o.location=p;o.parent=base
        return o
    hinge=V((0,0,210))
    lid=joint('Dock.Hatch',hinge)
    stages=[joint('Dock.'+s,(0,0,0)) for s in ('Outer','Inner','Tray')]
    tray=stages[-1]
    x,y,z=V((1,0,0)),V((0,1,0)),V((0,0,1))
    def to_lid(o):
        o.parent=lid;o.data.transform(Matrix.Translation(-hinge))
    for ob in list(base.children):
        if ob.type!='MESH':continue
        assert ob.matrix_local==Matrix.Identity(4)
        if 'Seat' in ob.name:ob.parent=tray
        elif 'lancet' in ob.name:to_lid(ob)
        elif 'hoop' in ob.name:trim(ob,z,-159,1)
        elif 'Porcelain' in ob.name or 'Equator' in ob.name:
            if min(v.co.z for v in ob.data.vertices)<-159:trim(ob,z,-159,1)
            rear=ob.copy();rear.data=ob.data.copy();col.objects.link(rear)
            rear.name=ob.name+' rear'
            trim(ob,y,0,-1);trim(rear,y,8,1);to_lid(rear)
    # Same mesh and bevel routines as the source without its top-level build or save.
    lib=(SRC/'Armed/common.py').read_text('utf8')
    ns=dict(bpy=bpy,bmesh=bmesh,M=Matrix,V=V,ID=Matrix.Identity(4),Z=z,pi=math.pi,cos=math.cos,
            sin=math.sin,rad=math.radians,T=lambda *p:Matrix.Translation(V(p)),R=lambda a,u:Matrix.Rotation(math.radians(a),4,u),
            collection=col,parts={},data={})
    exec(lib[lib.index('def mesh('):lib.index('exec((D.parent')],ns)
    steel,silver,indigo,edge=[bpy.data.materials[k] for k in ('Tempered steel','Silver','Indigo enamel','Polished edge')]
    def make(parent,method,label,*args):
        key=parent.name
        ns['name']=key;ns['parts'][key]=parent;ns['data'].setdefault(key,[])
        o=ns[method](label,*args)
        if parent==lid:o.data.transform(Matrix.Translation(-hinge))
        return o
    def tube(parent,label,p,q,r,m,ri=0):
        return make(parent,'rod',label,p,q,r,m,ri,.35,32)
    def box(parent,label,p,s,m,b=1):
        return make(parent,'box',label,p,s,m,b)
    tube(base,'Pivot',hinge-53*x,hinge+53*x,5,silver)
    tube(lid,'Eye',hinge-19*x,hinge+19*x,10,indigo,5.65)
    box(lid,'Hinge leaf',(0,16,204),(30,17,9),silver)
    box(lid,'Spine',(0,21,194),(29,14,15),silver)
    for sign in (-1,1):
        tube(base,'Journal',hinge+sign*x*21,hinge+sign*x*46,10,steel,4.7)
        tube(base,'Pivot cap',hinge+sign*x*46,hinge+sign*x*51,11,edge)
        box(base,'Clevis',(sign*34,0,195),(17,11,22),silver)
        # Each extension keeps 33 mm overlap. Back of inner shaft carries the saddle.
        for j,parent in enumerate([base]+stages):
            a=V((sign*33,-130+6*j,-204));b=V((sign*33,5+6*j if j<3 else 46,-204))
            tube(parent,'Guide '+str(j),a,b,15-j*3,[indigo,silver,steel,silver][j],12.6-j*3 if j<3 else 0)
            if j<3:tube(parent,'Mouth '+str(j),b-y*5,b,16-j*3,edge,12.21-j*3)
            if j:tube(parent,'Keeper '+str(j),a+y*22,a+y*27,15.39-j*3,steel,14-j*3)
        box(base,'Stay',(sign*33,-104,-169),(20,18,35),indigo,2)
        box(base,'Cheek',(sign*33,-104,-186),(33,26,9),steel,2)
        box(tray,'Cradle',(sign*33,33,-191),(15,16,25),steel,1.6)
        tube(tray,'Stop',(sign*33,39,-204),(sign*33,47,-204),8.7,indigo)
    box(tray,'Bridge',(0,33,-184),(80,16,8),silver)
    box(base,'Cross tie',(0,-104,-174),(75,14,13),silver)
    # Bake every rendered triangle at Normal CoreDeploy F1 as one rigid passenger.
    for i,(v,n,f,m) in enumerate(shell()):
        name='Core.F1.%02d'%i
        me=bpy.data.meshes.new(name);me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype('f').ravel())
        me.loops.add(f.size);me.loops.foreach_set('vertex_index',f.astype('i').ravel())
        me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i'))
        mat=bpy.data.materials.new('Core '+m['name']);mat.use_nodes=True
        p=mat.node_tree.nodes.get('Principled BSDF').inputs;pb=m['pbrMetallicRoughness']
        p['Base Color'].default_value=pb['baseColorFactor'];p['Roughness'].default_value=pb['roughnessFactor']
        p['Metallic'].default_value=pb['metallicFactor']
        p['Emission Color'].default_value=(*m['emissiveFactor'],1)
        p['Emission Strength'].default_value=m.get('extensions',{}).get('KHR_materials_emissive_strength',{}).get('emissiveStrength',1)
        me.materials.append(mat);me.update();me.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
        me.normals_split_custom_set_from_vertices(n.tolist())
        obj=bpy.data.objects.new(name,me);col.objects.link(obj);obj.parent=tray
    for i in range(1,206):
        t=min(i,206-i)
        lid.rotation_euler.x=math.radians(90)*ease(t,5,40)
        lid.keyframe_insert('rotation_euler',frame=i)
        for j,part in enumerate(stages,1):
            part.location.y=96*j*ease(t,44,91)
            part.keyframe_insert('location',frame=i)
    sc.frame_end=301
    for i,name in [(1,'Seated'),(40,'Unlocked'),(91,'Out'),(115,'Return'),(166,'Close'),(205,'Home'),(206,'Guard')]:
        sc.timeline_markers.new(name,frame=i)
    sc.frame_set(1)
    bpy.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
    io.info=lambda *_:(dest,model,vrm,blend)
    io.samples=lambda *_:dict(tray=range(1,206),cycle=range(206,302))
    io.V=version
    io.version=lambda _:version
    io.export(unit,True)
if mode in ('make','all','test'):build()
if mode in ('verify','photo','all','test'):
    exec((D/'audit.py').read_text('utf8'))
