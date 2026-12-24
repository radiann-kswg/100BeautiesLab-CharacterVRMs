# triangle-soup helpers: clip away a convex region, rigid transforms, joints
import numpy as np,trimesh
from scipy.spatial.transform import Rotation as Ro
def T(v): M=np.eye(4);M[:3,3]=v;return M
def rot(P,ax,deg): M=np.eye(4);M[:3,:3]=Ro.from_rotvec(np.radians(deg)*np.array(ax,float)).as_matrix();return T(P)@M@T(-np.array(P,float))
def ap(M,p): return np.asarray(p,float)@M[:3,:3].T+M[:3,3]
def ss(x): x=np.clip(x,0,1);return x*x*x*(x*(6*x-15)+10)
def pr(a,b,f): return float(ss((f-a)/(b-a)))
MX=np.diag([-1.,1,1,1])
def split(tri,n,d):
    """tri (k,3,3): -> (part with n.x<=d, part with n.x>=d)"""
    s=tri@n-d;ins=(s<=1e-9).all(1);out=(s>=-1e-9).all(1)&~ins;A=[tri[ins]];B=[tri[out]];mx=np.where(~ins&~out)[0]
    a,b=[],[]
    for i in mx:
        t,q=tri[i],s[i];P,N=[],[]
        for j in range(3):
            p0,p1,s0,s1=t[j],t[(j+1)%3],q[j],q[(j+1)%3]
            if s0<=0: P.append(p0)
            if s0>=0: N.append(p0)
            if s0*s1<0: m=p0+(p1-p0)*s0/(s0-s1);P.append(m);N.append(m)
        a+=[(P[0],P[k],P[k+1]) for k in range(1,len(P)-1)];b+=[(N[0],N[k],N[k+1]) for k in range(1,len(N)-1)]
    if a: A.append(np.array(a))
    if b: B.append(np.array(b))
    return np.vstack(A),np.vstack(B)
def cut(tri,planes):
    """remove the region where every n.x<=d;  returns (kept, removed)"""
    keep=[]
    for n,d in planes: tri,o=split(tri,np.array(n,float),float(d));keep.append(o)
    return np.vstack(keep+[np.zeros((0,3,3))]),tri
def box(lo,hi): return [((-1,0,0),-lo[0]),((1,0,0),hi[0]),((0,-1,0),-lo[1]),((0,1,0),hi[1]),((0,0,-1),-lo[2]),((0,0,1),hi[2])]
def sbox(sg,lo,hi): return box((min(sg*lo[0],sg*hi[0]),lo[1],lo[2]),(max(sg*lo[0],sg*hi[0]),hi[1],hi[2]))
def soup(v,t): return np.asarray(v,float)[np.asarray(t)]
def unsoup(tri):
    if not len(tri): return np.zeros((0,3)),np.zeros((0,3),int)
    a=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1);tri=tri[a>1e-6];v,i=np.unique(np.round(tri.reshape(-1,3),4),axis=0,return_inverse=True);f=i.reshape(-1,3);f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])];return v,f
def cy(a,b,r,n=16): return trimesh.creation.cylinder(radius=r,segment=np.array([a,b],float),sections=n)
def bx(lo,hi): lo,hi=np.minimum(lo,hi),np.maximum(lo,hi);return trimesh.creation.box(np.array(hi,float)-lo).apply_translation((np.array(lo,float)+hi)/2)
# closed solids (manifold3d)
import manifold3d as m3
def mf(tm): return m3.Manifold(m3.Mesh(np.asarray(tm.vertices,np.float32),np.asarray(tm.faces,np.uint32)))
def mt(m): q=m.to_mesh();return np.asarray(q.vert_properties[:,:3],float),np.asarray(q.tri_verts,int)
def poly(planes,R=2000.):
    m=m3.Manifold.cube((2*R,2*R,2*R),True)
    for n,d in planes: n=np.array(n,float);l=np.linalg.norm(n);m=m.trim_by_plane(tuple(-n/l),float(-d/l))
    return m
def hullm(P):
    try: return mf(trimesh.convex.convex_hull(np.asarray(P)))
    except Exception: return m3.Manifold.hull_points(np.asarray(P,np.float64))
def section(t,z):
    """points of a triangle soup on the plane z"""
    a,_=split(np.asarray(t),np.array([0,0,1.]),float(z));q=a.reshape(-1,3);return q[np.abs(q[:,2]-z)<1e-6]
def shrink(m,P,c,t):
    c=np.array(c,float);e=np.abs(np.asarray(P)-c).max(0);k=1-t/e;return m.translate(tuple(-c)).scale(tuple(k)).translate(tuple(c))
def prism(P2,off,zlo,zhi):
    """planes of a vertical prism over the convex hull of 2D points, grown by off"""
    from scipy.spatial import ConvexHull
    eq=np.unique(np.round(ConvexHull(np.asarray(P2)).equations,4),axis=0);out=[]
    for a,b,c in eq:
        if not any(a*q[0][0]+b*q[0][1]>.9995 for q in out): out.append(((a,b,0.),-c+off))
    return out+[((0,0,-1),-zlo),((0,0,1),zhi)]

def prismy(P,off,ylo,yhi):
    """planes of a prism along y over the outline (x,z) of the points, grown by off"""
    return [((n[0],0.,n[1]),d) for n,d in prism(np.asarray(P)[:,[0,2]],off,0,1)[:-2]]+[((0,-1,0),-ylo),((0,1,0),yhi)]
