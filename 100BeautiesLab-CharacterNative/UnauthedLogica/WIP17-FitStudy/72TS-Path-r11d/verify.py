"""Validate the revised tread travel by sweeping each real pad into the closed ball."""
import csv,io,json,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'72TS-Path-r11'))
from dock_read import h,Dock,CORE,W
from route import rx
from measure import query,gpu
from closed import compare

LEAF='Ramp__Leaf'
TOL=.001


def check_build(base,d):
    assert base.sha.startswith('95f46e76')
    # Reuse the earlier tests only for unchanged meshes and animations.
    old=set(base.tri)
    for n in old:
        if n!=LEAF:assert np.array_equal(base.tri[n],d.tri[n]),n
        assert np.array_equal(base.R[n],d.R[n]) and np.array_equal(base.p[n],d.p[n]),n
    doc,chunk=h.unpack(d.source)
    for (n,k),(t,x,mode) in h.paths(doc,chunk).items():
        if n in (CORE,LEAF) or n.startswith('Support__'):assert mode=='LINEAR'
        assert np.array_equal(x,x[::-1])
    assert abs(d.R[LEAF][84:301]-d.R[LEAF][84]).max()<1.e-6
    assert abs(d.R[CORE][:,0]-[-1,0,0]).max()<1.e-6
    assert abs(d.xyz[:,0]).max()<.0001
    return sorted(set(d.tri)-old)


def at(x,t):
    j=int(t)
    return x[j]+(x[j+1]-x[j])*(t-j)


def study(d,n,labels,prior):
    side=int(n.split('__')[-1])
    assert d.parents[n]==LEAF
    tri=d.tri[n]
    assert len(tri)==12
    # The pad moves along leaf -Y only. Derive its unextended coordinates from the mesh.
    q=d.local[n][0]
    assert abs(d.R[n]-d.R[LEAF]).max()<1.e-6
    assert np.ptp(q[:,0])<1.e-5 and np.ptp(q[:,2])<1.e-5
    rest=tri+q[0]
    lo,hi=rest.min((0,1)),rest.max((0,1))
    assert abs(lo-[126*side-9,-62.5,11]).max()<.0001,(lo,hi)
    assert abs(hi-[126*side+9,-59.5,344]).max()<.0001
    travel=q[0,1]-q[:,1]
    u=-d.R[n][151,:,1]
    pad=rest@d.R[LEAF][151].T+d.p[LEAF][151]
    body=d.tri[CORE]
    # Transform X exactly, limit broad phase to the relevant band of the ball.
    mask=(body[:,:,0].min(1)<=-lo[0]+.01)&(body[:,:,0].max(1)>=-hi[0]-.01)
    mask&=np.linalg.norm(body,axis=2).max(1)>173.
    body,labels=body[mask],labels[mask]
    r=d.R[CORE]
    a=np.unwrap(np.arctan2(-r[:,1,2],r[:,2,2]))
    assert abs(np.diff(a)).max()<.2
    rows=[]
    for k in range(150*4,266*4+1):
        t=k/4
        j=int(t)
        # Shortest quaternion interpolation reduces to the angle about the single X axis.
        rot=rx(at(a,t)-a[j])@r[j]
        start=pad-at(d.xyz,t)
        s=float(at(travel,t))
        hit=gpu.crossing({n:start},{CORE:body@rot.T},np.zeros(3),u)
        if hit['pairs']:
            event=hit['events'][0]
            contact=event['first']
            owner=str(labels[event['face'][1]])
            gap=contact-s
        else:
            owner=''
            contact=gap=None
        rows.append([side,t,600-t,s,contact,gap,owner])
    keys=[row for row in rows if 151<=row[1]<=265 and row[1].is_integer()]
    assert len(keys)==115 and all(row[5] is not None for row in keys)
    old=prior['rail_'+str(side)]['contacts']
    mismatch=max(abs(row[4]-prev[1]) for row,prev in zip(keys,old,strict=True))
    assert mismatch<.001
    between=[row for row in rows if 151<row[1]<265 and not row[1].is_integer()]
    release=[row for row in rows if row[1]<151 or row[1]>265]
    other=np.r_[0:150,267:301]
    dist=d.relative(n)[other]
    outside=float(query(tri,np.stack([dist,dist],1)).min()-d.radius)
    def bounds(block):
        valid=[row for row in block if row[5] is not None]
        return dict(count=len(block),beyond_probe=len(block)-len(valid),
                    touch=sum(abs(row[5])<=TOL for row in valid),
                    below=sum(row[5]<-TOL for row in valid),
                    low=min(valid,key=lambda row:row[5],default=None),
                    high=max(valid,key=lambda row:row[5],default=None))
    return dict(max_travel=float(travel.max()),old_probe_error=mismatch,keys=bounds(keys),
                subframes=bounds(between),ends=bounds(release),outside_bound=outside),rows


def save(name,s):
    path=HERE/name
    if not path.exists():
        with path.open('xb') as f:f.write(s.encode())
    assert path.read_bytes()==s.encode()


def guide(d,side):
    # The pin follows its own pad. In leaf coordinates both move on a
    # single straight line. Test its full travel against all fixed faces.
    n=f'Support__{side}'
    pin=f'Pin__{side}'
    assert d.parents[pin]==n
    assert abs(d.R[pin]-d.R[LEAF]).max()<1.e-6
    parts={v:(d.world(v,0)-d.p[LEAF][0])@d.R[LEAF][0] for v in [n,pin]}
    travel=d.local[n][0][:,1]
    assert abs(travel.max())<.0001
    hit=gpu.crossing(parts,{LEAF:d.tri[LEAF]},np.zeros(3),np.array([0.,travel.min(),0.]))
    return dict(pairs=hit['pairs'],events=hit['events'])


def main(root):
    assert '5060 Ti' in gpu.dev
    c=Dock(W/'72TS4060-BodyDock-r11c/4060/dock.glb')
    d=Dock(root/'4060/dock.glb')
    added=check_build(c,d)
    ref=json.loads((W/'72TS-Path-r11/4060-95f46e76-stroke.json').read_bytes())
    assert ref['sha']==c.sha
    detail,labels,_=compare(d)
    result=dict(source=d.sha,base=c.sha,device=gpu.dev,added=added,armor=detail,parts={})
    q=d.relative(LEAF)[:301]
    result['fixed_leaf_margin']=float(query(d.tri[LEAF],np.stack([q,q],1)).min()-d.radius)
    result['guides']={str(s):guide(d,s) for s in (-1,1)}
    out=io.StringIO()
    table=csv.writer(out,lineterminator='\n')
    table.writerow(['side','frame','return_frame','stroke','first_touch','gap','plate'])
    for n in added:
        if n.startswith('Support__'):
            info,rows=study(d,n,labels,ref['tests'])
            table.writerows(rows)
        else:
            p=d.relative(n)[:301]
            info=dict(sphere_margin=float(query(d.tri[n],np.stack([p,p],1)).min()-d.radius))
        result['parts'][n]=info
        print(n,info,flush=True)
    assert {'Support__-1','Support__1'}<=set(added)
    name='4060-'+d.sha[:8]
    save(name+'.json',json.dumps(result,indent=2,allow_nan=False)+'\n')
    save(name+'.csv',out.getvalue())


if __name__=='__main__':
    main(Path(sys.argv[sys.argv.index('--')+1]))
