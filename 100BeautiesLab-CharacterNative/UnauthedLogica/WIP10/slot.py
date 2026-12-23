"""Cut receiving slits in the less visible side of crossing skins, in bind space.
No boolean, visibility animation or mesh replacement at run time.
"""
from pathlib import Path
import sys, json
sys.path.insert(0,str(Path(__file__).parent/'_lib'))
import numpy as np, shapely as sh
def norm(a):return np.linalg.norm(a,axis=-1)
def unit(a):return a/np.maximum(norm(a)[:,None],1e-24)
def area(t):return norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])).sum()/2
def main(path):
    packed=np.load(path/'stock.npz')
    hits=packed['hits'].astype('i')
    tri=packed['triangles']
    ii,slots=np.unique(hits[:,0],return_inverse=True)
    T=tri[ii]
    P=T[:,0]
    U=unit(T[:,1]-P)
    W=unit(np.cross(U,T[:,2]-P))
    V=np.cross(W,U)
    B=np.stack([U,V,W],axis=2)
    polys=sh.polygons(((T-P[:,None,:])@B)[:,:,:2])
    Q=(tri[hits[:,1]]-P[slots,None,:])@B[slots]
    A=Q[:,:,2]
    # Segment of other facet on this plane. Increase the cut only by the
    # prescribed kerf. Parallel faces use their 2-D overlap.
    scale=.065
    S=np.roll(Q,1,axis=1)
    den=A-S[:,:,2]
    u=A/np.where(abs(den)>1.e-12,den,1.e-12)
    valid=(u>=-1.e-6)&(u<=1.000001)&(abs(den)>1.e-12)
    xy=Q[:,:,:2]+(S[:,:,:2]-Q[:,:,:2])*u[:,:,None]
    best=np.argmax(np.where(valid&np.roll(valid,1,axis=1),norm(xy-np.roll(xy,1,axis=1)),-1),axis=1)
    I=np.arange(len(hits))
    lines=sh.linestrings(np.stack([xy[I,best],xy[I,best-1]],axis=1))
    parallel=(abs(A).max(axis=1)<1.e-5)
    lines[parallel]=sh.polygons(Q[parallel,:,:2])
    corner=(valid.sum(1)<2)&~parallel
    lines[corner]=sh.points(Q[I[corner],abs(A[corner]).argmin(1),:2])
    mask=sh.buffer(lines,scale,quad_segs=1)
    order=np.argsort(slots)
    mask=sh.geometrycollections(mask[order],indices=slots[order])
    cut=sh.difference(polys,sh.buffer(mask,0))
    chunks,m=sh.get_parts(cut,return_index=True)
    small,j=sh.get_parts(sh.constrained_delaunay_triangles(chunks),return_index=True)
    loc=m[j]
    xy=sh.get_coordinates(small).reshape(-1,4,2)[:,:3]
    arr=xy@B[loc,:,:2].transpose(0,2,1)+P[loc,None,:]
    c=np.cross(arr[:,1]-arr[:,0],arr[:,2]-arr[:,0])
    flip=(c*W[loc]).sum(1)<0
    arr[flip]=arr[flip,::-1]
    tags=packed['labels']
    offsets=packed['offsets']
    keep=np.ones(len(tri),bool)
    keep[ii]=False
    allT=np.vstack([tri[keep],arr]);labels=np.hstack([tags[keep],tags[ii[loc]]])
    out={}
    for i,name in enumerate(packed['names']):
        s=allT[labels==i]-offsets[i]
        if len(s):out[str(name)]=s
    np.savez(path/'panels.npz',**out)
    tri=tri[tags>=0]
    allT=allT[labels>=0]
    stat=dict(intersections=len(hits),skin_before_mm2=area(tri),skin_after_mm2=area(allT),kerf_mm=2*scale,retained_pct=100*area(allT)/area(tri))
    print(stat,flush=True)
    (path/'machining.json').write_text(json.dumps(stat,indent=2)+'\n')
main(Path(sys.argv[1]))

