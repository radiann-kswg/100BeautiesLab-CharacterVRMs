"""Rigid, keyed nested tubes, co-axial motion. No shape keys or scales."""
from rig import *
from link import count
from collections import defaultdict

def revolved(sides,sections,loop=False):
    angles=np.arange(sides)*2*np.pi/sides
    ring=np.c_[np.cos(angles),np.sin(angles),np.zeros(sides)]
    pts=[]
    prev=[]
    groups=defaultdict(list)
    for z,r,mat in sections:
        if r:
            order=list(range(len(pts),len(pts)+sides))
            pts.extend(ring*r+[0,0,z])
        else:
            order=[len(pts)]*sides
            pts.append([0,0,z])
        if not prev:
            first=order
        if prev:
            for j in range(sides):
                if prev[j-1]!=prev[j]:
                    groups[mat].append((prev[j-1],prev[j],order[j]))
                if order[j-1]!=order[j]:
                    groups[mat].append((prev[j-1],order[j],order[j-1]))
        prev=order
    v=np.array(pts,float)
    if loop:
        assert np.array_equal(v[prev],v[first])
        v=v[:-sides]
        for key,f in groups.items():groups[key]=np.asarray(f)%len(v)
    f=np.vstack(list(groups.values()))
    a,b,c=v[f].transpose(1,0,2)
    assert (norm(np.cross(b-a,c-a))>1.e-8).all()
    assert np.sum(a*np.cross(b,c))>0
    return v,groups

def orient(z):
    # Parallel transport the keyway about the changing shaft direction.
    x=np.zeros_like(z)
    previous=np.eye(3)[np.argmin(abs(z[0]))]
    for i,a in enumerate(z):
        x[i]=unit(previous-a*(previous@a))
        previous=x[i]
    return np.stack((x,np.cross(z,x),z),axis=2)

def stages(a,b,r,sides=6):
    d=norm(b-a)
    z=unit(b-a)
    rotate=orient(z)
    n=count(d,r)
    assert 2<=n<=35,(d.min(),d.max(),n)
    length=d.min()-6*r-.5
    stroke=(d-6*r-length)/(n-1)
    assert stroke.min()>0 and stroke.max()<=length*.831
    # The nose of each seat pivots on the actual triangle centroid.
    nose=[(0,0,3),(2.40*r,.76*r,3),(2.70*r,.87*r,5),(2.94*r,.87*r,6),
          (3*r,.83*r,5),(3*r,0,3)]
    yield "SocketA",a,rotate,revolved(8,nose)
    yield "SocketB",b,rotate*np.array([1,-1,-1]),revolved(8,nose)
    pitch=.49*r/(n-1)
    for j in range(n):
        offset=3*r+stroke*j
        outer=.82*r-j*pitch
        inner=outer-.73*pitch
        metal=[3,2,3,5][j%4]
        if j==n-1:
            form=revolved(sides,[(0,0,3),(0,outer,5),(length,outer,5),(length,0,5)])
        else:
            form=revolved(sides,[(0,outer,3),(length,outer,metal),(length,inner,5),
                                  (0,inner,4),(0,outer,3)],True)
        yield "Slide%02d"%j,a+z*offset[:,None],rotate,form


def hinge(p):
    a,e,b=p[:,0],p[:,1],p[:,2]
    raw=np.cross(a-e,b-e)
    good=np.where(norm(raw)>1e-4)[0]
    y=unit(raw[good[0]])
    out=[]
    for z,t in zip(unit(a-e),raw):
        if norm(t)<1.e-4:
            t=y-(z@y)*z
        y=unit(t) if t@y>=0 else -unit(t)
        out.append(y)
    return np.array(out)

def journal(r,side):
    # Half of a fork bearing, in the XZ plane. Local +Z points away
    # from the knee. The halves meet at the ends of a gold axle.
    lower,upper=.055,.54
    outline=np.array([[-.44,1.7],[-.69,.18],[-.69,-.25],[-.46,-.59],
                      [0,-.73],[.46,-.59],[.69,-.25],[.69,.18],[.44,1.7]])
    pts=[]
    fs=defaultdict(list)
    def add(x,y,z):
        pts.append([x,y*side,z])
        return len(pts)-1
    def face(mat,a,b,c,d=None):
        fs[mat].append((a,b,c))
        if d is not None:fs[mat].append((a,c,d))
    n=len(outline)
    for y in [lower,upper]:
        for x,z in outline:add(x,y,z)
    for j in range(1,n-1):
        face(3,0,j,j+1)
        face(6,n,n+j+1,n+j)
    for j in range(n-1):
        face(5 if j in (2,3,4,5) else 3,j,j+n,j+n+1,j+1)
    # Neck of the fork transitions into a square shoulder on the rail.
    rim=[0,n,2*n-1,n-1]
    for z,size,mat in [(2.69,.59,3),(2.86,.59,5),(3.,.55,3)]:
        new=[add(x,y,z) for x,y in [(-size,-size),(-size,size),(size,size),(size,-size)]]
        for j in range(4):
            face(mat,rim[j-1],new[j-1],new[j],rim[j])
        rim=new
    face(3,*rim[::-1])
    v=np.asarray(pts)*r
    for key,f in fs.items():
        fs[key]=np.asarray(f)[:,::side]
    f=np.vstack(list(fs.values()))
    a,b,c=v[f].transpose(1,0,2)
    pairs=f.ravel()*len(v)+np.roll(f,-1,1).ravel()
    rev=(pairs%len(v))*len(v)+pairs//len(v)
    assert np.array_equal(np.sort(pairs),np.sort(rev))
    assert (norm(np.cross(b-a,c-a))>1.e-8).all() and np.sum(a*np.cross(b,c))>0
    return v,fs

def components(p,r,sides):
    if p.shape[1]==2:
        for n,a,q,form in stages(p[:,0],p[:,1],r,sides):
            yield "0__"+n,a,q,form
        return
    y=hinge(p)
    e=p[:,1]
    for j in range(2):
        a=p[:,2*j]
        z=unit(a-e)
        rot=np.stack((np.cross(y,z),y,z),axis=2)
        for name,pos,q,form in stages(e,a,r,sides):
            if name=="SocketA":
                form=journal(r,1 if j==0 else -1)
            yield str(j)+"__"+name,pos,rot if name!="SocketB" else rot*[1,-1,-1],form
    axle=revolved(10,[(-.055*r,0,3),(-.055*r,.37*r,5),(.055*r,.37*r,5),(.055*r,0,3)])
    yield "Pin",e,rot[:, :, [2,0,1]],axle
