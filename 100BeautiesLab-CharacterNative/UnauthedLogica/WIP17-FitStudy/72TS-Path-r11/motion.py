"""Actual face pairs, sampled at distinct key poses, separate from envelope limits."""
import sys,json
from pathlib import Path
import numpy as np

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dock_read import Dock,h,CORE,HERE,W
from measure import query,runlength
from route import write_once
import transfer_gpu as gpu


def lines(d,n,p,q):
    # Distance from a real line on the bearing edge to the triangulated ball.
    v=np.einsum('tij,nj->tni',d.R[n],np.array([p,q]))+d.p[n][:,None,:]
    body=np.einsum('tni,tij->tnj',v-d.xyz[:,None,:],d.R[CORE])
    return query(d.tri[CORE],body[:301])


def collisions(d,moving,static):
    assert set(moving).isdisjoint(static)
    assert all(abs(d.p[n]-d.p[n][0]).max()<.0001 and abs(d.R[n]-d.R[n][0]).max()<1.e-7 for n in static)
    frames=np.unique(np.hstack([np.column_stack((d.p[n],d.R[n].reshape(601,9)))[:301]
                                for n in moving]),axis=0,return_index=True)[1]
    parts={n:d.world(n,0) for n in static}
    hits={}
    examples={}
    for j in sorted(map(int,frames)):
        pair=gpu.crossing({n:d.world(n,j) for n in moving},parts,np.zeros(3),np.zeros(3))
        for event in pair['events']:
            key=event['part']+'/'+event['obstacle']
            hits.setdefault(key,[]).append(j)
            if key not in examples:
                examples[key]=dict(frame=j,indices=event['face'],triangles=event['triangles'])
    return dict(samples=sorted(map(int,frames)),pairs=hits,examples=examples)


def ramp(d):
    leaf='Ramp__Leaf'
    hardware=[n for n in d.tri if n.startswith(('4060_','Pocket'))]
    body=[n for n in d.tri if n.startswith(('Ramp__','Witness__'))]
    poses=collisions(d,body,hardware)
    print('door/H',list(poses['pairs']),flush=True)
    q=d.xyz[:301]
    minimum={}
    for n in body+[v for v in d.tri if v.startswith(('Ram__','Feed__'))]:
        rotations,back=np.unique(d.R[n][:301],axis=0,return_inverse=True)
        verts=d.tri[n].reshape(-1,3)
        z=np.empty(len(rotations))
        for i in range(0,len(z),32):
            z[i:i+32]=(rotations[i:i+32,2,:]@verts.T).min(1)
        height=z[back.ravel()]+d.p[n][:301,2]
        minimum[n]=dict(z=float(height.min()),frame=int(height.argmin()))
    print('min Z',sorted((v['z'],n) for n,v in minimum.items())[:4],flush=True)
    t=d.tri[leaf]
    rail={}
    for s in [-1,1]:
        # Extract the actual two innermost endpoints from each tread.
        v=t.reshape(-1,3)
        pts=v[(abs(v[:,0]-s*117)<.01)&(abs(v[:,1]+62.5)<.01)]
        assert len(pts)>1
        a,b=pts[pts[:,2].argmin()],pts[pts[:,2].argmax()]
        x=d.relative(leaf)[:301]
        u=np.clip((x-a)@(b-a)/np.sum((b-a)**2),0,1)
        clearance=np.linalg.norm(x-a-u[:,None]*(b-a),axis=1)-174.9
        v=lines(d,leaf,a,b)
        ref=np.abs(clearance)<.02
        assert ref.any()
        print('edge',s,a,b,clearance.min(),runlength(ref),v[ref].min(),v[ref].max(),flush=True)
        rail[str(s)]=dict(endpoints=[a.tolist(),b.tolist()],reference_contact=runlength(ref),
                           proxy_min=float(v[ref].min()),proxy_max=float(v[ref].max()),
                           proxy_largest_gap_frame=int(np.where(ref,v,-1).argmax()),
                           nominal_min=float(clearance.min()),proxy_gaps=v[ref].tolist())
    return dict(door_hull=poses,vertical=minimum,treads=rail)


def rotor(d):
    rear=['4052_Blade_3','Rotor__Rear']
    fixed=[n for n in d.tri if (n.startswith('4052_') or n=='Dock__Frame') and n not in rear]
    info=collisions(d,rear,fixed)
    print('rotor',list(info['pairs']),flush=True)
    return dict(rotor=info)


if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    root,*units=sys.argv[sys.argv.index('--')+1:]
    for k in units:
        src=Path(root)/k/'dock.glb'
        d=Dock(src)
        info={'sha':d.sha,'device':gpu.dev}
        info.update({'4052':rotor,'4060':ramp}[k](d))
        if src.resolve()==(W/'72TS-BodyDock-r11'/k/'dock.glb').resolve():
            write_once(k+'-motion.json',(json.dumps(info,indent=2,allow_nan=False)+'\n').encode())
