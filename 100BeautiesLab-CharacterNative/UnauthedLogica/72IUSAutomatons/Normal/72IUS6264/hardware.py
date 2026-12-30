"""72IUS62 series. Adapted from approved rough.py; millimetres, -Y front."""
import bpy,bmesh,sys,math,json
from math import sin,cos,pi,radians as rad,sqrt
from mathutils import Vector as V,Matrix as M
from pathlib import Path
import numpy as np
NUM=D.name[5:]
sys.path.insert(0,str(D))
from studio import setup
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.unit_settings.system='METRIC'; sc.unit_settings.scale_length=.001; sc.unit_settings.length_unit='MILLIMETERS'
sc.frame_start=1; sc.frame_end=205; sc.render.fps=24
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
        if edges: bmesh.ops.bevel(bm,geom=edges,offset=b,segments=1 if b<.42 else 2,profile=.5,affect='EDGES',clamp_overlap=True)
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
def plate(label,rows,m,th,b=.32):
    periodic=(rows[0][0]-rows[0][-1]).length<.001 and (rows[-1][0]-rows[-1][-1]).length<.001
    if periodic: rows=[row[:-1] for row in rows]
    vs,fs=grid(rows,periodic); n=len(vs); edges=set()
    for face in fs:
        for i,j in zip(face,face[1:]+face[:1]):
            if (j,i) in edges: edges.remove((j,i))
            else: edges.add((i,j))
    fs=fs+[tuple(i+n for i in face[::-1]) for face in fs]+[(i,j,j+n,i+n) for i,j in edges]
    return mesh(label,vs+[v-v.normalized()*th for v in vs],fs,m,b,True)
def arch(label,a,hw,lo,sho,tip,r,m,th,lower=False):
    rows=[]
    for k in range(21):
        t=lo+(sho-lo)*k/10 if k<=10 else sho+(tip-sho)*(k-10)/10
        w=hw*(1 if k<=10 else 2*sqrt(1-.75*((k-10)/10)**2)-1)
        rows.append([sphere(a+w*i/7,180-t if lower else t,r) for i in range(-7,8)])
    return plate(label,rows,m,th,min(.38,th*.28))
def band(label,a,w,t1,t2,r,m,th,n=16,h=2):
    return plate(label,[[sphere(a+w*i/n,t1+(t2-t1)*j/h,r) for i in range(-n,n+1)] for j in range(h+1)],m,th,min(.34,th*.26))
def pocket(obj,tool):
    bpy.context.view_layer.update()
    mod=obj.modifiers.new('Recess','BOOLEAN')
    mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=tool
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    data[name].remove(tool)
    bpy.data.objects.remove(tool,do_unlink=True)
    # Keep the curved enamel smooth and the walls of the recess sharp.
    obj.data.set_sharp_from_angle(angle=rad(40))
def number(size,xf,m,base,text=NUM):
    c=bpy.data.curves.new(text,'FONT'); c.body=text; c.font=F; c.size=size; c.align_x=c.align_y='CENTER'; c.extrude=.63
    o=bpy.data.objects.new('type',c); collection.objects.link(o); bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm=bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.001)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if e.calc_length()>6],cuts=3)
    bm.verts.index_update()
    fs=[[a.index for a in f.verts] for f in bm.faces]
    def stamp(label,r,t):
        v=[(x,y-size*.1,sqrt((r+t*z)**2-x*x-(y-size*.1)**2)) for x,y,z in [a.co[:] for a in bm.verts]]
        return mesh(label,v,fs,m,0,True,xf)
    pocket(base,stamp('Punch',174,3.8))
    stamp(text,171.54,1)
    bm.free(); bpy.data.objects.remove(o,do_unlink=True); bpy.data.meshes.remove(me); bpy.data.curves.remove(c)
def strut(key,start,end,n,length,r,step=1.12,offset=0):
    for i in range(n):
        def move(f,i=i):
            p=start(f); delta=end(f)-p; axis=delta.normalized()
            pos=p+axis*(offset+(delta.length-length-2*offset)*i/(n-1))
            return T(*pos)@Z.rotation_difference(axis).to_matrix().to_4x4()
        group(key+str(i),move)
        ro=r-step*i
        rod('Tube',(0,0,0),(0,0,length),ro,[S,U,B,L,U,S,B,S,U][i],ro-step*.62 if i<n-1 else 0,.21,16)
