"""Radius budget and a 24 fps motion sample of the four folding shoes.

All millimetres are local to the centre of a 350 mm envelope. The cartridge is
shown alone so that its release and retrieval can be inspected from below.
"""
from pathlib import Path
from math import sqrt,pi,sin,cos,hypot,asin
import numpy as np
import sys,json
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'72TS-ArmoredVRM-r07'))
import h_rig as h

R=175.
# x is the radius direction; y is tangent to the frame; local z is up.
X=177.; Z=-91.4; TH=1.4; PIN=1.65
A=sqrt(R**2-(Z+TH)**2); LENGTH=X-A
N=96
IVORY,SILVER,BRONZE,DARK,PINK=range(5)
class Shape:
    def __init__(self):self.parts={}
    def face(self,k,*p):self.parts.setdefault(k,[]).append(p)
    def sleeve(self,k,x,z,y0,y1,r0,r1,n=32):
        # Tangent shaft. Positive rotation of this XZ cross-section faces -Y.
        outer=[];inner=[]
        for i in range(n):
            a=i*2*pi/n
            outer.append((x+r1*cos(a),z+r1*sin(a)))
            inner.append((x+r0*cos(a),z+r0*sin(a)))
        self.bore(k,outer,inner,y0,y1)
    def bore(self,k,outer,inner,low,high):
        def pt(p,y):return [p[0],y,p[1]]
        for j in range(len(outer)):
            a,b,c,d=outer[j-1],outer[j],inner[j],inner[j-1]
            self.face(k,pt(a,low),pt(b,low),pt(c,low),pt(d,low))
            self.face(k,pt(d,high),pt(c,high),pt(b,high),pt(a,high))
            self.face(k,pt(a,low),pt(a,high),pt(b,high),pt(b,low))
            self.face(k,pt(c,low),pt(c,high),pt(d,high),pt(d,low))
    def guided(self):
        # Bottom trunnion bearings. The cheek runs to the underside of the hoop.
        for y0,y1 in [(-9.8,-7.25),(7.25,9.8)]:
            curve=[(X+1.5*cos(t),Z+1.5*sin(t)) for t in np.linspace(pi,2*pi,17)]
            outer=curve+[(X+1.5,0),(X-1.5,0)]
            inner=[(X+.92*cos(t),Z+.92*sin(t)) for t in np.r_[np.linspace(pi,2*pi,17),pi/4,3*pi/4]]
            self.bore(SILVER,outer,inner,y0,y1)
        self.sleeve(BRONZE,X,Z,-10,10,.38,.82)
        for a,b in [(-10,-9.8),(9.8,10)]:self.sleeve(DARK,X,Z,a,b,.82,PIN)
    def hoop(self):
        # Circumferential bands with a rose stripe and four inspection marks.
        for a,b,m in [(0,4,IVORY),(4,6,PINK),(6,10,IVORY)]:
            def pt(i,r,z):return [r*cos(i*2*pi/N),r*sin(i*2*pi/N),z]
            for j in range(N):
                o,p,s,t=pt(j,178.7,a),pt(j+1,178.7,a),pt(j+1,178.7,b),pt(j,178.7,b)
                i,l,k,r=pt(j,175.5,a),pt(j+1,175.5,a),pt(j+1,175.5,b),pt(j,175.5,b)
                self.face(BRONZE if a==4 and j%(N//4) in (0,N//4-1) else m,o,p,s,t)
                self.face(DARK,l,i,r,k)
                if b==10:self.face(IVORY,t,s,k,r)
                if a==0:self.face(SILVER,i,l,p,o)
    def shoe(self):
        # Flat contact line at the inner tip. Rounded outside around pivot.
        outer=[(TH*cos(t),TH*sin(t)) for t in np.linspace(-pi/2,pi/2,17)]+[(-LENGTH,TH),(-LENGTH,-TH)]
        inner=[(.94*cos(t),.94*sin(t)) for t in np.r_[np.linspace(-pi/2,pi/2,17),.75*pi,1.25*pi]]
        self.bore(BRONZE,outer,inner,-7,7)
    def mesh(self,w,label):
        prim=[]
        for k,faces in self.parts.items():
            v=(np.asarray(faces)/1000).astype('f')
            normal=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
            normal/=np.linalg.norm(normal,axis=1)[:,None]
            idx=np.arange(len(v)*4).reshape(-1,4)[:,[0,1,2,0,2,3]]
            prim.append(w.primitive(k,dict(POSITION=v.reshape(-1,3),NORMAL=normal.repeat(4,0)),idx))
        w.g['meshes'].append(dict(name=label,primitives=prim))
        return len(w.g['meshes'])-1

def case():
    g=dict(asset=dict(version='2.0',generator='72TS R10 / support motion'),scene=0,
           scenes=[dict(nodes=[0])],nodes=[],buffers=[dict(byteLength=0)])
    g['materials']=[dict(name=n,pbrMetallicRoughness=dict(baseColorFactor=rgb+[1],roughnessFactor=.35,
             metallicFactor=metal)) for n,rgb,metal in [('Porcelain',[.875,.859,.828],.08),('Guide',[.42,.476,.53],.6),
             ('Moving shoe',[.82,.426,.056],.55),('Axle',[.037,.037,.055],.25),('Trim',[.812,.53,.54],.1)]]
    w=h.Writer(g)
    group=Shape();group.hoop();hoop=group.mesh(w,'Seat')
    body=Shape();body.guided();carrier=body.mesh(w,'Yoke')
    blade=Shape();blade.shoe();shoe=blade.mesh(w,'Shoe')
    node=g['nodes'];node.append(dict(name='Dock',rotation=[-sqrt(.5),0,0,sqrt(.5)],children=[1]))
    node.append(dict(name='Ring',mesh=hoop,children=[]))
    anim=dict(name='ReleaseAndReturn',channels=[],samplers=[])
    g['animations'].append(anim)
    def key(i,path,t,v):
        anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=i,path=path)))
        anim['samplers'].append(dict(input=w.acc(np.array(t)[:,None],bounds=True),output=w.acc(v),interpolation='LINEAR'))
    # Local travel only. Frame 0 starts with the core just landed and still supported.
    key(1,'translation',[0,1,3,4,6,7],[[0,0,z] for z in [0,0,.305,.305,0,0]])
    for i in range(4):
        j=len(node);node[1]['children'].append(j)
        node.append(dict(name='Yoke_'+str(i),rotation=[0,0,sin(i*pi/4),cos(i*pi/4)],mesh=carrier,children=[j+1]))
        node.append(dict(name='Shoe_'+str(i),translation=[X/1000,0,Z/1000],mesh=shoe))
        key(j+1,'rotation',[0,1,6,7],[[0,-sin(a),0,cos(a)] for a in [0,pi/4,pi/4,0]])
    assert not g['skins']
    g.pop('skins')
    targets(g)
    return h.pack(g,w.b)

