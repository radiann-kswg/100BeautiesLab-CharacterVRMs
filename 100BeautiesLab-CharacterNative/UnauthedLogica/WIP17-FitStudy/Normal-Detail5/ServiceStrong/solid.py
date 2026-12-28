"""Small-strain 3D linear tetrahedra. mm, N, MPa. No artificial stabilization."""
from model import *
import manifold3d as mf
import tetgen
from scipy import sparse
from scipy.sparse.linalg import splu
from scipy.spatial import cKDTree
E=68900.
NU=.33
MU=E/(2*(1+NU))
LAM=E*NU/((1+NU)*(1-2*NU))

def inside(m,p):
    """Parity of an oblique ray. For sampling member stresses in a union only."""
    R=np.array([[1.,.126537,-.072145],[0,1,0],[0,0,1]])
    q=p@R
    order=q[:,1].argsort()
    x,y,z=q[order].T
    hit=np.zeros(len(q),bool)
    tri=m.triangles@R
    bounds=np.searchsorted(y,np.stack([tri[:,:,1].min(1),tri[:,:,1].max(1)],axis=1))
    for ((i,j),face) in zip(bounds,tri):
        if j<=i:continue
        a,b,c=face
        u=b-a; v=c-a
        den=u[1]*v[2]-u[2]*v[1]
        if abs(den)<1.e-15:continue
        ids=np.where((z[i:j]>=face[:,2].min())&(z[i:j]<face[:,2].max()))[0]+i
        if not len(ids):continue
        dy=y[ids]-a[1]; dz=z[ids]-a[2]
        h=(dy*v[2]-dz*v[1])/den
        t=(dz*u[1]-dy*u[2])/den
        mask=(h>=0)&(t>=0)&(h+t<1)&(x[ids]<a[0]+h*u[0]+t*v[0])
        hit[order[ids[mask]]]^=True
    return hit

def bridge_seeds(a,s,fine):
    if a.ed!='ServiceFit' or a.n=='30':return None
    grid=[]
    for k in [a.frame(s),'Rail door post '+s]:
        for lv in a.levels if a.n=='11' else ['383']:
            x,y,z=a.mesh('Shoe door sleeve '+s+' '+lv).bounds.mean(0)
            if lv=='383':
                # Derive lower web centre from the two vertical shoulder faces.
                m=a.mesh(k)
                q=m.vertices
                xs=q[(q[:,2]>-73.11)&(q[:,2]<-69.09)&(abs(q[:,1]-y-1.1)<10),0]
                x=(xs.min()+xs.max())/2
                z=-71.1
            else:
                x=(1 if s=='L' else -1)*(71 if k==a.frame(s) else 120)
            count=5 if fine else 4
            r=np.linspace(-2,2,count+1)[1:-1]
            block=np.array(np.meshgrid(r,np.linspace(-7.1,7.1,19 if fine else 15),r)).reshape(3,-1).T+[x,y+1.1,z]
            assert inside(a.mesh(k),block).all(),(s,k,lv,x,y,z)
            grid.append(block)
    return np.vstack(grid)

def mesh(ms,vol,seed=None,tol=.035,ratio=7.,limit=24000):
    assert all(m.is_volume for m in ms)
    solid=tm.boolean.union(ms) if len(ms)>1 else ms[0]
    assert solid.is_volume and solid.body_count==1
    obj=mf.Manifold(mf.Mesh(solid.vertices.astype('f4'),solid.faces.astype('u4')))
    surf=obj.simplify(tol).to_mesh()
    v=np.asarray(surf.vert_properties[:,:3],float)
    if seed is not None:v=np.vstack([v,seed])
    t=tetgen.TetGen(v,surf.tri_verts)
    X,T4,*_=t.tetrahedralize(fixedvolume=True,maxvolume=vol,minratio=ratio,steinerleft=limit,opt_iterations=2)
    if seed is not None:assert cKDTree(X).query(seed)[0].max()<.001
    ix,rev=np.unique(T4.ravel(),return_inverse=True)
    return X[ix],rev.reshape(-1,4).astype('i4'),solid.volume

