"""Read the issued VRM, check the donor motion and test the new lights against unrelated moving parts."""
import bpy, sys, json, numpy as np
from mathutils.bvhtree import BVHTree
from pathlib import Path
U=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path.insert(0,str(U/'WIP13'))
from capture import Capture
path=Path(sys.argv[sys.argv.index('--')+1]).resolve()
base=Capture(U/'WIP16/series16/7274IS182')
c=Capture(path)
new=[k for k in c.bind if k.startswith('382 ')]
assert len(new)==8 and len([k for k in c.bind if k.startswith('Cbus ')])==9
def positions(k,D):
    m=D[c.bind[k]]
    return c.V[k]@m[:3,:3].T+m[:3,3]
def bvh(k,T):
    return BVHTree.FromPolygons(T.tolist(),c.F[k],all_triangles=True)
def bx(v):return v.min(0),v.max(0)
def overlaps(a,b):return (a[0]<=b[1]).all() and (b[0]<=a[1]).all()
groups={}
for k,j in c.bind.items():groups.setdefault(j,[]).append(k)
bnds={}
for k,V in c.V.items():
    lo,hi=bx(V); bnds[k]=np.array(np.meshgrid(*zip(lo,hi))).reshape(3,-1).T
verts={j:np.concatenate([c.V[k] for k in ks]) for j,ks in groups.items()}
hits={};bottom=[];radius=[];step=0.;delta=0.;seats=set()
origin=np.array([0,.1747,0])
for i in range(817):
    D=c.mats(i*.25)
    if i%4==0:
        expected={base.nodes[j]['name']:v for j,v in base.mats(i*.25).items()}
        shifts=np.stack([v-expected[c.nodes[j]['name']] for j,v in D.items()])
        dy=shifts[:,1,3].mean()
        assert -.000001<dy<.000100 and (17<=min(1+i/4,205-i/4)<=42 or abs(dy)<1e-6)
        shifts[:,1,3]-=dy
        delta=max(delta,np.abs(shifts).max())
    bottom.append(min((V@D[j][1,:3]).min()+D[j][1,3] for j,V in verts.items())*1000)
    if i in (0,348,816):
        cloud=np.concatenate([positions(k,D) for k in c.bind])
        if i==348:height=np.ptp(cloud[:,1])*1000
        else:radius.append(np.linalg.norm(cloud-origin,axis=1).max()*1000)
        if i==0:start=cloud
        if i==816:step=np.linalg.norm(cloud-start,axis=1).max()*1000
    boxes={k:bx(positions(k,D)) for k in new}
    allbox=(np.min([v[0] for v in boxes.values()],0),np.max([v[1] for v in boxes.values()],0))
    trees={}
    for k,j in c.bind.items():
        if k in new:continue
        m=D[j];box=bx(bnds[k]@m[:3,:3].T+m[:3,3])
        if not overlaps(allbox,box):continue
        for p,q in boxes.items():
            if not overlaps(box,q):continue
            if j==c.bind[p] and i!=0:continue
            for key in (p,k):
                if key not in trees:trees[key]=bvh(key,positions(key,D))
            if not trees[p].overlap(trees[k]):continue
            if j==c.bind[p]:seats.add((p,k));continue
            r=hits.setdefault(p+' / '+k,[1+i*.25,0,0]);r[1]=1+i*.25;r[2]+=1
result=dict(source=c.source,parts=len(c.bind),samples=817,height_mm=float(height),floor_min_mm=float(min(bottom)),floor_min_frame=1+bottom.index(min(bottom))*.25,core_radius_mm=radius,return_mm=float(step),max_pose_delta_after_lift=float(delta),seat_contacts=sorted(seats),light_vs_other_bones=hits)
print(json.dumps(result),flush=True)
assert abs(height-520)<.01 and max(radius)<=175 and min(bottom)>-.001 and step<.001 and delta<.000001 and not hits
with (path/'check.json').open('x') as f:json.dump(result,f,indent=2)
