"""On CUDA, separate linkage nodes and samples along each segment from the rigid panels."""
from pathlib import Path
import numpy as np,torch as th
th.set_num_threads(1)
scratch=Path('.cache/wip17/detail27/fold3')
def run(mode):
    device='cuda'
    f=np.load(scratch/(mode+'-input.npz'))
    def arr(a):return th.as_tensor(a,device=device,dtype=th.float32)
    b,c,R,r=(arr(f[k]) for k in ('pos','c','R','r'))
    # Work in world space up to pickup. After lock remove global lift.
    offset=b[:,:,:1]-b[119,:,:1]
    offset[:119]=0
    offset=offset.mean(1,keepdim=True)
    b=b-offset
    c=c-offset[:,0]
    x=b.clone().requires_grad_()
    length=104
    band=arr(f['band'])
    sides=arr([1,-1])[None,:,None]
    ix=th.arange(145,device=device)[:,None,None]
    stow=((ix<66)|((ix>119)&(mode=='ToTwin'))).float()
    def norm(v):return th.linalg.vector_norm(v,dim=-1)
    opt=th.optim.Adam([x],lr=3.,fused=True)
    # All bars have the same rigid length. Adjacent half-pairs are reprojected at export.
    w=th.linspace(.0,1,15,device=device)[None,None,None,:,None]
    def joints():
        p=th.where((ix<(120 if mode=='ToTwin' else 145))[:,:,:,None],x[:,:,-1:].mean(1,keepdim=True),x[:,:,-1:])
        q=th.cat([b[:,:,:1],x[:,:,1:-1],p],2)
        if mode=='ToTwin':q=th.where((ix>=134)[:,:,:,None],b,q)
        return th.where((ix<36)[:,:,:,None],b,q)
    aa,bb=th.triu_indices(12,12,offset=2,device=device)
    use=(aa!=5)|(bb!=11)
    aa,bb=aa[use],bb[use]
    for it in range(1050):
        if it in (380,700,890,985):opt.param_groups[0]['lr']*=.44
        q=joints()
        line=q[:,:,:-1,None]*(1-w)+q[:,:,1:,None]*w
        v=line.flatten(1,3)
        d=(v[:,None]-c[:,:,None])@R
        dist=(d.abs()-r[:,None,:]).amax(-1)
        cut=(10.-dist).relu()
        local=((line.flatten(2,3)+offset-band[:,:,:,3][:,:,:3].unsqueeze(2)*1000)@band[:,:,:3,:3])
        sx=local[...,0]*sides
        edge=th.maximum((local[...,1]-553.).abs()-12,(local[...,2].abs()-53.-sx.clamp(0,45)*.82))
        wall=th.minimum(sx+10,edge).relu()*stow
        m=line.flatten(1,2)[:,:,::2]
        gap=(15.-norm(m[:,aa,:,None]-m[:,bb,None,:])).relu()
        scale=1 if it<380 else 3 if it<700 else 9
        small=(23.-norm(q[:,:,2::2]-q[:,:,:-2:2])).relu()
        travel=norm(q[1:]-q[:-1])
        acc=norm(q[2:]+q[:-2]-2*q[1:-1])
        over=(norm(q[:,:,2::2]-q[:,:,:-2:2])-205.).relu()
        dev=norm(q[:,:,1:]-q[:,:,:-1])-length
        # Keep deployment from crossing through the floor or lifting off the seat.
        loss=((wall.square().sum()*3+cut.square().sum()*1.6+gap.square().sum()*1.2+small.square().sum()*4)*scale+dev.square().sum()*(3 if it<230 else 19*scale)+
              over.square().sum()*180+(12-v[:,:,1]).relu().square().sum()+
              travel.square().sum()*.06+acc.square().sum()*.75+(q-b).square().sum()*.002)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        x.grad[:36]=0
        opt.step()
        if it in [0,380,1049]:
            print(mode,it,*(round(float(t.detach()),2) for t in (loss,cut.max(),dev.abs().max(),over.max(),travel.max())),flush=True)
    np.save(scratch/(mode+'-solution.npy'),(joints()+offset).detach().cpu().numpy().astype(float))
if __name__=='__main__':
    print(th.cuda.get_device_name(),flush=True)
    for mode in ('ToGatling','ToTwin'):run(mode)
