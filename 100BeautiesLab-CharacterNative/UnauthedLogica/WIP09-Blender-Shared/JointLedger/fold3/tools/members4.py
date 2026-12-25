# how deep do the added members meet other bodies than the two they join?
import sys,numpy as np,trimesh,collections
sys.path.insert(0,'bl');from fk import Rig
R=Rig('bl/jnt/out/rig-fold4.pkl');mem=('Rail','Shoe','Pin','Link');FS=list(range(1,89,3))+[88]
cm=trimesh.collision.CollisionManager();lab={}
for b in R.objs:
    V=[(v,np.asarray(t)) for n,v,t in R.bm[b] if n.split(' ')[0] not in mem]
    if V: k=np.cumsum([0]+[len(v) for v,_ in V][:-1]);cm.add_object(b,trimesh.Trimesh(np.vstack([v for v,_ in V]),np.vstack([t+i for (_,t),i in zip(V,k)]),process=False));lab[b]=[n for n,_,_ in R.bm[b] if n.split(' ')[0] not in mem][0]
M=[(n,b,trimesh.Trimesh(v,t,process=False)) for b in R.objs for n,v,t in R.bm[b] if n.split(' ')[0] in mem];out=collections.defaultdict(list)
def ok(n,b,o): # the two bodies of the joint
    return False
for f in FS:
    X=R.xf(f);[cm.set_transform(b,X[b]) for b in lab]
    for n,b,m in M:
        h,nm,d=cm.in_collision_single(m,X[b],return_names=True,return_data=True);dp={}
        for c in d:
            o=[z for z in c.names if z!='__external'][0]
            if o!=b: dp[o]=max(dp.get(o,0),c.depth)
        for o,v in dp.items():
            if v>=1: out[n,lab[o]].append((f,round(v,1)))
for (n,o),l in sorted(out.items(),key=lambda x:(-max(v for _,v in x[1]))): print(n,'|',o,'|',max(v for _,v in l),'frames',l[0][0],l[-1][0],len(l))
