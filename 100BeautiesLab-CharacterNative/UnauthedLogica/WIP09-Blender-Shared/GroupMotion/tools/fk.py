import pickle,numpy as np,trimesh,collections
from scipy.spatial.transform import Rotation as Ro
class Rig:
    def __init__(s,p):
        d=pickle.load(open(p,'rb'));s.__dict__.update(d);s.Ai=np.linalg.inv(s.A)
        s.resti={n:np.linalg.inv(b['rest']) for n,b in s.bones.items()}
        s.loc={n:b['loc'].copy() for n,b in s.bones.items()}
        s.bm=collections.defaultdict(list)
        for n,(bn,v,t) in s.meshes.items(): s.bm[bn].append((n,v,t))
        s.cm=trimesh.collision.CollisionManager();s.objs=[]
        for bn,l in s.bm.items():
            V=[];T=[];k=0
            for n,v,t in l: V.append(v);T.append(t+k);k+=len(v)
            s.cm.add_object(bn,trimesh.Trimesh(np.vstack(V),np.vstack(T),process=False));s.objs.append(bn)
        s.S=np.diag([1000,1000,1000,1.]);s.Si=np.diag([.001,.001,.001,1.])
    def local(s,n,f):
        b=s.bones[n];M=np.eye(4)
        if b['rot'] is not None:
            r=b['rot'][f-1]
            M[:3,:3]=Ro.from_quat([r[1],r[2],r[3],r[0]]).as_matrix() if r.shape[0]==4 else Ro.from_euler(b['mode'].lower()[::1],r).as_matrix()
        M[:3,:3]=M[:3,:3]*b['scl'][f-1];M[:3,3]=s.loc[n][f-1];return M
    def pose(s,f):
        P={}
        for n in s.order:
            b=s.bones[n];L=s.local(n,f)
            P[n]=b['rest']@L if b['parent'] is None else P[b['parent']]@s.resti[b['parent']]@b['rest']@L
        return P
    def xf(s,f):
        P=s.pose(f);return {bn:s.S@s.A@P[bn]@s.resti[bn]@s.Ai@s.Si for bn in s.objs}
    def clash(s,f,th=1.0):
        X=s.xf(f)
        for bn in s.objs: s.cm.set_transform(bn,X[bn])
        hit,data=s.cm.in_collision_internal(return_data=True);dep=collections.defaultdict(float)
        for c in data:
            k=tuple(sorted(c.names));dep[k]=max(dep[k],c.depth)
        return {k:d for k,d in dep.items() if d>=th}
if __name__=='__main__':
    import time;R=Rig('bl/work/rig.pkl')
    for f,v in R.val.items():
        P=R.pose(f);print('f',f,'FK err',max(np.abs(P[n]-v[n]).max() for n in v))
    t=time.time();c={f:R.clash(f) for f in range(1,89,3)};print('time/frame',(time.time()-t)/30)
    print({f:len(x) for f,x in c.items()},'total',sum(len(x) for x in c.values()))
