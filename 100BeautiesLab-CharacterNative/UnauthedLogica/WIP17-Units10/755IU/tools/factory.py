"""Millimetres, Z up. Local geometry follows its carrier from storage to deployment."""
import sys, math, struct, json, hashlib
from pathlib import Path
import bpy, bmesh, numpy as np
from mathutils import Vector as V, Matrix as M, Quaternion as Q
from math import sin,cos,radians as rad,sqrt,pi
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here.parents[2]/'WIP13')]
from capture import decode
n=sys.argv[-1]
number,cyr,H={'ID1':('141','ИД1',650),'LD1':('60','ЛД1',620),'LE2':('23','ЛЕ2',630),
              'LR1':('50','ЛР1',630),'LR3':('53','ЛР3',650)}[n]
tag='755IU-'+n
out=here.parent/n
out.mkdir(exist_ok=True)
fontfile=Path('D:/VisualStudio Code Userfile/7Vx4Series/7V4400SeriesDIPComponent/branding/PenchantManufacture/assets/fonts/PenchantManufacture-zero-numeral.otf')
digits=here.parents[2]/'WIP10/Source/7274-brand-numerals-penchant.glb'
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
O=V((0,0,0))
I=Q()
def rot(axis,a):return Q(axis,rad(a))
def smooth(f,a,b):
    x=min(1,max(0,(f-a)/(b-a)))
    return x*x*(3-2*x)
def tr(p,q=I):return M.LocRotScale(V(p),q,None)
def polar(a):return rot(Z,a)@X
def point(a,e,r=166):
    return r*(polar(a)*cos(rad(e))+Z*sin(rad(e)))
A,D,B,P,T,G='Ivory','Graphite','Brass','Logic','Signal','Glass'
# DESIGN.md 16:40, linear RGB, metallic, roughness. Keep legacy slot names.
palette={A:(.034,.044,.070,.75,.32), D:(.584,.738,.823,.60,.27),
         B:(1,.195,.014,.35,.30), P:(.451,.014,.023,.40,.32),
         T:(1,.050,.003,.10,.20), G:(.584,.738,.823,.10,.13)}
emission={T:.35,B:.10}
def material(key):
    if key in bpy.data.materials:return bpy.data.materials[key]
    r,g,b,metal,rough=palette[key]
    m=bpy.data.materials.new(key);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF').inputs
    m.diffuse_color=(r,g,b,.085 if key==G else 1)
    bs['Base Color'].default_value=m.diffuse_color
    bs['Alpha'].default_value=m.diffuse_color[3]
    bs['Metallic'].default_value=metal;bs['Roughness'].default_value=rough
    if key in (T,B):
        bs['Emission Color'].default_value=m.diffuse_color
        bs['Emission Strength'].default_value=emission[key]
    return m

