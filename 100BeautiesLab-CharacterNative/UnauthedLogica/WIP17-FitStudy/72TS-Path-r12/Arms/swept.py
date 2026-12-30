"""Continuous clearance for the added rigid arm envelope during the indoor transfer.
At every ancestor, transport the chord in that ancestor's local coordinates
and accumulate the maximum possible deviation due to shortest-arc SLERP.
"""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from arms import *
from measure import query


def bounds(d,arm_radius):
    times=d.orig[CORE,'translation'][0].astype(float)
    # F0..266 and the return after F334. Active turning uses the separate
    # full R175 rolling bound in arms.py.
    saved=(np.arange(601)/24).astype('f').astype(float)
    parents=h.parent_of(d.g)
    names=h.names(d.g)
    root=names['Dock__Body']
    assert parents[names[CORE]]==root
    result={}
    for name,tri in d.tri.items():
        if name==CORE:continue
        chain=[]
        j=names[name]
        while j!=root:
            chain.append(d.g['nodes'][j])
            j=parents[j]
        stamps=[saved]
        for obj in chain:
            n=obj['name']
            for prop in ('translation','rotation'):
                if (n,prop) in d.orig:stamps.append(d.orig[n,prop][0].astype(float))
        t=np.unique(np.concatenate(stamps))
        use=np.flatnonzero((t[1:]<=saved[266])|(t[:-1]>=saved[334]))
        def interp(keys,x):
            return np.column_stack([np.interp(t,keys,v) for v in x.T])
        center=interp(times,d.orig[CORE,'translation'][1])*1000
        left=center[use]
        right=center[use+1]
        err=np.zeros(len(use))
        for obj in reversed(chain):
            n=obj['name']
            if (n,'translation') in d.orig:
                keys,x,kind=d.orig[n,'translation']
                assert kind=='LINEAR'
                p=interp(keys,x)*1000
            else:p=np.tile(obj.get('translation',[0,0,0]),(len(t),1))*1000
            if (n,'rotation') in d.orig:
                keys,q,kind=d.orig[n,'rotation']
                assert np.array_equal(keys,t) and kind in ('STEP','LINEAR')
                R=h.mat(q.astype(float))
            else:
                kind='LINEAR'
                R=np.broadcast_to(h.mat(obj.get('rotation',[0,0,0,1]))[0],(len(t),3,3))
            v0=left-p[use]
            v1=right-p[use+1]
            r0=R[use]
            r1=R[use+1] if kind=='LINEAR' else r0
            # For y(s)=exp(-sA) v(s), ||y''|| <= angle² max||v|| + 2 angle ||delta v||.
            angle=np.arccos(np.clip(((r0*r1).sum((1,2))-1)*.5,-1,1))
            span=np.maximum(np.linalg.norm(v0,axis=1),np.linalg.norm(v1,axis=1))
            err+=(angle**2*span+2*angle*np.linalg.norm(v1-v0,axis=1))/8.
            left=np.einsum('ti,tij->tj',v0,r0)
            right=np.einsum('ti,tij->tj',v1,r1)
        # Include final right-hand values of STEP jumps, even at the hold boundary.
        endpoints=np.array([266,600])
        v=np.einsum('tji,tj->ti',d.r[name][endpoints],d.center[endpoints]-d.p[name][endpoints])
        segments=np.vstack([np.stack([left,right],1),np.stack([v,v],1)])
        err=np.r_[err,0.,0.]
        lo=tri.min((0,1))
        hi=tri.max((0,1))
        gap=np.maximum(0,np.maximum(lo-segments.max(1),segments.min(1)-hi))
        near=np.flatnonzero(np.linalg.norm(gap,axis=1)-err<180)
        if not len(near):continue
        distance=query(tri,segments[near])-err[near]-arm_radius-.001
        j=int(np.argmin(distance))
        i=int(near[j])
        sec=t[use[i]] if i<len(use) else saved[endpoints[i-len(use)]]
        result[name]=dict(lower_mm=float(distance[j]),interval_s=float(sec),
            max_arc_correction=float(err.max()),segments=len(segments),tested=len(near))
    closest=min(result,key=lambda name:result[name]['lower_mm'])
    return dict(closest=closest,lower_mm=result[closest]['lower_mm'],parts=result)


def check(k,folder):
    d=read(k,folder/k/'dock.glb')
    audit=h.read(HERE/(k+'-'+d.sha[:8]+'.json'))
    assert audit['glb']==d.sha
    r=audit['deploy']['arm_radius']
    data=bounds(d,r)
    print(k,data['closest'],data['lower_mm'],flush=True)
    assert data['lower_mm']>0
    result=dict(sha=d.sha,gpu=gpu.dev,arm_radius=r,rounding_allowance=.001,**data)
    c.save(HERE/(k+'-'+d.sha[:8]+'-sweep.json'),json.dumps(result,indent=2,allow_nan=False)+'\n')


if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    root,*units=sys.argv[sys.argv.index('--')+1:]
    for k in units:check(k,Path(root))