def targets(g):
    for m in g['meshes']:
        for p in m['primitives']:
            for i in p['attributes'].values():
                g['bufferViews'][g['accessors'][i]['bufferView']]['target']=34962
            g['bufferViews'][g['accessors'][p['indices']]['bufferView']]['target']=34963

def save(path,b):
    if path.is_file():assert path.read_bytes()==b
    else:path.write_bytes(b)

def verify(file):
    g,b=h.unpack(file);motion=h.paths(g,b)
    assert len(motion)==5
    t=np.linspace(0,7,7*96+1)
    tt,travel,_=motion['Ring','translation']
    rise=np.interp(t,tt,travel[:,2])*1000
    assert max(abs(rise-rise[::-1]))<.0001
    # The closest point of the rectangle is the inner, upper corner until the
    # projected centre is beyond its span. Clamp that projection to the local box.
    for j in range(4):
        tt,q,_=motion['Shoe_'+str(j),'rotation']
        a=np.interp(t,tt,-2*np.arctan2(q[:,1].astype(float),q[:,3].astype(float)))
        assert np.max(abs(a-a[::-1]))<1e-6 and np.min(a[rise>0])>=pi/2-1e-6
    c,s=np.cos(a),np.sin(a)
    u=np.clip(-X*c-(Z+rise)*s,-LENGTH,TH)
    v=np.clip(X*s-(Z+rise)*c,-TH,TH)
    dist=np.hypot(X+u*c-v*s,Z+rise+u*s+v*c)
    assert dist.min()>=175-1e-6
    # Check dimensions again on the actual GLB vertices. A horizontal
    # displacement in the folded state has no effect on the withdrawal proof.
    data=[]
    for n in g['nodes'][1:4]:
        vs=np.vstack([p for p,f,pr in h.mesh(g,b,n)])*1000.
        data.append(vs.astype('d'))
    hoop,rest,tip=data
    assert abs(tip[:,0].min()+LENGTH)<.0001 and abs(tip[:,2].max()-TH)<.0001
    x=X+tip[None,:,0]*c[:,None]-tip[None,:,2]*s[:,None]
    z=Z+tip[None,:,0]*s[:,None]+tip[None,:,2]*c[:,None]+rise[:,None]
    outer=max(float(np.max(np.hypot(x,tip[None,:,1]))),float(np.max(np.linalg.norm(rest[:,:2],axis=1))),
              float(np.max(np.linalg.norm(hoop[:,:2],axis=1))))
    assert outer<179 and z.min()>-174.7
    assert z[np.argmax(rise)].min()>175
    metrics=dict(file=file.name,sha=h.sha(file),unique_mesh_triangles=h.count(g),instances=9,
            frames_96fps=len(t),outer_radius_mm=outer,hoop_chord_mm=175.5*cos(pi/N),
            floor_lower_bound_mm=174.7+Z-hypot(LENGTH,TH),withdraw_travel_mm=305,
            withdrawal_inner_bound_mm=min(175.5*cos(pi/N),X-PIN,X-TH),yoke_side_gap_mm=.25,
            ground_before_release=True,rigged_to_machine=False)
    return metrics

if __name__=='__main__':
    f=ROOT/'72TS-Fork-r10.glb'
    save(f,case())
    result=verify(f)
    save(ROOT/'fork.json',(json.dumps(result,indent=2)+'\n').encode());print(result)
