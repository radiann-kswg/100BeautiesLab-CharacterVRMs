"""Armed helpers from Normal/72IUS8214. Adapted from approved rough.py; millimetres, -Y front."""
import bpy,bmesh,sys,math,json
from math import sin,cos,pi,radians as rad,sqrt
from mathutils import Vector as V,Matrix as M
from pathlib import Path
import numpy as np
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=.001; sc.unit_settings.length_unit='MILLIMETERS'
sc.frame_start=1; sc.frame_end=96; sc.render.fps=24
bpy.context.preferences.filepaths.save_version=0
T=lambda *p:M.Translation(V(p))
R=lambda a,u:M.Rotation(rad(a),4,u)
Z=V((0,0,1)); X=V((1,0,0)); ID=M.Identity(4)
def polar(a,r=1,z=0): return V((r*cos(rad(a)),r*sin(rad(a)),z))
def sphere(a,t,r): return polar(a,r*sin(rad(t)),r*cos(rad(t)))
def ease(f,l,h):
    x=max(0,min(1,(f-l)/(h-l)))
    return x*x*(3-2*x)
def mat(name,c,metal=0,rough=.26,glow=0):
    m=bpy.data.materials.new(name); m.use_nodes=True; m.diffuse_color=(*c,1)
    p=m.node_tree.nodes.get('Principled BSDF').inputs
    for key,v in [('Base Color',(*c,1)),('Roughness',rough),('Metallic',metal),('Coat Weight',.24 if metal<.5 else .08),('Coat Roughness',.18),('Emission Color',(*c,1)),('Emission Strength',glow)]: p[key].default_value=v
    return m
A=mat('Porcelain',(.81,.84,.88),.085,.245)
U=mat('Indigo enamel',(.014,.042,.146),.25,.25)
S=mat('Silver',(.62,.69,.78),.84,.245)
L=mat('Polished edge',(.83,.88,.94),.78,.17)
B=mat('Tempered steel',(.077,.115,.18),.76,.29)
N=mat('Midnight glass',(.006,.012,.031),.28,.175)
C=mat('Input',(.19,.52,.88),.19,.205,.22)
E=mat('Through',(.79,.933,1),.06,.18,2.1)
G=mat('Selection',(.67,.007,.018),.22,.21,.24)
F=bpy.data.fonts.load(str(D.parents[2]/'DesignSystem/fonts/PenchantManufacture-zero-numeral.otf'))
parts={}; data={}; motion={}
def group(n,move=lambda f:ID):
    global name,collection
    name=n; collection=bpy.data.collections.new(n); sc.collection.children.link(collection)
    ob=bpy.data.objects.new(n,None); collection.objects.link(ob); ob.rotation_mode='QUATERNION'; ob.empty_display_size=4
    parts[n]=ob; data[n]=[]; motion[n]=move
def mesh(label,vs,fs,m,b=0,smooth=False,xf=ID):
    me=bpy.data.meshes.new(label); me.from_pydata([xf@V(p) for p in vs],[],fs); me.update()
    bm=bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.00015)
    bmesh.ops.delete(bm,geom=[e for e in bm.edges if e.is_wire],context='EDGES')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
    if b:
        edges=[e for e in bm.edges if e.is_manifold and e.calc_face_angle()>.73]
        if edges: bmesh.ops.bevel(bm,geom=edges,offset=b,segments=2,profile=.5,affect='EDGES',clamp_overlap=True)
    bm.normal_update()
    for f in bm.faces: f.smooth=bool(smooth or (b and f.calc_area()<b*b*8))
    for e in bm.edges: e.smooth=e.is_manifold and e.calc_face_angle(0)<.69
    bm.to_mesh(me); bm.free(); me.update()
    o=bpy.data.objects.new(name+' • '+label,me); collection.objects.link(o); o.parent=parts[name]; me.materials.append(m)
    data[name].append(o); return o
def grid(rows,loop=False,close=False,caps=False):
    n=len(rows[0]); h=len(rows); faces=[]
    for j in range(h if close else h-1):
        for i in range(n if loop else n-1):
            a=j*n; b=((j+1)%h)*n; k=(i+1)%n
            faces.append((a+i,a+k,b+k,b+i))
    if caps: faces.extend([tuple(range(n)),tuple(range((h-1)*n,h*n))])
    return sum(rows,[]),faces
