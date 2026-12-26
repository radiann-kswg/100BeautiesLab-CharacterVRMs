"""Swept rigid-body offsets for LD1. All variables are translations, in mm."""
from four import *
from scipy import sparse as sp
import clarabel
import itertools
here3=Path(__file__).resolve().parent
scratch=cache/'fold3'
scratch.mkdir(exist_ok=True,parents=True)
names=[a for a in hulls if not a.startswith('Barrel')]
N=len(names)
I,J=np.triu_indices(N,k=1)
sign=lambda k:1 if k.rstrip('1234').endswith('L') else -1
root=lambda k:'GunSpin'+k[6] if k.startswith('Barrel') else k
bounds={}
for k in names:
    v=np.vstack([v for key,v in hulls.items() if root(key)==k])*1000
    bounds[k]=(v.max(0)+v.min(0))*.5,(v.max(0)-v.min(0))*.5
def multiply(a,b):return np.einsum('...j,...j->...',a,b)
def norm(v):return np.linalg.norm(v,axis=-1)
def unit(v):return v/np.maximum(norm(v),1e-12)[...,None]
def endpoints(mode):
    start=[];end=[]
    for k in names:
        s=sign(k);two=mode=='ToTwin'
        a,b={
          'GunGrip':([1,0,0],[0,0,0]),
          'Latch':([6,0,0],[0,-22,0] if two else [13,0,0]),
          'Belt':([2,0,0],[17,0,0]),
          'Hood':([2,79,0],[-14,0,0]),
          'Shin':([0,.35,0],[0,0,0]),
          'GunSpin':([24,0,0],[0,0,0] if two else [1.8,0,0])
        }[k[:-1]]
        start.append(np.array(a)*[s,1,1]);end.append(np.array(b)*[s,1,1])
    return np.array(start),np.array(end)
