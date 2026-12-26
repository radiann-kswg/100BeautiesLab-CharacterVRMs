"""LD1 trial. Each bridge link has a coaxial swivel between two fixed-length leaves."""
from pathlib import Path
import sys
here=Path(__file__).resolve().parent
sys.path.extend((str(here.parent),str(here.parent/'Clearance')))
from produce import asm, reroute, belt, rod, shape, model, names, src, cache, modes, np, norm, unit, frame
import pocket
from manifold3d import Manifold
from links import folds

def couplers(parts, twin):
    # Each pin has one common axis perpendicular to the adjacent leaves. If two
    # bars line up, carry over the last axis rather than normalizing zero.
    pairs=[(s+str(a),s+str(a+1)) for s in 'LR' for a in [1,3]]+[('L5','R5')]
    for one,two in pairs:
        a,b,x,j=parts['Bridge'+one]
        c,d,y,k=parts['Bridge'+two]
        z1=unit(b-a);z2=unit(d-c)
        normal=np.cross(z1,z2)
        previous=x[0]
        for i,v in enumerate(normal):
            if norm(v)<1.e-6:
                v=previous-(previous@z1[i])*z1[i]
            previous=normal[i]=unit(v)*(1 if v@previous>=0 else -1)
        for key,start,end,axis,tag in [(one,a,b,z1,1),(two,c,d,z2,0)]:
            n=normal.copy()
            if twin and one=='L5':
                for i in range(120,len(n)):
                    n[i]=unit(n[i-1]-axis[i]*(axis[i]@n[i-1]))
            assert abs((n*axis).sum(-1)).max()<1e-5
            parts['Clevis'+key]=(start,end,n,tag)

def linkage(paths):
    bars=folds(paths)
    for mode,p in paths.items():
        rods=belt(mode,p)
        if mode=='ToTwin':
            a,b,u,_=rods['BridgeL0']
            _,d,_,_=rods['BridgeL1']
            axis=unit(d-a)
            t=np.deg2rad(np.interp(frame,[84,86,87,88,89,91],[0,12,60,62,31,0]))[:,None]
            mid=.5*(a+d)
            b=mid+np.cos(t)*(b-mid)+np.sin(t)*np.cross(axis,b-mid)
            u=unit(np.cross(axis,b-mid))
            rods['BridgeL0']=(a,b,u,0)
            rods['BridgeL1']=(b,d,u,1)
        couplers(rods,mode=='ToTwin')
        bars[mode].update(rods)
    return bars

def shaft(k,z1,z2,r1,r2,color,facets=12):
    v=[];f=[]
    for z,r in [(z1,r1),(z2,r1),(z2,r2),(z1,r2)]:
        for i in range(facets):
            t=i*2*np.pi/facets
            v.append([r*np.cos(t),r*np.sin(t),z])
    for j in range(4):
        for i in range(facets):
            a=j*facets+i;b=j*facets+(i+1)%facets
            c=(b+facets)%len(v);d=(a+facets)%len(v)
            f.extend(((a,c,b),(a,d,c)))
    shape(k,color,v,f)

def arm(k,length,j):
    if k=='FoldL2_0':
        # Fixed return at belt: broad end to skirt its upper rim before running aft.
        path=[(-1.7,0,3.6),(-29,-16.5,5.2),(-27,-15.5,121),(-1.7,0,186),(-1.7,0,length*1000-3.6)]
        part=np.array(path)
        d=np.diff(part,axis=0)
        d=unit(d)
        tangent=unit(np.vstack([d[0],d[:-1]+d[1:],d[-1]]))
        a=unit(np.cross(tangent,[0,1,0]))
        b=unit(np.cross(tangent,a))
        v=np.vstack([part+u*a+1.8*w*b for u,w in ((1,1),(-1,1),(-1,-1),(1,-1))]).reshape(4,-1,3).transpose(1,0,2).reshape(-1,3)*.001
        q=[(0,3,2,1),(16,17,18,19)]+[(i,i+d,i+d+4,i+4) for i in range(16) for d in [1 if i%4<3 else -3]]
        shape(k,'IS Graphite',v,[t for a,b,c,d in q for t in [(a,b,c),(a,c,d)]])
        for z in (0,length):rod(k,z,.0047,.00195,.0024,-.0017,'IS Brass',12)
        rod(k,length,.00175,.00075,.0064,0,'IS Black ceramic',12)
        return
    # Allow a narrower cheek at the grip and belt, with a common pivot at each elbow.
    if k in ('FoldL0_0','FoldR0_0'):
        off=-.00083
        v=[[off+x,y,z] for x in [-.00059,.00059] for y in [-.0011,.0011] for z in [.0016,length-.002]]
        q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
        shape(k,'IS Graphite',v,[t for a,b,c,d in q for t in [(a,b,c),(a,c,d)]])
        rod(k,0,.00214,.00086,.00125,off,'IS Brass',12)
        rod(k,length,.0034,.00106,.0013,off,'IS Brass',12)
        rod(k,length,.00092,.00034,.0049,0,'IS Black ceramic',12)
        return
    off=(j-.5)*.0034
    v=[[off+x,y,z] for x in [-.001,.001] for y in [-.0018,.0018] for z in [.0036,length-(.00155 if k in ('FoldL0_1','FoldL3_1','FoldR3_1') else .0036)]]
    q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    shape(k,'IS Graphite',v,[t for a,b,c,d in q for t in [(a,b,c),(a,c,d)]])
    for end in (0,length):
        if k in ('FoldL0_1','FoldL3_1','FoldR3_1') and end:
            rod(k,end,.00236,.0011,.0016,.00117,'IS Brass',12)
        else:
            rod(k,end,.0047,(.00106 if k[5]=='0' and not end else .00195),.0024,off,'IS Brass',12)
    if k in ('FoldL0_1','FoldL3_1','FoldR3_1'):rod(k,length,.00092,.00047,.004,0,'IS Black ceramic',12)
    else:rod(k,length,.00175,.00075,.0064,0,'IS Black ceramic',12)

