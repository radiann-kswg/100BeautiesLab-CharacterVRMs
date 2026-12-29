"""Blender background. Mesh intersections by rigid transform, millimetres."""
import bpy, numpy as np, json, sys, collections
from mathutils.bvhtree import BVHTree
from mathutils import Matrix as M, Vector as V
from pathlib import Path
home=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(home))
from style import get
def audit():
    keys,objs,vs,ts,mat,moves,worst=get()
    n=len(keys)
    centers=[];parts=[]
    for key,v,tr in zip(keys,vs,ts):
        a,b,c=v[tr].transpose((1,0,2))
        area=np.linalg.norm(np.cross(b-a,c-a),axis=1)/2
        center=np.average((a+b+c)/3,axis=0,weights=area)
        volume=abs(np.sum((a-center)*np.cross(b-center,c-center))/6)
        centers.append((v.min(0)+v.max(0))*.5)
        parts.append([key,*[round(float(x),5) for x in (*center,area.sum(),volume,*v.min(0),*v.max(0))]])
    C=np.asarray(centers)
    W=np.asarray([v.max(0) for v in vs])-C
    high=np.array([k[:3]=='284' for k in keys])
    i,j=np.triu_indices(n,1)
    diff=high[i]!=high[j]
    # Eliminate pairs that cannot meet at any key using enclosing spheres and a 150mm motion allowance.
    radius=np.linalg.norm(W,axis=1)
    targets=np.einsum('tnij,nj->tni',moves[:,:,:3,:3],C)+moves[:,:,:3,3]
    check=np.zeros(len(i),bool)
    for p in targets[::3]:
        check|=np.sum((p[i]-p[j])**2,axis=1)<(radius[i]+radius[j]+380)**2
    i,j,diff=i[check],j[check],diff[check]
    distances=collections.defaultdict(list)
    fixed={}
    E=np.eye(4)
    def kind(a,b):
        if (a,b) not in fixed:
            u=moves[:,a];v=moves[:,b]
            fixed[a,b]=bool(np.abs(u-v).max()<.003)
        return fixed[a,b]
    # Interpolate about the same part centres used by the skin.
    quats=[[M(x).to_quaternion().normalized() for x in row] for row in moves]
    all_cross=np.where(diff)[0]
    memo={}
    for k in range(0,1201,4):
        f=k//4; a=k%4*.25

        p=targets[f];R=moves[f,:,:3,:3]; A,B=i,j
        H=np.einsum('nij,nj->ni',np.abs(R),W)
        inv=np.linalg.inv(moves[f])
        meet=np.flatnonzero((H[A]+H[B]-np.abs(p[A]-p[B])).min(axis=1)>-.003)
        trees={}
        for x in meet:
            l,r=int(A[x]),int(B[x])
            if high[l]!=high[r] or kind(l,r):continue

            token=(l,r,(inv[l]@moves[f,r]).round(4).astype('f').tobytes())
            if token in memo:
                if memo[token]:distances[keys[l],keys[r],memo[token]].append(k/4)
                continue
            memo[token]=None
            for h in (l,r):
                if h not in trees:
                    pts=(vs[h]-C[h])@R[h].T+p[h]
                    trees[h]=(BVHTree.FromPolygons(pts,ts[h],all_triangles=True),pts.min(0),pts.max(0))
            b1,lo1,hi1=trees[l]; b2,lo2,hi2=trees[r]
            if not b1.overlap(b2):continue
            depth=min(np.minimum(hi1,hi2)-np.maximum(lo1,lo2))
            memo[token]='contact' if depth<.005 else 'overlap'
            distances[keys[l],keys[r],memo[token]].append(k/4)
        if k%200==0:print(f,'hit pairs',len(distances),flush=True)
    def spans(values,step):
        a=[]
        for x in values:
            if a and a[-1][-1]+step==x:a[-1][-1]=x
            else:a.append([x,x])
        return a
    hits=[[a,b,t,spans(v,1)] for (a,b,t),v in sorted(distances.items())]
    cross=[h for h in hits if h[0][:3]!=h[1][:3]]
    print('CROSS',str(cross)[:850])
    print('SELF',len(hits)-len(cross))
    report=dict(parts=parts,rigidError=worst,first=0,last=300,interUnitStep=None,internalStep=1,intersections=hits)
    (home/'audit.json').write_text(json.dumps(report,separators=(',',':'))+'\n','utf8')
if __name__=='__main__':audit()
