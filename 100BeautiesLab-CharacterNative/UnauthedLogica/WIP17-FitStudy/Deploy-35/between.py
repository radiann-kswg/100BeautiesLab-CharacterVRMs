"""py -3.12 -B between.py  書き出した VRM を読み直し、コマの間(1/8 刻み)の床と、一緒に動く部品どうしのずれを、採用版と比べる → between.json
再生と同じく、親から見た位置は直線、向きは球面で補う。一緒に動く部品は、その VRM の整数コマで互いの位置と向きが変わらない骨の組(0.02mm・5e-5)。"""
import sys,json,numpy as np
from pathlib import Path
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation as Q
here=Path(__file__).resolve().parent; sys.path.insert(0,str(here.parent/'CoreCheck-Claude')); from core import Vrm,vrm
NEW={**{n:here for n in ('82','93','280')},**{n:here.parent/'Detail-6' for n in ('00','07','14','20','112','225')}}; U=np.arange(8)/8
def world(m):
    """骨ごとの姿勢。形は (88 キー, 8 刻み, 4, 4)。最後のキーの刻みは使わない"""
    memo={}
    def key(i,p,d):
        if (i,p) not in m.anim or len(m.anim[i,p][1])==1: return np.tile(np.array(m.anim[i,p][1][0] if (i,p) in m.anim else m.nodes[i].get(p,d),float),(89,1))
        y=m.anim[i,p][1].astype(float); assert len(y)==205; return y[:89]
    def w(i):
        if i not in memo:
            t,q=key(i,'translation',[0,0,0]),Q.from_quat(key(i,'rotation',[0,0,0,1])); a,b=q[:-1],q[1:]; v=(a.inv()*b).as_rotvec(); M=np.tile(np.eye(4),(88,8,1,1))
            for k,u in enumerate(U): M[:,k,:3,:3]=(a*Q.from_rotvec(v*u)).as_matrix(); M[:,k,:3,3]=t[:-1]*(1-u)+t[1:]*u
            memo[i]=w(m.parent[i])@M if i in m.parent else M
        return memo[i]
    return w
def measure(path):
    m=Vrm(path); w=world(m); low=np.inf; at=None; B=sorted({p['bone'] for p in m.parts}); W=np.array([w(i) for i in B])
    for b in B:
        v=np.vstack([p['v']@p['ibm'][:3,:3].T+p['ibm'][:3,3] for p in m.parts if p['bone']==b]); v=v[ConvexHull(v,qhull_options='QJ').vertices]*1000; M=w(b)
        y=(M[...,1,:3]@v.T).min(-1)+M[...,1,3]*1000; y[87,1:]=np.inf
        if y.min()<low: low=float(y.min()); k=np.unravel_index(y.argmin(),y.shape); at=[m.nodes[b]['name'],float(1+k[0]+k[1]/8)]
    drift=0.; who=None; left=list(range(len(B)))
    while left:
        r=left.pop(0); rel=np.linalg.inv(W[r])@W[left]; d=np.abs(rel[:,:,:1]-rel[:,:1,:1])[:,:,0]; g=[j for j,x in zip(left,d) if x[:,:3,:3].max()<5e-5 and x[:,:3,3].max()<2e-5]   # m
        for j in g:
            e=np.linalg.inv(W[r,:87])@W[j,:87]; e=np.linalg.norm(e[...,:3,3]-e[:,:1,:3,3],axis=-1)*1000
            if e.max()>drift: drift=float(e.max()); k=np.unravel_index(e.argmax(),e.shape); who=[m.nodes[B[r]]['name'],m.nodes[B[j]]['name'],float(1+k[0]+k[1]/8)]
        left=[j for j in left if j not in g]
    return dict(sha=m.sha[:12],floor_min_mm=round(low,4),floor_at=at,drift_max_mm=round(drift,4),drift_at=who)
if __name__=='__main__':
    out={}
    for n in sys.argv[1:] or NEW:
        f=f'7274IS{n}/7274IS{n}-WIP.vrm'; out[n]=dict(before=measure(vrm/'7274Automatons/Normal'/f),after=measure(NEW[n]/'Models'/f)); print(n,out[n],flush=True)
    if not sys.argv[1:]: (here/'between.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf8')
    assert all(x['after']['floor_min_mm']>-.001 and x['after']['drift_max_mm']<.01 for x in out.values())
