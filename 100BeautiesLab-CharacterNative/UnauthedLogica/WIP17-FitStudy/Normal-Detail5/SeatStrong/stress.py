"""Paired, fully integrated hexahedra. See METHOD.md for the predeclared load paths."""
from seat import *
from form import lid,LIDS
from hex8 import solve
from bending import centred
from lite import force

def weights(t):
    return np.diff(t,prepend=t[0],append=t[-1]).reshape(-1).repeat(2)[1:-1].reshape(-1,2).sum(1)/2

def plate(a,k,F,level):
    # Intrinsic coordinates: +x from the support to the outer edge, y through thickness.
    shape=a.mesh(k)
    v=shape.vertices.copy()
    if ' R' in k:v[:,0]*=-1
    v-=v.min(0)
    w,h,L=v.max(0)
    assert np.allclose([w,h,L],[22,2.6,156],atol=.0001)
    nx,ny,nz=[(10,2,5),(15,3,8),(20,4,12),(25,5,16),(30,6,20)][level]
    z=np.r_[np.linspace(0,15,nz+1)[:-1],np.linspace(15,34,21)[:-1],np.linspace(34,L,6*nz+1)]
    pts=v[v[:,0]>5][:,[2,0]]
    edge=np.interp(z,*pts[np.argsort(pts[:,0])].T)
    y=np.linspace(0,h,ny+1)
    grid=np.stack(np.broadcast_arrays(np.linspace(0,1,nx+1)[:,None,None]*edge[None,None,:],
                     y[None,:,None],z[None,None,:]),axis=-1)
    fixed=np.zeros(grid.shape,bool);fixed[0]=True
    f=np.zeros((*grid.shape,2))
    f[-1]=np.outer(weights(y),weights(z))[:,:,None,None]*np.eye(3)[:,:2]*F/(h*L)
    assert np.allclose(f.sum((0,1,2)),F*np.eye(3)[:,:2])
    def zone(p,j):return dict(peak=p[:,0]>1.,corner=(p[:,2]<=38)&(p[:,0]>=w-7))
    r=solve(grid,f,fixed,['B_X','B_Y'],zone)
    r.update(corner_MPa=max(t['corner'] for t in r['cases']),coordinates='from inner, lower, rear; X outwards')
    assert abs(r['volume_mm3']/shape.volume-1)<.0001,(k,r['volume_mm3'],shape.volume)
    return r

def disk(vertices,n):
    # Exactly reproduce the 16-sided cross section. A square transfinite grid
    # follows four consecutive edges per boundary instead of a singular centre fan.
    angle=np.arctan2(vertices[:,1],vertices[:,0])
    corners=np.array([vertices[np.argmax(np.cos(angle-j*np.pi/8))] for j in range(16)])
    assert len(np.unique(corners,axis=0))==16
    def arc(i,d):
        w=np.linspace(0,4,n+1)
        pp=corners[(i+np.arange(5)*d)%16]
        return np.stack([np.interp(w,np.arange(5),p) for p in pp.T],1)
    i,j=np.linspace(0,1,n+1)[:,None,None],np.linspace(0,1,n+1)[None,:,None]
    a,b,c,d=corners[[10,14,2,6]]
    return (1-i)*arc(10,-1)+i*arc(14,1)+(1-j)*arc(10,1)[:,None]+j*arc(6,-1)[:,None]-(
           (1-i)*((1-j)*a+j*d)+i*((1-j)*b+j*c))

