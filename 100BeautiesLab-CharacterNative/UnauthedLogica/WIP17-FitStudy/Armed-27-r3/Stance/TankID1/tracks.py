"""Static B-deck tracked ID1. All lengths in mm in VRM axes. +Z forward, +Y up."""
import sys
from pathlib import Path
from math import atan2, pi, sin, cos
from functools import lru_cache
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/'DeckID1'))
from form import model as deck, np, bones, names
from collections import defaultdict

# Clockwise in the Z,Y plane: the upper return passes above the road wheels.
# Positive signed distance is outward. Rollers, guides and track share this path.
centres=np.array([[-1130,254],[1250,254],[1004,174],[-884,174]],float)
R=148
def outline():
    pts=[]
    for i,p in enumerate(centres):
        e=p-centres[i-1];d=centres[(i+1)%4]-p
        a=atan2(e[0],-e[1]);b=atan2(d[0],-d[1])
        if b>a:b-=2*pi
        for t in np.linspace(a,b,max(3,round((a-b)*13))):
            pts.append([*p,cos(t),sin(t)])
    return np.array(pts)
profile=outline()
curve=profile[:,:2]+R*profile[:,2:]
loop=np.r_[curve,curve[:1]]
lengths=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(loop,axis=0),axis=1))]
links=72
pitch=lengths[-1]/links
def at(d):
    return np.array([np.interp(d%lengths[-1],lengths,col) for col in loop.T])

def bevel(w,h,c):
    return np.array([[-w+c,-h],[w-c,-h],[w,-h+c],[w,h-c],[w-c,h],[-w+c,h],[-w,h-c],[-w,-h+c]])
def skin(a,b):
    an=np.roll(a,-1,axis=0);bn=np.roll(b,-1,axis=0)
    return np.vstack([np.stack([a,an,bn],1),np.stack([a,bn,b],1)])
def solid(a,b):
    return np.vstack([skin(a,b),*[np.array([a[0],a[k+1],a[k]])[None] for k in range(1,len(a)-1)],
                     *[np.array([b[0],b[k],b[k+1]])[None] for k in range(1,len(b)-1)]])

def hardware():
    pieces=defaultdict(list)
    def put(n,c,t):
        t=np.asarray(t,dtype=float)
        if np.einsum('ij,ij->',t[:,0],np.cross(t[:,1],t[:,2]))<0:t=t[:,::-1]
        pieces[(n,c)].append(t)
    def side(n,c,x1,x2,poly):
        def layer(x):return np.array([[x,y,z] for z,y in poly])
        put(n,c,solid(layer(x1),layer(x2)))
    def hub(n,c,x1,x2,z,y,r,N=20,start=0):
        circle=np.arange(N)*2*pi/N+start
        side(n,c,x1,x2,ziplist(z+r*np.cos(circle),y+r*np.sin(circle)))
    def ziplist(a,b):return list(zip(a,b))
    def belt(x,r):
        zy=profile[:,:2]+r*profile[:,2:]
        return np.c_[np.full(len(zy),x),zy[:,1],zy[:,0]]
    # Single closed belt on each side, four strips including the two edges.
    rings=[belt(x,r) for x,r in [(574,134),(574,154),(961,154),(961,134)]]
    put('Band',3,np.vstack([skin(rings[k-1],rings[k]) for k in range(4)]))
    for k in range(links):
        d=k*pitch
        # Centre the lower shoes on the ground. Keep the ends separated.
        p=at(d);u=at(d+1)-at(d-1);u/=np.linalg.norm(u)
        v=np.array([-u[1],u[0]])
        def shoe(c,shape,low,high):
            def layer(r):
                a=p+shape[:,1,None]*u+r*v
                return np.c_[shape[:,0]+770,a[:,1],a[:,0]]
            put('Tread',c,solid(layer(low),layer(high)))
        shoe(0,bevel(204,33,9),4,19)
        for s in (-1,1):
            shoe(3,np.array([[10*s,-20],[188*s,-7],[188*s,16],[10*s,6]]),17,26)
        hub('Pin',1,963,980,*p,10,8)
    # Frame is anchored to the existing hull. Axles terminate inside the roller hubs.
    for z in (-825,945):
        # Keep the raised inboard shoulder under the hull, clear of the return run.
        side('Saddle',0,466,550,[(z-149,360),(z-84,188),(z+92,188),(z+142,353),(z+64,396),(z-85,396)])
        side('Saddle',0,550,686,[(z-149,360),(z-84,188),(z+92,188),(z+142,353),(z+64,382),(z-85,382)])
    side('Chassis',0,600,863,[(-1144,258),(-910,125),(1030,125),(1264,258),(1098,341),(-990,341)])
    side('Bearer',1,856,888,[(-1128,265),(-865,214),(985,214),(1248,265),(1065,315),(-945,315)])
    for z in np.linspace(-870,990,7):
        hub('Roller',3,638,941,z,149,109,24)
        hub('Roller',1,938,952,z,149,89,24)
        hub('Roller',0,949,960,z,149,72,16)
        hub('Roller',1,957,970,z,149,40,12)
        hub('Roller',0,966,980,z,149,24,8)
    for z in (-1130,1250):
        hub('End',0,618,945,z,254,132,24)
        hub('End',1,943,963,z,254,104,16)
        hub('End',0,960,974,z,254,83,16)
        hub('End',3,972,985,z,254,58,12)
        hub('Input',8,983,991,z,254,38,12)
        hub('Input',1,988,998,z,254,21,8)
        for i in range(6 if z<0 else 0):
            a=i*pi/3
            hub('Bolt',1,973,980,z+69*cos(a),254+69*sin(a),8,6)
    for z in (-655,60,775):
        hub('Guide',0,657,944,z,337,49,16)
        hub('Guide',1,943,959,z,337,24,10)
    # Thin, separated track guards give the lower run a mechanical silhouette.
    side('Guard',0,599,976,[(-1082,474),(-993,441),(960,441),(1110,466),(990,504),(-866,504)])
    side('Lip',1,966,990,[(-1006,460),(-943,444),(935,444),(997,462)])
    side('Front',0,608,969,[(852,446),(1146,439),(1424,454),(1306,494),(975,519)])
    side('Rear',0,615,970,[(-1264,457),(-933,435),(-783,493),(-1080,540)])
    for (n,c),groups in pieces.items():
        tri=np.vstack(groups)
        for sign in (1,-1):
            t=tri[:,::sign]*[sign,1,1]
            normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
            length=np.linalg.norm(normal,axis=1)
            assert length.min()>.001,(n,length.min())
            nr=np.repeat(normal/length[:,None],3,axis=0)
            yield ('Port' if sign>0 else 'Starboard')+n,bones.index('chest'),c,t.reshape(-1,3),nr,np.arange(t.size//3).reshape(-1,3),True

@lru_cache(None)
def model(key):
    parts=deck('B')
    if key=='B':return parts
    assert key=='Track'
    fixed=[q for q in parts if not any(k in bones[q[1]] for k in ('Leg','Foot'))]
    return fixed+list(hardware())