def elasticity(x,el):
    p=x[el]
    V=p[:,1:]-p[:,:1]
    vol=abs(np.linalg.det(V))/6
    assert vol.min()>0
    d=np.linalg.inv(V).transpose(0,2,1)
    g=np.concatenate([-d.sum(axis=1,keepdims=True),d],axis=1)
    # K_ia,jb = V*(lambda*g_ia*g_jb + mu*g_ib*g_ja + mu*delta_ab*(g_i.g_j)).
    dot=g@g.transpose(0,2,1)
    block=(LAM*g[:,:,None,:,None]*g[:,None,:,None,:]+
           MU*g[:,:,None,None,:]*g[:,None,:,:,None])
    for j in range(3):block[:,:,:,j,j]+=MU*dot
    block*=vol[:,None,None,None,None]
    dof=(el[:,:,None]*3+np.arange(3,dtype='i4')).reshape(-1,12)
    i,j=np.broadcast_arrays(dof[:,:,None],dof[:,None,:])
    K=sparse.coo_matrix((block.transpose(0,1,3,2,4).ravel(),(i.ravel(),j.ravel())),shape=(x.size,)*2).tocsc()
    K.eliminate_zeros()
    return K,g,vol

def solve(x,el,fix,F):
    K,g,vol=elasticity(x,el)
    u=np.zeros_like(F)
    ids=np.where(~np.repeat(fix,3))[0]
    k=K[ids][:,ids]
    f=F.reshape(x.size,-1)
    if fix.any():
        assert fix.sum()>=3 and np.linalg.matrix_rank(x[fix]-x[fix].mean(0))>=2
        A=splu(k,permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0,options={'SymmetricMode':True})
        u.reshape(x.size,-1)[ids]=A.solve(f[ids])
    else:
        # Balanced free-body loads. Remove only six rigid-body modes by a
        # 3-2-1 gauge, then recover centroidal coordinates for displacements.
        i=x[:,2].argmin()
        j=x[:,2].argmax()
        h=x[:,0].argmax()
        keep=np.delete(ids,[3*i,3*i+1,3*i+2,3*j,3*j+1,3*h+1])
        A=splu(K[keep][:,keep],permc_spec='MMD_AT_PLUS_A',diag_pivot_thresh=0,options={'SymmetricMode':True})
        u.reshape(x.size,-1)[keep]=A.solve(f[keep])
        Z=np.column_stack([np.tile(np.eye(3),(len(x),1))]+[np.cross(d,x-x.mean(0)).ravel() for d in np.eye(3)])
        r=u.reshape(x.size,-1)
        r-=Z@np.linalg.lstsq(Z,r,rcond=None)[0]
    err=(K@u.reshape(x.size,-1)-f)
    rel=np.linalg.norm(err[ids],axis=0)/np.linalg.norm(f[ids],axis=0)
    balance=np.linalg.norm(err.reshape(F.shape)[fix].sum(0)+F.sum(0),axis=0)
    assert np.max(rel)<1.e-4 and np.max(balance)<.001,(rel,balance)
    vm=[]
    for U in u.transpose(2,0,1):
        J=U[el].transpose(0,2,1)@g
        dev=MU*(J+J.transpose(0,2,1)-2/3*J.trace(axis1=1,axis2=2)[:,None,None]*np.eye(3))
        vm.append(np.sqrt(1.5*(dev**2).sum((1,2))))
    return np.array(vm).T,u,vol,rel,balance

def seats(x,el):
    # Area-weighted load application to surface nodes.
    f=el[:,[[0,1,2],[0,3,1],[0,2,3],[1,3,2]]].reshape(-1,3)
    ids,ct=np.unique(np.sort(f,axis=1),axis=0,return_counts=True)
    f=ids[ct==1]
    p=x[f]
    a=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2
    return np.bincount(f.ravel(),np.repeat(a/3,3),minlength=len(x))

def weighted(area,mask):
    w=area*mask
    assert (w>0).sum()>=3,('load area',np.count_nonzero(w))
    return w/w.sum()
def load3(w,f):
    return w[:,None,None]*f*np.eye(3)