def bar(a,s,k,F,level):
    m=a.mesh(k)
    u=m.bounds.mean(0)
    low,high=m.bounds[:,2]
    bore=a.mesh('Shoe door sleeve '+s+' 490').bounds[:,2].mean()
    L=14.
    n,sub=[(4,5),(8,8),(12,12),(16,16)][level]
    cross=disk(m.vertices[m.vertices[:,2]<low+.0001,:2]-u[:2],n)
    assert len(m.vertices)==32
    z=np.r_[np.linspace(low,bore-7,sub*4+1)[:-1],np.linspace(bore-7,bore+7,sub*2+1)[:-1],
            np.linspace(bore+7,high,sub*2+1)]
    grid=np.empty((n+1,n+1,len(z),3))
    grid[:,:,:,:2]=cross[:,:,None,:]
    grid[:,:,:,2]=z[None,None,:]-bore
    fixed=np.zeros(grid.shape,bool)
    # Six rigid modes only. Equilibrium checked including all six gauge DOF.
    fixed[n//2,n//2,0]=True
    fixed[n//2,n//2,-1,:2]=True
    fixed[-1,n//2,0,1]=True
    # Distribute end-face force by nodal tributary area.
    faces=np.zeros((n+1,n+1))
    area=np.zeros((n,n))
    for a0,b0 in [((1,0),(1,1)),((1,1),(0,1))]:
        A,B=[cross[i:i+n,j:j+n]-cross[:-1,:-1] for i,j in (a0,b0)]
        area+=abs(A[:,:,0]*B[:,:,1]-A[:,:,1]*B[:,:,0])/2
    for i in [0,1]:
        for j in [0,1]:faces[i:i+n,j:j+n]+=area/4
    endw=faces/faces.sum()
    # Edge lengths supply tributary areas on each bearing land.
    line=np.zeros_like(faces)
    for i in (0,-1):
        for x,y in [(line[i,:],cross[i,:]),(line[:,i],cross[:,i])]:
            d=np.linalg.norm(np.diff(y,axis=0),axis=1)/2
            x[:-1]+=d;x[1:]+=d
    v=grid.reshape(-1,3)
    names=[];loads=[];tips=[]
    for axis in (0,1):
        for end,name in [(0,'rear'),(-1,'tip')]:
            w=np.zeros(grid.shape[:-1]);w[:,:,end]=endw
            w=centred(v,w.ravel(),[1-axis],[0.])
            at=w@v[:,2]
            f=w.copy()
            stations=np.array([-3.5,3.5])
            shares=np.linalg.solve(np.array([[1.,1.],stations]),[1.,at])
            for station,alpha in zip(stations,shares):
                axial=np.zeros(len(z))
                ids=np.where(abs(z-bore-station)<=3.5+1.e-6)[0]
                axial[ids]=weights(z[ids])
                weights3=line[:,:,None]*axial
                # Same projected bore sector and reaction centre as ServiceStrong.
                sign=np.sign(alpha)*(-1 if s=='R' and axis==0 else 1)
                mask=(sign*v[:,axis]>1.75)
                t=centred(v,weights3.ravel()*mask,[1-axis,2],[0.,station])
                f-=alpha*t
            load=f[:,None]*np.eye(3)[axis]*F
            if s=='R' and axis==0:load*=-1
            assert np.linalg.norm(load.sum(0))<1.e-7 and np.linalg.norm(np.cross(v,load).sum(0))<1.e-6
            loads.append(load);names.append('B_'+name+'_'+'XY'[axis]);tips.append(at)
    def zone(p,j):return dict(peak=abs(p[:,2]-tips[j])>1.4)
    r=solve(grid,np.stack(loads,2),fixed,names,zone,True)
    assert abs(r['volume_mm3']/m.volume-1)<.0001
    r['coordinates']='F1 relative to bore centre'
    return r

def run(folder,levels):
    old,new=unit(),unit(folder)
    geometry=read(folder/'geometry.json')
    assert geometry['sha']==new.r.sha
    dst=folder/'stress.json'
    data=read(dst) if dst.exists() else dict(source=HASH,sha=new.r.sha,protocol=sha(OUT/'METHOD.md'),rows=[])
    assert data['sha']==new.r.sha and data['protocol']==sha(OUT/'METHOD.md')
    for i in levels:
        for side in 'LR':
            F=geometry['loads'][side][0]['B_N']
            keys=[lid(side,0),lid(side,1)]
            if i<=2:keys.insert(0,rod(side,490))
            for k in keys:
                for edition,a in [('ServiceLite',old),('SeatStrong',new)]:
                    if any((t['level'],t['part'],t['edition'])==(i,k,edition) for t in data['rows']):continue
                    r=bar(a,side,k,F,i) if k.startswith('Rail') else plate(a,k,F,i)
                    r.update(level=i,part=k,edition=edition,force_N=F,peak_at_Drive_B_MPa=r['peak_MPa']*force('30',side)/F)
                    data['rows'].append(r)
                    print(i,k,edition,r['cells'],round(r['peak_MPa'],6),round(r.get('corner_MPa',0),6),flush=True)
                    log(dst,data)
if __name__=='__main__':run(WORK/sys.argv[1],[int(v) for v in sys.argv[2:]] or [0,1,2,3])
