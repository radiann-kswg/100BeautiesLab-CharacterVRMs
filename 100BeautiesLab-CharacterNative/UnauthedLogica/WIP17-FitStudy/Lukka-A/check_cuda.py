"""Measure the exported WIP17 units in mm. Interference is checked separately."""
import json, sys, numpy as np, torch
from pathlib import Path
W=Path(__file__).resolve().parents[1]
hosts={n:[] for n in sys.argv[4:]}
torch.set_grad_enabled(False)
assert torch.cuda.is_available()
def gpu(x):return torch.as_tensor(x,device='cuda',dtype=torch.float64)
out={'device':torch.cuda.get_device_name(),'torch':torch.__version__,'samples':817,'reference':'WIP17','units':{}}
for number,parts in hosts.items():
    d=dict(np.load(Path(sys.argv[1])/(number+'.npz')))
    T=gpu(d['T']);V=gpu(d['V']);idx=torch.as_tensor(d['bind'][d['part']],device='cuda')
    center=gpu([0,0,174.7]);r=T[:,:,:3,:3]
    orth=float((r.transpose(2,3)@r-torch.eye(3,device='cuda')).abs().max())
    assert orth<.00002 and torch.linalg.det(r).min()>.99996
    # Work on batches. The 3x3 matrix product on the complete sweep is not stored.
    def pos(sl,j=idx,v=V):
        m=T[sl][:,j,:3]
        return (m[:,:,:,:3]*v[None,:,None,:]).sum(3)+m[:,:,:,3]
    end=pos([0,816]);standing=pos([348])[0]
    rad=(end-center).norm(dim=2).amax(dim=1)
    err=(end[0]-end[1]).norm(dim=1).max()

    y=[]
    for start in range(0,817,12):
        y.append(pos(slice(start,start+12))[:,:,2].amin(1))
    y=torch.cat(y)
    rec=dict(source=str(d['model']),sha256=str(d['sha']),vertices=len(V),radius_mm=rad.tolist(),return_mm=float(err),
             floor_min_mm=float(y.min()),floor_min_frame=1+int(y.argmin())/4,stand_floor_mm=float(y[348]),
             stand_span_mm=float(standing[:,2].max()-standing[:,2].min()),ortho_error=orth,mounts={})

    rec['side_radius_mm']=float((end[0]-center).norm(dim=1)[torch.as_tensor(np.char.startswith(d['names'][d['part']],'Flank '),device='cuda')].max())
    rec['top_mm']=float(standing[:,2].max())
    rec['mesh_count']=len(d['names'])
    rec['inverted_closed']=[]
    # Isolate closed meshes by position, since export duplicates seam vertices.
    faces=d['F']
    offsets=np.bincount(d['part'][faces[:,0]],minlength=len(d['names'])).cumsum()
    for key,lo,hi in zip(d['names'],[0,*offsets[:-1]],offsets):
        tri=d['V'][faces[lo:hi]]
        t=tri-tri.mean((0,1))
        vol=(np.cross(t[:,0],t[:,1])*t[:,2]).sum()/6
        if vol>=-.0001:continue
        _,index=np.unique(tri.reshape(-1,3).round(5),axis=0,return_inverse=True)
        indices=index.reshape(-1,3)
        edges=np.sort(np.stack((indices,np.roll(indices,1,1)),axis=2).reshape(-1,2),1)
        _,cnt=np.unique(edges,axis=0,return_counts=True)
        if (cnt==2).all():rec['inverted_closed'].append(str(key))
    original=dict(np.load(Path(sys.argv[3])/(number+'.npz')))
    kept=0
    for name in d['names']:
        if name.startswith('Flank '):continue
        a=list(d['names']).index(name);b=list(original['names']).index(name)
        assert b>=0
        assert np.allclose(d['V'][slice(*d['start'][a:a+2])], original['V'][slice(*original['start'][b:b+2])],atol=.0002),name
        assert np.max(np.abs(d['T'][:,d['bind'][a]]-original['T'][:,original['bind'][b]]))<(.101 if number=='182' else .002),name
        kept+=1
    rec['retained_meshes']=kept
    assert set(d['bones']) & {'leftShoulder','leftUpperArm','leftLowerArm','leftHand','rightShoulder','rightUpperArm','rightLowerArm','rightHand'}==set()
    rec['side_members']={}
    for side in ['L','R']:
        members=[(j,k) for j,k in enumerate(d['names']) if k.startswith('Flank '+side+' ')]
        lights=[j for j,k in members if 'signal' in k]
        assert len(lights)==8 and all(d['bones'][d['bind'][j]]=='Side panel '+side for j in lights)
        rec['side_members'][side]=len(members)
    rec['passes']=bool(rad.max()<=175 and err<.01 and y.min()>-.001 and abs(rec['top_mm']-520)<.01 and abs(rec['stand_floor_mm']-(16 if number=='280' else 0))<.01 and not rec['inverted_closed'])
    out['units'][number]=rec
    print(number,rec['passes'],'max radius',round(float(rad.max()),4),'floor',round(float(y.min()),5),'height',round(rec['top_mm'],4),'inverted',rec['inverted_closed'][:4],flush=True)
out['peak_MiB']=torch.cuda.max_memory_allocated()/2**20
Path(sys.argv[2]).write_text(json.dumps(out,indent=2)+'\n')