class Carrier:
    def __init__(self,key,p=(0,0,0),end=None,q=I,finish=I,t=(1,88),parent='hips',poses=None):
        assert key not in bones
        self.key=key;self.parent=parent;self.t=t
        bones[key]=self
        self.frames=[]
        for f in range(1,89):
            u=smooth(f,*t)
            self.frames.append(poses[f-1] if poses else tr(V(p).lerp(V(end if end is not None else p),u),q.slerp(finish,u)))
        self.parts=[]
    def at(self,k,p=O):return self.frames[k]@V(p)
    def mesh(self,label,vertices,faces,mat,bevel=0):
        name=self.key+' '+label
        m=bpy.data.meshes.new(name)
        m.from_pydata([tuple(v) for v in vertices],[],faces);m.update()
        bm=bmesh.new();bm.from_mesh(m)
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        # Blender can orient a closed shell inward at the crown's folded rim.
        if bm.calc_volume(signed=True)<0 and all(e.is_manifold for e in bm.edges):
            bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        if bevel:
            bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=3,affect='EDGES',clamp_overlap=True)
        bm.to_mesh(m);bm.free();m.update()
        for face in m.polygons:face.use_smooth=True
        m.set_sharp_from_angle(angle=.58)
        m.materials.append(material(mat))
        self.parts.append(m)
    def box(self,label,p,size,mat=D,b=1.6,q=I):
        x,y,z=[a/2 for a in size]
        v=[V(p)+q@V((i*x,j*y,k*z)) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        self.mesh(label,v,[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],mat,min(b,min(size)*.43))
    def lathe(self,label,p,rows,mat,axis=Z,N=32,loop=False):
        q=Z.rotation_difference(V(axis))
        v=[];faces=[]
        for z,r,*etc in rows:
            ry,dx,dy=etc or (r,0,0)
            v.extend(V(p)+q@V((dx+r*cos(j*2*pi/N),dy+ry*sin(j*2*pi/N),z)) for j in range(N))
        for i in range(len(v) if loop else len(v)-N):
            j=i+1 if (i+1)%N else i+1-N
            faces.append((i,j,(j+N)%len(v),(i+N)%len(v)))
        if not loop:faces.extend([tuple(reversed(range(N))),tuple(range(len(v)-N,len(v)))])
        self.mesh(label,v,faces,mat)
    def pin(self,label,p,r,h,mat=D,axis=Z,N=24):
        a=h/2;b=min(h*.22,r*.18,1.8)
        self.lathe(label,p,[(-a,r-b),(-a+b,r),(a-b,r),(a,r-b)],mat,axis,N)
    def ring(self,label,p,r,w,h,mat=A,axis=Z,N=32):
        a=h/2;b=min(w*.29,h*.27,1.6)
        self.lathe(label,p,[(-a,r-w),(-a,r-b),(-a+b,r),(a-b,r),(a,r-b),(a,r-w)],mat,axis,N,True)
    def bolt(self,p,axis,r=3,mat=D):
        self.pin('rivet',p,r,r*.83,mat,axis,8)
        self.pin('hex seat',V(p)+V(axis)*r*.4,r*.47,.6,A if mat==D else D,axis,6)
    def line(self,label,pts,r,mat):
        # Swept elbow with filleted corners and a constant section.
        pts=list(map(V,pts));path=[pts[0]]
        for a,b,c in zip(pts,pts[1:],pts[2:]):
            d=min((b-a).length*.44,(c-b).length*.44,2.4*r)
            l=b+(a-b).normalized()*d;h=b+(c-b).normalized()*d
            for u in np.linspace(0,1,6):path.append(l.lerp(b,u).lerp(b.lerp(h,u),u))
        path.append(pts[-1]);v=[];N=12
        for j,p in enumerate(path):
            z=(path[min(j+1,len(path)-1)]-path[max(j-1,0)]).normalized()
            x=z.orthogonal().normalized() if not j else (x-z*z.dot(x)).normalized()
            y=z.cross(x)
            v.extend(p+r*(x*cos(2*pi*k/N)+y*sin(2*pi*k/N)) for k in range(N))
        self.mesh(label,v,[(i,i+(1 if (i+1)%N else 1-N),i+(N+1 if (i+1)%N else 1),i+N) for i in range(len(v)-N)]+
                  [tuple(range(N)),tuple(range(len(v)-N,len(v)))],mat)
    def plate(self,label,az,el,mat=A,r=166,thick=3.6,local=None):
        # Double wall with radial returns on all four edges.
        inv=local or self.frames[0].inverted()
        na=max(3,round((az[1]-az[0])/5));ne=max(3,round((el[1]-el[0])/4))
        v=[inv@point(a,e,r0) for r0 in (r,r-thick) for e in np.linspace(*el,ne+1) for a in np.linspace(*az,na+1)]
        w=na+1;N=len(v)//2;faces=[]
        for i in range(N-w):
            if (i+1)%w:
                faces.extend([(i+k,i+1+k,i+w+1+k,i+w+k) for k in (0,N)])
        edge=list(range(w))+list(range(w+na,N,w))+list(range(N-2,N-w-1,-1))+list(range(N-2*w,0,-w))
        for i,j in zip(edge,edge[1:]+edge[:1]):faces.append((i,j,j+N,i+N))
        self.mesh(label,v,faces,mat)

def start():
    global bones
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bones={}
    return bones

def link(name,a,p,b,h,length,guide,radial=4,mat=D):
    # Two equal rigid links. The elbow is solved again at every frame.
    poses=[[],[]]
    for k in range(88):
        l,r=a.at(k,p),b.at(k,h);v=r-l
        assert v.length<2*length,(name,k,v.length,2*length)
        axis=v.normalized();side=V(guide)-axis*axis.dot(V(guide))
        elbow=(l+r)/2+side.normalized()*sqrt(length**2-v.length_squared/4)
        for j,(s,e) in enumerate(((l,elbow),(elbow,r))):
            poses[j].append(tr(s,Z.rotation_difference(e-s)))
    for j in range(2):
        c=Carrier(name+str(j),parent=a.key,poses=poses[j])
        c.pin('link',Z*length/2,radial,length,mat)
        for z in (0,length):
            c.pin('clevis',Z*z,radial*1.47,radial*2.25,D,X,16)
        c.ring('ferrule',Z*(length*.26),radial+1.2,2,3,A,Z,16)


def textmesh(c,string,width,height,where,mat=D,numeral=False):
    if numeral:
        doc,get=decode(digits);vs=[];fs=[];x=0
        for ch in string:
            pair,side={'0':('00',0),'1':('11',0),'2':('20',0),'3':('30',0),'4':('14',1),'5':('05',1),'6':('06',1)}[ch]
            p=doc['meshes'][next(a['mesh'] for a in doc['nodes'] if a['name']=='Brand'+pair)]['primitives'][0]
            v=get(p['attributes']['POSITION'])*1000
            f=get(p['indices']).reshape(-1,3)
            spans=v[f,0]
            edges=sorted(zip(spans.min(1),spans.max(1)))
            split=max((lo-max(t[1] for t in edges[:i]),lo) for i,(lo,hi) in enumerate(edges) if i)[1]
            tri=v[f[(spans.min(1)>=split)==bool(side)]].reshape(-1,3).copy()
            tri[:,0]+=x-tri[:,0].min();x=tri[:,0].max()+2.3
            vs.extend(tri)
        vs,idx=np.unique(np.array(vs),axis=0,return_inverse=True)
        fs=idx.reshape(-1,3).tolist()
    else:
        data=bpy.data.curves.new('stamp','FONT')
        data.font=bpy.data.fonts.load(str(fontfile),check_existing=True)
        data.body=string;data.extrude=.024;data.resolution_u=4
        ob=bpy.data.objects.new('stamp',data);bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me=ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        vs=np.array([v.co[:] for v in me.vertices]);fs=[tuple(f.vertices) for f in me.polygons]
        bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.curves.remove(data)
    size=np.ptp(vs,0);vs=(vs-(vs.max(0)+vs.min(0))/2)*min(width/size[0],height/size[1])
    vs[:,2]*=.45/np.ptp(vs[:,2])
    c.mesh('mark '+string,[where(x,y,z) for x,y,z in vs],fs,mat)

def stamp(c,label,p,w,h,mat=D):
    textmesh(c,label,w,h,lambda x,y,z:V(p)+V((x,-z,y)),mat)

def port(c,p,r,lit=True):
    p=V(p)
    c.pin('barrel seat',p,r,7,D,Y)
    c.ring('lamp bezel',p-3*Y,r*.88,r*.21,4,T if lit else A,Y,24)
    c.pin('insulator',p-3.6*Y,r*.61,1.4,D,Y,20)
    c.pin('contact',p-4.3*Y,r*.24,.9,B,Y,12)