def lat(label,profile,m,p=(0,0,0),n=24,be=0,axis=Z,ring=False,xy=(1,1),phase=0):
    rows=[[(r*xy[0]*cos(2*pi*i/n+rad(phase)),r*xy[1]*sin(2*pi*i/n+rad(phase)),z) for i in range(n)] for r,z in profile]
    return mesh(label,*grid(rows,True,ring,not ring),m,be,n>10,T(*p)@Z.rotation_difference(V(axis)).to_matrix().to_4x4())
def rod(label,p,q,r,m,ri=0,be=.32,n=16):
    v=V(q)-V(p); h=v.length
    return lat(label,[(r,0),(r,h)]+([(ri,h),(ri,0)] if ri else []),m,p,n,be,v.normalized(),bool(ri))
def ball(label,p,r,m):
    return lat(label,[(max(.02,r*sin(pi*i/12)),-r*cos(pi*i/12)) for i in range(13)],m,p)
def box(label,p,size,m,b=1,a=0):
    x,y,z=(k/2 for k in size)
    rows=[[(i*x,j*y,h) for i,j in ((1,1),(-1,1),(-1,-1),(1,-1))] for h in (-z,z)]
    return mesh(label,*grid(rows,True,False,True),m,b,False,T(*p)@R(a,'Z'))
exec((D.parent/'studio.py').read_text('utf8'))
unit=D.name[-4:]
guard=unit=='8214'
H=1520 if guard else 1390
W=822 if guard else 696
top=H-156*1.76
Y=V((0,1,0))
pivots={}
def joint(key,p=(0,0,0),parent=None,angles=(0,0,0)):
    group(key)
    pivots[key]=V(p)
    o=parts[key]
    if parent: o.parent=parts[parent]
    o.location=V(p)-(pivots[parent] if parent else V((0,0,0)))
    o.rotation_mode='XYZ'; o.empty_display_size=12
    o['pivot_mm']=list(p); o['guard_deg']=list(angles)
    if any(angles):
        for f in range(1,97):
            k=ease(f,13,44)-ease(f,60,90)
            o.rotation_euler=[rad(a*k) for a in angles]
            o.keyframe_insert('rotation_euler',frame=f)
def finish():
    for k,obs in data.items():
        for o in obs: o.data.transform(T(*(-pivots[k])))
    sc.frame_set(1)
    setup(sc)
    scale=2.65 if guard else 2.2
    for l in bpy.data.objects:
        if l.type=='LIGHT':
            l.location*=scale; l.data.energy*=scale**2
            l.data.size*=scale; l.data.size_y*=scale
            l.rotation_euler=(V((0,0,H*.56))-l.location).to_track_quat('-Z','Y').to_euler()
    view(sc,30,8,1030 if guard else 695,2340 if guard else 1640)
    if unit in ('6264','62256'):view(sc,32,9,H/2,2020 if unit=='6264' else 2400)
    sc.render.resolution_x=960; sc.render.resolution_y=1200
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active; space.clip_end=20000; space.overlay.show_extras=False
            space.region_3d.view_location=(0,0,H*.55); space.region_3d.view_distance=3000
            space.region_3d.view_rotation=sc.camera.rotation_euler.to_quaternion()
            space.shading.color_type='MATERIAL'
    bpy.ops.wm.save_as_mainfile(filepath=str(D/(D.name+'.blend')),compress=True)
def prism(label,outline,p,t,m,b=1,rot=ID):
    return mesh(label,*grid([[(x,y,z) for x,z in outline] for y in (-t/2,t/2)],True,False,True),m,b,False,T(*p)@rot)
def fillet(label,pts,r,m,n=12):
    pts=list(map(V,pts)); rows=[]
    for i,p in enumerate(pts):
        t=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        a=t.cross(Y if abs(t.y)<.95 else X).normalized(); c=t.cross(a)
        rows.append([p+r*(a*cos(j*2*pi/n)+c*sin(j*2*pi/n)) for j in range(n)])
    mesh(label,*grid(rows,True,False,True),m,0,True)