def solve(mode,p):
    # Central segment only, following the core departure. Lock both ends.
    lo,hi=35,111
    sl=slice(lo,hi+1);F=hi-lo+1;M=3*N*F
    R=np.stack([p[k][sl,:3,:3] for k in names],1)
    c=np.stack([v[0] for v in bounds.values()])
    r=np.stack([v[1] for v in bounds.values()])
    pos=(R@c[None,:,:,None])[...,0]+1000*np.stack([p[k][sl,:3,3] for k in names],1)
    e0,e1=endpoints(mode)
    t=np.linspace(0,1,F)[:,None,None]
    ref=pos+e0+(e1-e0)*ease(t)
    far=mode=='ToGatling'
    for k in names:
        s=sign(k)
        move={'GunGrip':[s*135,130, -170*s if far else 0],
              'Shin':[s*210,-30,-230*s if far else -130],
              'Hood':[-s*60 if far else 0,270,-230*s if far else -330],
              'Belt':[s*130,20,-260 if s>0 else -150],
              'Latch':[s*160,70,135],
              'GunSpin':[s*175,255,140]}[k[:-1]]
        ref[:,names.index(k)]+=np.sin(t[:,0]*np.pi)**2*np.array(move)
    # Candidate separating planes include both local frames, world and cross axes.
    a,b=R[:,I].swapaxes(2,3),R[:,J].swapaxes(2,3)
    cross=np.cross(a[:,:,:,None,:],b[:,:,None,:,:]).reshape(F,len(I),9,3)
    D=np.concatenate([a,b,np.broadcast_to(np.eye(3),a.shape),unit(cross)],2)
    A=np.abs(D@R[:,I]);B=np.abs(D@R[:,J])
    d=(A*r[I][:,None,:]+B*r[J][:,None,:]).sum(3)
    d[norm(D)<.999]=1e5
    dr=np.minimum(np.arange(F),np.arange(F)[::-1])
    margin=np.minimum(11,dr*1.8+.1)[:,None,None]
    d+=margin
    d[:,(I==names.index('GunGripL'))&(J==names.index('GunGripR')),:]-=np.maximum(0,2-dr)[:,None,None]*.45
    seq=np.arange(M).reshape(F,N,3)
    # Soften impossible boundary constraints but never remove them.
    Rn=np.repeat(np.arange(F*len(I)),6)
    Cn=np.concatenate([seq[:,I],seq[:,J]],axis=-1).ravel()
    fixed=np.r_[seq[0].ravel(),seq[-1].ravel()]
    Rb=np.arange(len(fixed))
    bound=sp.csr_matrix((np.ones(len(fixed)),(Rb,fixed)),shape=(len(fixed),M))
    # Minimize travel and acceleration rather than allowing axes to teleport.
    dv=sp.diags([-1.,1.],[0,1],shape=(F-1,F))
    dd=sp.diags([1.,-2.,1.],[0,1,2],shape=(F-2,F))
    reg=sp.eye(F)+dv.T@dv*6+dd.T@dd*80
    H=sp.kron(reg,sp.eye(N*3),format='csc')
    rhs=-ref.ravel()
    prev=ref
    opt=clarabel.DefaultSettings()
    opt.verbose=False;opt.max_threads=1
    opt.tol_gap_rel=1e-6;opt.tol_feas=1e-6
    def axis(x):
        delta=x[:,I]-x[:,J]
        proj=multiply(D,delta[:,:,None,:])
        gaps=abs(proj)-d
        arg=gaps.argmax(2)
        plane=np.take_along_axis(D,arg[:,:,None,None],axis=2).squeeze(2)
        plane*=np.where(multiply(plane,delta)<0,-1.,1.)[:,:,None]
        want=np.take_along_axis(d,arg[:,:,None],axis=2).squeeze(2)
        return plane,want,gaps.max(2)
    for it in range(8):
        n,q,g=axis(prev)
        use=g.ravel()<150
        K=sp.csr_matrix((np.concatenate([-n,n],axis=2).ravel(),(Rn,Cn)),shape=(len(I)*F,M))[use]
        # A short trust region limits unnecessary changes in plane choice.
        l=K.shape[0]
        AA=sp.vstack([bound,K],format='csc')
        P=sp.block_diag([H,sp.eye(l)*(5 if it<2 else 60 if it<4 else 120000)],format='csc')
        xtra=sp.vstack([sp.csc_matrix((len(fixed),l)),-sp.eye(l)],format='csc')
        A=sp.hstack([AA,xtra],format='csc')
        b=np.r_[ref.ravel()[fixed],-q.ravel()[use]]
        solver=clarabel.DefaultSolver(P,np.r_[rhs,np.zeros(l)],A,b,[clarabel.ZeroConeT(len(fixed)),clarabel.NonnegativeConeT(l)],opt)
        ans=solver.solve()
        assert str(ans.status) in ('Solved','AlmostSolved'),str(ans.status)
        last=np.array(ans.x[:M]).reshape(F,N,3)
        prev=last
    n,q,g=axis(last)
    bad=np.nonzero(g.min(0)<-1.)
    print(mode,'minimum',g.min(),'bad',[(names[I[i]],names[J[i]],round(g[:,i].min()),g[:,i].argmin()+36) for i in bad[0]],'step',norm(np.diff(last,axis=0)).max(),flush=True)
    result=np.tile(e1,(145,1,1));result[:lo]=e0;result[sl]=last-pos
    return result
def reroute(mode,recompute=False):
    p=transfer(mode)
    saved=scratch/(mode+'-offsets.npy')
    if recompute or not saved.exists():np.save(saved,solve(mode,p))
    delta=np.load(saved)
    for k in cloud:
        if body(k):col(p,k)[:]+=delta[:,names.index(root(k))]*.001
    # One floor reference in single mode, two in twin. Match the existing sockets.
    for side in (('L','R') if mode=='ToTwin' else ('',)):
        corr=floor(p,side)-floor(p,side)[-1]*ease((frame-120)/24)
        for k in cloud:
            if body(k) and k.rstrip('1234').endswith(side):col(p,k)[:,1]-=corr
    # Start both clips on the same support stops.
    if mode=='ToGatling':
        ref=reroute('ToTwin')
        for k in names:
            delta0=ref[k][0,:3,3]-p[k][0,:3,3]
            col(p,k)[:]+=(1-ease((frame-36)/10))[:,None]*delta0
    return p
if __name__=='__main__':
    for mo in modes:reroute(mo,True)
