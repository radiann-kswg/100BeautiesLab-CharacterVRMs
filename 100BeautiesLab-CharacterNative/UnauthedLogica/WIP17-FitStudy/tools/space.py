"""Measure actual WIP16 host meshes. Outward displacement limits concern the sphere only."""
import json, sys, numpy as np, torch
from pathlib import Path
W=Path(__file__).resolve().parents[1]
hosts={
 '60':['Armour side shell1 G009','Armour side shell-1 G007','V2_motif panel'],
 '82':['V2_motif panel','Armour side shell1 G009'],
 '89':['V2_motif panel'],'93':['V2_helmet A','V2_helmet B','V2_motif panel'],
 '124':['V2_motif panel'],'189':['V2_motif panel'],'225':['V2_motif panel','V2_rail top A'],
 '280':['V2_motif panel','Armour L cap G037','Armour R cap G022'],
 '381':['V2_breast1','V2_back plate1','V2_collar'],
 '382':['V2_breast face','V2_group0 blade','V2_hip beam']}
torch.set_grad_enabled(False)
assert torch.cuda.is_available()
def gpu(x):return torch.as_tensor(x,device='cuda',dtype=torch.float64)
out={'device':torch.cuda.get_device_name(),'torch':torch.__version__,'samples':817,'reference':'WIP16','units':{}}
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
    assert rad.max()<175 and err<.01
    y=[]
    for start in range(0,817,12):
        y.append(pos(slice(start,start+12))[:,:,2].amin(1))
    y=torch.cat(y)
    rec=dict(source=str(d['model']),sha256=str(d['sha']),vertices=len(V),radius_mm=rad.tolist(),return_mm=float(err),
             floor_min_mm=float(y.min()),floor_min_frame=1+int(y.argmin())/4,stand_floor_mm=float(y[348]),
             stand_span_mm=float(standing[:,2].max()-standing[:,2].min()),ortho_error=orth,mounts={})
    # Sparse additive offsets for a future root, never modify the source clips.
    lift=torch.where(y<-.001,torch.ceil(-y*1000)/1000,0.)
    rec['sampled_lift_mm']={str(1+i/4):float(lift[i]) for i in torch.nonzero(lift).flatten().tolist()}
    rec['minimum_after_sampled_lift_mm']=float((y+lift).min())
    rec['min_at_author_keys_mm']=float(y[::4].min())
    for part in parts:
        k=d['names'].tolist().index(part)
        b=d['bind'][k];lo,hi=d['start'][k:k+2]
        axis=[0,-1,0]
        if 'side shell' in part:axis=[-1 if '-1' in part else 1,0,0]
        if 'helmet' in part or 'rail top' in part or 'cap ' in part:axis=[0,0,1]
        if 'back plate' in part:axis=[0,1,0]
        if 'blade' in part:axis=[-1,0,0]
        # Normalize displacement in the stowed frame, solve the line-sphere intersection.
        a=(r[[0,816],b]@r[348,b].T)@gpu(axis);a=a/a.norm(dim=1,keepdim=True)
        q=end[:,lo:hi]-center;dot=(q*a[:,None]).sum(2)
        lim=(torch.sqrt(175**2-(q*q).sum(2)+dot*dot)-dot).min()
        rec['mounts'][part]=dict(bone=str(d['bones'][b]),axis=axis,section_radius_mm=float(q.norm(dim=2).max()),max_offset_mm=float(lim))
    out['units'][number]=rec
    print(number,float(rad.max()),float(y.min()),flush=True)
out['peak_MiB']=torch.cuda.max_memory_allocated()/2**20
(W/'host-space.json').write_text(json.dumps(out,indent=2)+'\n')