def shell(label,profile,m,p,xy=(1,1),start=0,span=360,th=8,n=64,b=1):
    full=span==360
    rows=[[(xy[0]*r*cos(rad(start+span*i/n)),xy[1]*r*sin(rad(start+span*i/n)),z) for i in range(n+int(not full))] for r,z in profile+[(r-th,z) for r,z in profile[::-1]]]
    vs,fs=grid(rows,full,True)
    if not full:
        for j in [0,n]: fs.append(tuple(range(j,len(vs),n+1)))
    mesh(label,vs,fs,m,b,True,T(*p))
def insignia(p,h,zt,width):
    # Extrude only the outer and hole contours of the supplied planar triangles.
    tri=json.loads((D.parents[2]/'Symphony/Stamp/Symphony-X-triangles.json').read_text())
    pts={}; edges=set(); fs=[]
    for t in tri:
        f=[pts.setdefault(tuple(v),len(pts)) for v in t]
        fs.append(f)
        for a,b in zip(f,f[1:]+f[:1]):
            if (b,a) in edges: edges.remove((b,a))
            else: edges.add((a,b))
    n=len(pts)
    vs=[(x*h,y,z*h) for y in (-1.7,.5) for x,z in pts]
    mesh('Symphony.X',vs,fs+[[a+n for a in f[::-1]] for f in fs]+[(a,b,b+n,a+n) for a,b in edges],U,xf=T(*p))
    c=bpy.data.curves.new('Penchant','FONT'); c.body=unit; c.font=F; c.size=100; c.align_x=c.align_y='CENTER'; c.extrude=1.7
    o=bpy.data.objects.new('type',c); collection.objects.link(o); bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    co=np.array([v.co[:] for v in me.vertices]); co[:,:2]-=(co[:,:2].max(0)+co[:,:2].min(0))/2
    co[:,:2]*=width/np.ptp(co[:,0])
    mesh(unit,co,[list(f.vertices) for f in me.polygons],U,xf=T(p[0],p[1]-1,zt)@R(90,'X'))
    bpy.data.objects.remove(o,do_unlink=True); bpy.data.meshes.remove(me); bpy.data.curves.remove(c)
def spire(p,h,r):
    lat('Spire',[(r*1.22,0),(r*1.22,6),(r,10),(.44*r,h*.52),(2,h)],U,p,8,1,phase=22.5)
    ball('Spire end',V(p)+Z*h,4.6,L)
def head():
    joint('Neck',(0,0,top+24),'Waist',(0,0,-18 if guard else 14))
    k=1.76
    lat('Helmet',[(r*k,z*k) for r,z in [(26,22),(33,27),(40,34),(44,44),(46.5,55),(47,62),(46.8,77),(45,90),(40,102),(32,114),(22,122),(12,127),(1,130)]],A,(0,0,top),56,xy=(.94,1.08))
    for m,z0,z1,r,w in [(U,60,82,48.6,85),(B,63,79,49.1,62),(E,69,74,49.6,48)]:
        rows=[[polar(270+w*i/20,r1*k,top+z*k) for i in range(-20,21)] for r1,z in [(r-3,z0),(r-.9,z0),(r,z0+.9),(r,z1-.9),(r-.9,z1),(r-3,z1)]]
        vs,fs=grid(rows,False,True)
        for j in [0,40]: fs.append(tuple(range(j,len(vs),41)))
        mesh('Visor',[(x*.96,y*1.10,z) for x,y,z in vs],fs,m,.32,True)
    for j in [-1,1]:
        lat('Ear pivot',[(26,0),(26.4,6),(24,11),(18,15),(10,17)],S,(j*76,7,top+120),32,1,X*j)
        rod('Boss',(j*92,7,top+120),(j*95,7,top+120),10,U)
    points=[(-50,88,1.6),(-44,103,4),(-34,116,5),(-17,128,6),(0,134,7),(18,129,6.3),(36,117,6),(47,98,5),(52,78,4.7),(50,46,2)]
    rows=[]
    for i,(y,z,r) in enumerate(points):
        t=V((0,*points[min(len(points)-1,i+1)][:2]))-V((0,*points[max(0,i-1)][:2]))
        normal=t.normalized().cross(X)
        rows.append([V((0,0,top))+k*(V((r*cos(j*pi/8),y,z))+normal*(r*sin(j*pi/8))) for j in range(16)])
    mesh('Crest',*grid(rows,True,False,True),U,0,True)
    rod('Pin',(0,0,top+232),(0,0,H-11),6,S)
    ball('Finial',(0,0,H-7*k),7*k,G)
