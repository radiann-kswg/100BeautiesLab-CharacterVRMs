# Which hinge lets the leg (hip drive + axle) fold instead of slide?  The F1 pose of the leg follows from the fold angle alone
# (the axle must sit on the wheel centre in both forms); scan the angle and see what the folded leg hits at F1.
import sys,numpy as np,pickle,trimesh,collections
sys.path.insert(0,'bl');from fk import Rig
from scipy.spatial.transform import Rotation as Ro
R=Rig('bl/grp/out13/rig181.pkl');X1=R.xf(1);X88=R.xf(88)
def T(v): M=np.eye(4);M[:3,3]=v;return M
def rotx(P,a): M=np.eye(4);M[:3,:3]=Ro.from_rotvec([a,0,0]).as_matrix();return T(P)@M@T(-np.array(P))
def V(b,X): v=np.vstack([v for _,v,_ in R.bm[b]]);return (np.c_[v,np.ones(len(v))]@X.T)[:,:3]
lab=lambda b:R.bm[b][0][0].replace('V2_','').replace('LTI_','')
LEG={'L':('Guide020','Guide019','Guide018'),'R':('Guide017','Guide016','Guide015')}
w=V('Guide018',np.eye(4));c88=(w.min(0)+w.max(0))/2;c88[0]=0
def f1pose(side,ang,s=0.0):
    h,a,wh=LEG[side];tw=X1[wh][:3,3];Xh=T([X1[h][0,3],tw[1],tw[2]])@rotx(c88,ang)
    d=(X88[a][:3,3]-X1[a][:3,3])-(X88[h][:3,3]-X1[h][:3,3]);u=d/np.linalg.norm(d);return Xh,Xh@T(-s*u)
def clash1(ang,s=0.0):
    X=dict(X1)
    for side in 'LR':
        h,a,wh=LEG[side];X[h],X[a]=f1pose(side,ang,s)
    for b in R.objs: R.cm.set_transform(b,X[b])
    hit,data=R.cm.in_collision_internal(return_data=True);dep=collections.defaultdict(float)
    for c in data:
        k=tuple(sorted(c.names));dep[k]=max(dep[k],c.depth)
    legs=sum(LEG.values(),());dep={k:v for k,v in dep.items() if v>=1 and (k[0] in legs or k[1] in legs)}
    rad=max(np.linalg.norm(V(b,X[b])-[0,0,175],axis=1).max() for b in ('Guide020','Guide019'))
    return dep,rad
if __name__=='__main__':
    for s in (0.0,31.0):
        for deg in (0,60,90,120,150,165,180,-165,-150,-120,-90,-60):
            dep,rad=clash1(np.radians(deg),s);top=sorted(dep.items(),key=lambda kv:-kv[1])[:5]
            print('strut %2.0f angle %4d  pairs %2d depth %4.0f  radius %.0f  %s'%(s,deg,len(dep),sum(dep.values()),rad,[(lab(k[0])[:12],lab(k[1])[:12],round(v)) for k,v in top]),flush=True)
    # pivot in each candidate parent's frame for the flip
    for p in ('Guide021','Guide022','Guide011','Guide005'):
        for deg in (180,120,-120,90,-90):
            a=np.radians(deg);h,ax,wh=LEG['L'];ep=X1[p][:3,3];aa=np.array([0,X1[wh][1,3],X1[wh][2,3]])
            M=Ro.from_rotvec([a,0,0]).as_matrix()[1:,1:]-np.eye(2);P=c88[1:]+np.linalg.solve(M,(ep-aa)[1:])
            bb=V(p,np.eye(4));hb=V(h,np.eye(4));print(lab(p),deg,'pivot y,z',P.round(0),'parent box y',bb[:,1].min().round(0),bb[:,1].max().round(0),'z',bb[:,2].min().round(0),bb[:,2].max().round(0),'| hip box y',hb[:,1].min().round(0),hb[:,1].max().round(0),'z',hb[:,2].min().round(0),hb[:,2].max().round(0),'arm %.0f'%np.linalg.norm(P-c88[1:]))
