"""4060 r11c. Probe the travel until a real tread or feed roller meets a plate."""
import sys,json
from pathlib import Path
import numpy as np

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dock_read import Dock,CORE
from closed import compare
from measure import query,gpu
from route import write_once


def probe(d,owners,n,side):
    leaf=n=='Ramp__Leaf'
    core=d.tri[CORE]
    if leaf:
        first,last=151,265
        # Only the dark 18 x 3 mm strip. Compression direction perpendicular to ramp.
        t=d.tri[n]
        t=t[(t[:,:,1].max(1)<-59.49)&((t[:,:,0]*side).min(1)>116.99)&
            (np.abs(t[:,:,0]*side-126).max(1)>8.99)]
        assert len(t)==12,len(t)
        direction=-d.R[n][first,:,1]
    else:
        first,last=0,151
        # Include the tip fork and rod. The returned face identifies the first part to touch.
        t=d.tri[n]
        direction=np.array([0.,0.,1.])
    assert abs(d.R[n][first:last+1]-d.R[n][first]).max()<1.e-6
    assert abs(d.R[CORE][:,0]-[-1,0,0]).max()<1.e-6 and abs(d.xyz[:,0]).max()<1.e-6
    stroke=1. if leaf else 2.
    # All hit candidates must enter the swept X band. Use a bounded probe, and
    # retain only ball triangles whose maximum radius can reach that band.
    p=d.relative(n)[:301]
    distance=query(t,np.stack([p[:-1],p[1:]],1))
    minimum=float(distance[first:last].min())
    assert np.ptp(d.p[n][:,0])<.0001
    world_x=(t@d.R[n][first].T)[:,:,0]+d.p[n][first,0]
    index=np.flatnonzero((core[:,:,0].max(1)>=-world_x.max()-.01)&
                         (core[:,:,0].min(1)<=-world_x.min()+.01)&
                         (np.linalg.norm(core,axis=2).max(1)>=minimum-stroke-.01))
    rows=[]
    for j in range(first,last+1):
        body=core[index]@d.R[CORE][j].T
        pad=t@d.R[n][j].T+(d.p[n][j]-d.xyz[j])
        hit=gpu.crossing({n:pad},{CORE:body},np.zeros(3),direction*stroke)
        if not hit['pairs']:
            rows.append([j,None,None,None])
            continue
        event=hit['events'][0]
        a,b=event['face']
        rows.append([j,event['first']*stroke,str(owners[index[b]]),a])
    valid=[row for row in rows if row[1] is not None]
    lo=min(valid,key=lambda row:row[1],default=None)
    hi=max(valid,key=lambda row:row[1],default=None)
    print(n,side,lo,hi,rows[-1],len(rows)-len(valid),flush=True)
    return dict(direction=direction.tolist(),minimum_chord=minimum,first_key=first,last_key=last,
                shortest=lo,longest=hi,missing=len(rows)-len(valid),contacts=rows)


def verify(d):
    assert d.sha.startswith('95f46e76')
    _,labels,_=compare(d)
    result={}
    for side in [-1,1]:
        for n in ['Ramp__Leaf',f'Feed__{side}_3']:
            name=f'rail_{side}' if n=='Ramp__Leaf' else n
            result[name]=probe(d,labels,n,side)
            if n!='Ramp__Leaf':
                q=d.relative(n)[:301]
                result[name]['feed_minimum_all_segments']=float(query(d.tri[n],np.stack([q[:-1],q[1:]],1)).min())
    return result


if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    root=sys.argv[sys.argv.index('--')+1]
    d=Dock(Path(root)/'4060'/'dock.glb')
    out=dict(sha=d.sha,device=gpu.dev,tests=verify(d))
    assert all(not r['missing'] for r in out['tests'].values())
    write_once('4060-'+d.sha[:8]+'-stroke.json',(json.dumps(out,indent=2,allow_nan=False)+'\n').encode())