def leaf(k,length,j):
    if k.startswith('Fold'):
        return arm(k,length,j)
    # Offset hinge cheeks converge to a narrow concentric shaft. A flanged
    # sleeve and a second cheek rotate around the longitudinal axis.
    minor=k.startswith('Clevis')
    first=k.endswith('0')
    reverse=bool(int(k[-1])%2) ^ (not minor)
    z=lambda t: length-t*.001 if reverse else t*.001
    side=1 if k[6]=='L' else -1
    offset=(j-.5)*.0046*(1 if minor else side)
    def strip(lo,hi):
        v=[]
        for t,h,w in [(lo,offset,.0027),(24,offset,.00145),(hi,0,.0012)]:
            for a,b in [(-1,-1),(-1,1),(1,1),(1,-1)]:
                v.append([h+a*.00112,b*w,z(t)])
        q=[(0,1,2,3),(8,11,10,9)]+[(i,i+4,i+4+d,i+d) for i in range(8) for d in [1 if i%4<3 else -3]]
        shape(k,'IS Graphite',v,[t if not reverse else t[::-1] for a,b,c,d in q for t in [(a,b,c),(a,c,d)]])
    strip(4.2,35)
    rod(k,z(0),.0051,.00215,.00265,offset,'IS Brass',12)
    if (minor and j==1) or (not minor and j==0):
        rod(k,z(0),.00195,.00065,.0076,0,'IS Black ceramic',12)
    low,high=sorted([z(33),z(54 if minor else 49.6)])
    shaft(k,low,high,.00135,.00055,'IS Graphite',8)
    if minor:
        low,high=sorted([z(47),z(56)])
        shaft(k,low,high,.00197,.00154,'IS Brass',8)
        shaft(k,*sorted([z(46),z(48)]),.00178,.00116,'IS Graphite',8)
    if first:
        # The belt socket and the first elbow already share one orientation.
        standard_end(k,length,offset)

def standard_end(k,length,offset):
    # At the belt, the first link pitches and rolls. The ball lies on the
    # pin centre, with the neck clear of the socket throughout both clips.
    profile(k,'IS Brass',[(3.85*np.cos(th),3.85*np.sin(th))
        for th in np.linspace(.08,np.pi-.08,13)]+[(-3.76,.12),(3.76,.12)])
    shaft(k,.0034,.011,.00096,.00028,'IS Black ceramic')
    v=[[offset*t+x,y,z] for x in [-.00105,.00105] for y in [-.00145,.00145] for t,z in [(0,.009),(0,.056)]]
    q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    shape(k,'IS Graphite',v,[t for a,b,c,d in q for t in [(a,b,c),(a,c,d)]])

def profile(key,color,points,side=None):
    vertices=[];faces=[]
    for z,r in points:
        for i in range(16):
            x=r*np.cos(i*np.pi/8);y=r*np.sin(i*np.pi/8)
            vertices.append(np.array((x,y,z) if side is None else (10*side+x,553+z,49*side-y))*.001)
    for i in range(len(vertices)):
        j=i-i%16+(i+1)%16
        k=(j+16)%len(vertices);l=(i+16)%len(vertices)
        faces.extend([(i,l,k),(i,k,j)])
    shape(key,color,vertices,faces)

def bushing():
    for name,side in [('BeltL',1),('BeltR',-1)]:
        profile(name,'IS Graphite',[(23.3,5.3),(20.8,5.3),(20.,1.7),(5.1,1.7),(4.4,3.4),
                (3.22,3.4),(2.93,2.92),(3.64,2.00),(4.03,1.02),(4.15,.48),(23.3,.48)],side)

def pocket_relief(s):
    # Two local reliefs at the turning points. Preserve the front and rear lips.
    def window(x,y,z):
        return Manifold.hull_points(np.array([(a*s,b,c*s) for a in x for b in y for c in z],dtype=float))
    return (window([92,123],[575,578],[69,92])
            +window([-1,38],[515,537],[26,94]))


def build():
    asm.out=cache/'swivel'/'755IU-LD1'
    asm.out.mkdir(parents=True,exist_ok=True)
    pocket.recess(model,pocket_relief)
    bushing()
    asm.beam=leaf
    asm.build(reroute,linkage)
    clip=model.doc['animations'][-1]
    for c in clip['channels']:
        t=c['target']
        obj=model.nodes[t['node']]
        if obj['name'] in names:
            obj[t['path']]=model.get(clip['samplers'][c['sampler']]['output'])[0].tolist()
    model.write(asm.out/src.name)
if __name__=='__main__':build()
