"""Second order tetrahedra, degree-two exact stiffness and four stress points per cell."""
from machine import *
from solid import LAM,MU,sparse,splu
import inspect
edges=np.array([[0,1],[0,2],[0,3],[1,2],[1,3],[2,3]])
gauss=np.eye(4)/np.sqrt(5)+(1-1/np.sqrt(5))/4
def enrich(x,t):
    pairs,idx=np.unique(np.sort(t[:,edges].reshape(-1,2),axis=1),axis=0,return_inverse=True)
    el=np.c_[t,idx.reshape(-1,6)+len(x)].astype('i4')
    return np.vstack([x,x[pairs].mean(1)]),el
def area10(x,el):
    # A constant traction on a quadratic surface triangle loads the three
    # midside nodes equally (the integrated corner weights vanish).
    faces=el[:,[[0,1,2,4,5,7],[0,1,3,4,6,8],[0,2,3,5,6,9],[1,2,3,7,8,9]]].reshape(-1,6)
    _,i,c=np.unique(np.sort(faces[:,:3],axis=1),axis=0,return_index=True,return_counts=True)
    f=faces[i[c==1]];p=x[f[:,:3]]
    a=np.linalg.norm(np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]),axis=1)/2
    return np.bincount(f[:,3:].ravel(),np.repeat(a/3,3),minlength=len(x))
def stiffness(x,el):
    p=x[el[:,:4]]
    V=p[:,1:]-p[:,:1];vol=abs(np.linalg.det(V))/6
    assert vol.min()>0
    d=np.linalg.inv(V).transpose(0,2,1)
    b=np.concatenate([-d.sum(axis=1,keepdims=True),d],axis=1)
    gradients=[]
    K=sparse.csc_matrix((x.size,x.size))
    i,j=edges.T
    dof=(el[:,:,None]*3+np.arange(3,dtype='i4')).reshape(-1,30)
    row,col=np.broadcast_arrays(dof[:,:,None],dof[:,None,:])
    for l in gauss:
        g=np.concatenate([(4*l-1)[None,:,None]*b,4*(l[i,None]*b[:,j]+l[j,None]*b[:,i])],axis=1)
        assert np.max(abs(g.sum(1)))<1.e-8
        assert np.max(abs(x[el].transpose(0,2,1)@g-np.eye(3)))<1.e-7
        gradients.append(g)
        dot=g@g.transpose(0,2,1)
        part=LAM*g[:,:,None,:,None]*g[:,None,:,None,:]+MU*g[:,:,None,None,:]*g[:,None,:,:,None]
        for axis in range(3):part[:,:,:,axis,axis]+=MU*dot
        part*=vol[:,None,None,None,None]/4
        K+=sparse.coo_matrix((part.transpose(0,1,3,2,4).ravel(),(row.ravel(),col.ravel())),shape=K.shape).tocsc()
        del part
    return K,np.stack(gradients,axis=1),vol

# Reuse the direct solve, rigid support, force equilibrium and Mises calculations.
code=inspect.getsource(solve).replace('elasticity(x,el)','stiffness(x,el)').replace(
    'J=U[el].transpose(0,2,1)@g','J=(U[el].transpose(0,2,1)[:,None]@g).reshape(-1,3,3)')
scope=dict(globals())
exec(code,scope)
# Stress point coordinates, including for peak reports, are actual integration locations.
code=inspect.getsource(stats).replace('x[t[ids[i]]].mean(0)','points[ids[i]]')
exec(code,scope)
def evaluate10(x,t,fixed,load3,masks):
    scope['points']=(gauss@x[t[:,:4]]).reshape(-1,3)
    obj=scope['stats'](x,t,fixed,load3,masks)
    obj['nodes']=len(x)
    for v in obj['data'].values():v['gauss_points']=v.pop('elements')
    return obj
code=inspect.getsource(assembly).replace('p=x[t].mean(1)','x,t=enrich(x,t)\n    p=(gauss@x[t[:,:4]]).reshape(-1,3)')
scope10=dict(globals(),stats=evaluate10,seats=area10)
exec(code,scope10)
test10=scope10['assembly']
def run(n):
    root=CACHE/n/('rim' if n=='280' else 'shoes')
    a,b=source(n),Source(n,root)
    dst,d=start(n,root)
    if 'method' not in d:
        if d['probes']:
            log(HERE/'Trials'/(n+'-linear.json'),d)
            d['probes']={}
            d['assemblies']={}
        d['method']='T10, 4 Gauss points, same support and cutoffs'
    groups=d.setdefault('assemblies',{})
    for s in 'LR':
        F=d['loads'][s]=load(a,s)
        for tag,keys,limits in [('rail',[shoe(s),'Rail rail cross rod '+s+'R'],[1.6,1.,.62,.42,.3]),
                              ('rod',[rod(s,473),'Shoe hinge arm '+s+' 473','Shoe hinge riser '+s+' 473'],[2.6,1.7,1.1,.74,.5])]:
            ref=tag+s
            if d.get('equivalence',{}).get(ref,{}).get('matched'):continue
            rows=groups.setdefault(ref,[])
            for v in limits:
                if len(rows)>=3 and all(d['probes'][k]['test']['convergence'] for k in keys):break
                if any(r['vol']==v for r in rows):continue
                original=test10(a,s,F,keys,v,tag=='rail')
                edited=test10(b,s,F,keys,v,True) if tag=='rail' else original
                rows.append(dict(vol=v,baseline=original,candidate=edited))
                for k in keys:
                    vals=np.array([[r[t]['data'][k]['peak_MPa'] for t in ('baseline','candidate')] for r in rows])
                    result=d['probes'][k]=dict(source=ref)
                    if len(vals)>1:result['test']=check(vals)
                    print(n,k,v,original['nodes'],vals[-1].round(4),result.get('test',{}).get('difference_pct'),flush=True)
                log(dst,d)
if __name__=='__main__':run(sys.argv[1])