def bust():
    joint('Base')
    joint('Waist',(0,0,W),'Base')
    pr=[(130,0),(124,30),(130,66),(150,113),(174,165),(196,222),(207,266),(208,296),(200,324),(184,346),(157,365),(122,380),(82,393),(64,398)]
    lat('Tailcoat',pr,U,(0,0,W),64,1.8,xy=(1.06,.74))
    shell('Bib',[(r+5,z) for r,z in pr[:-1]],A,(0,0,W),(1.06,.745),218,104,6,36,1.4)
    lat('Belt',[(134,-15),(141,-9),(141,25),(133,31)],S,(0,0,W),64,2,xy=(1.06,.83))
    lat('Belt enamel',[(142,-3),(142,18),(138,18),(138,-3)],B,(0,0,W),64,1,ring=True,xy=(1.06,.83))
    for r,y,m in [(27,126,S),(17,131,U),(12,135,G)]: rod('Buckle',(0,-112,W+8),(0,-y,W+8),r,m,be=2,n=32)
    for i in range(6):
        h=[292,212,134][i%3]; a=rad(250 if i<3 else 290)
        r=np.interp(h,[v[1] for v in pr],[v[0] for v in pr])+5
        p=V((r*1.06*cos(a),r*.745*sin(a),W+h)); d=V((cos(a),1.3*sin(a),-.18)).normalized()
        rod('Setting',p-d*7,p+d*7,18,S,be=2.2,n=28)
        lat('Signal',[(13,6),(13,10),(10,13),(4,14)],(G if i<3 else E) if i in ([0,2,5] if guard or unit in ('6264','62256') else [0,2,3,5]) else C,p,24,1,d)
    lat('Gorget',[(103,0),(92,10),(73,32),(57,58),(53,74)],U,(0,0,top-40),48,1.4)
    rod('Neck bearing',(0,0,top+29),(0,0,top+38.4),40,B,be=1,n=40)
    lat('Piping',[(101,0),(103,3),(100,6),(95,6),(95,0)],L,(0,0,top-40),48,.65,ring=True)
    for j in [-1,1]:
        p=V((j*253,0,W+322))
        lat('Epaulette',[(80,-10),(79,1),(73,16),(60,30),(43,40),(22,48),(2,50)],A,p,40,1.5,xy=(1,.95))
        lat('Epaulette rim',[(76,-17),(83,-13),(83,-5),(78,-2)],S,p,40,1.6,xy=(1,.95))
        for i in range(9):
            a=-100+25*i+(180 if j<0 else 0); q=p+polar(a,76,-13)
            rod('Fringe',q,q-Z*33,5.2,S,be=1.2,n=12)
        spire(p+Z*44,118,22)
    head()
def arm(j,el,wr,angles):
    side='L' if j>0 else 'R'
    sh=V((j*270,0,W+279)); el=V(el); wr=V(wr)
    joint('Shoulder.'+side,sh,'Waist',(angles[0],0,-17 if guard and j>0 else 0))
    v=(el-sh).normalized(); h=(el-sh).length
    cuff=[(37,h-49),(25,h-37)] if unit in ('6264','62256') else [(43,h-34),(36,h-24)]
    lat('Sleeve',[(29,-9),(33,7),(42,h*.29),(49,h*.65)]+cuff,U,sh,32,2,v)
    ball('Elbow joint',el,44,S)
    ball('Shoulder pivot',sh,25,S)
    joint('Elbow.'+side,el,'Shoulder.'+side,(angles[1],0,0))
    d=(wr-el).normalized(); h=(wr-el).length
    lat('Forearm',[(37,45),(41,57),(41,h*.6),(34,h-31)],U,el,32,2,d)
    lat('Gauntlet',[(42,h-90),(45,h-68),(55,h-41),(56,h-34)],A,el,36,1.6,d)
    lat('Cuff rim',[(54,h-41),(59,h-39),(59,h-31),(54,h-30)],S,el,36,1.3,d)
    joint('Wrist.'+side,wr+d*11,'Elbow.'+side,(angles[2],0,7 if guard and j>0 else 0))
    ball('Glove',wr+d*11,39,A)
    return side

