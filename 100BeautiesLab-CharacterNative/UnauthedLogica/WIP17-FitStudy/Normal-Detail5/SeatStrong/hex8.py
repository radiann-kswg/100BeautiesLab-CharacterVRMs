"""Linear solid with trilinear interpolation. Length in mm, force in N, stress in MPa."""
from seat import *
from scipy import sparse
from scipy.sparse.linalg import splu
from solid import MU,LAM
from itertools import product

SIGN=np.array(list(product([-1,1],repeat=3)))
QUAD=SIGN/np.sqrt(3.)
def cells(shape):
    ids=np.arange(np.prod(shape),dtype=np.int32).reshape(shape)
    return np.stack([ids[tuple(slice(j,j+n-1) for n,j in zip(shape,idx))].ravel()
                     for idx in (SIGN+1)//2],1)

def gradient(element,g):
    h=1+g*SIGN
    local=SIGN*h[:,[1,2,0]]*h[:,[2,0,1]]/8
    jac=element.transpose(0,2,1)@local
    det=np.linalg.det(jac)
    assert det.min()>0
    return local@np.linalg.inv(jac),det

def stiffness(x,el):
    # K_ia,jb = lambda*g_ia*g_jb + mu*g_ib*g_ja + mu*delta_ab*(g_i.g_j).
    K=sparse.csc_matrix((x.size,)*2)
    volume=0.
    for start in range(0,len(el),2800):
        batch=el[start:start+2800]
        X=x[batch]
        w=np.zeros((len(batch),8,3,8,3))
        for q in QUAD:
            g,v=gradient(X,q)
            prod=g[:,:,:,None,None]*g[:,None,None,:,:]*v[:,None,None,None,None]
            w+=LAM*prod+MU*prod.transpose(0,1,4,3,2)
            dot=(g@g.transpose(0,2,1))*v[:,None,None]*MU
            for j in range(3):w[:,:,j,:,j]+=dot
            volume+=v.sum()
        dof=(batch[:,:,None]*3+np.arange(3,dtype=np.int32)).reshape(len(batch),24)
        i,j=np.broadcast_arrays(dof[:,:,None],dof[:,None,:])
        K+=sparse.coo_matrix((w.ravel(),(i.ravel(),j.ravel())),shape=K.shape).tocsc()
    K.eliminate_zeros()
    return K,volume

def solve(grid,loads,fixed,names,zone,free=False):
    el=cells(grid.shape[:3])
    x=grid.reshape(-1,3)
    K,volume=stiffness(x,el)
    f=loads.reshape(x.size,-1)
    keep=np.where(~fixed.ravel())[0]
    lu=splu(K[keep][:,keep],permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0.,options={'SymmetricMode':True})
    u=np.zeros_like(f)
    u[keep]=lu.solve(f[keep])
    del lu
    err=K@u-f
    resid=np.linalg.norm(err if free else err[keep],axis=0)/np.linalg.norm(f,axis=0)
    balance=np.linalg.norm((err+f).reshape(len(x),3,-1).sum(0),axis=0)
    assert resid.max()<1.e-5 and balance.max()<1.e-5,(resid,balance)
    U=u.reshape(len(x),3,-1)
    out=[dict(case=name,residual=r,balance_N=b) for name,r,b in zip(names,resid,balance)]
    for q in QUAD:
        grad,_=gradient(x[el],q)
        p=(np.prod(1+SIGN*q,axis=1)/8)@x[el]
        for j,row in enumerate(out):
            J=U[el,:,j].transpose(0,2,1)@grad
            dev=MU*(J+J.transpose(0,2,1)-2/3*J.trace(axis1=1,axis2=2)[:,None,None]*np.eye(3))
            vm=np.sqrt(1.5*(dev**2).sum((1,2)))
            for name,mask in dict(raw=np.ones(len(el),bool),**zone(p,j)).items():
                if not mask.any():continue
                i=np.argmax(np.where(mask,vm,-1))
                if vm[i]>row.get(name,-1):
                    row[name]=vm[i]
                    row[name+'_mm']=p[i].tolist()
    return dict(nodes=len(x),cells=len(el),volume_mm3=volume,cases=out,peak_MPa=max(r['peak'] for r in out))

def patch_test():
    """1 MPa uniaxial tension on a block with a perturbed interior node."""
    grid=np.moveaxis(np.indices((5,4,3)),0,-1).astype(float)
    grid[2,1,1]+=[.16,.18,-.15]
    fixed=np.zeros(grid.shape,bool)
    fixed[0,:,:,0]=True
    fixed[:,0,:,1]=True
    fixed[:,:,0,2]=True
    load=np.zeros((*grid.shape,1))
    load[-1,:,:,0,0]=np.outer([.5,1,1,.5],[.5,1,.5])
    def mask(x,j):return dict(peak=np.ones(len(x),bool))
    q=solve(grid,load,fixed,['tension'],mask)
    assert abs(q['peak_MPa']-1.)<1.e-8 and abs(q['volume_mm3']-24.)<1.e-8
    return q
