"""Paired static comparison with a fixed ServiceStrong load for each side."""
from fixed import *
from solid import mesh,solve,inside,seats,weighted,cKDTree
import stress,door,types,copy
from targets import passage
def load(a,s):
    mass=inertia(a,s)
    return 3*sum(x['kg'] for x in mass)*(model.G+max(x['amax24_m_s2'] for x in mass))
def stats(x,t,fix,F,mask):
    vm,u,vol,res,bal=solve(x,t,fix,F)
    out={}
    for key,b in mask.items():
        ids=np.flatnonzero(b);assert len(ids),key
        i,j=np.unravel_index(vm[ids].argmax(),(len(ids),vm.shape[1]))
        out[key]=dict(peak_MPa=vm[ids[i],j],case='XY'[j],xyz_mm=x[t[ids[i]]].mean(0).tolist(),elements=len(ids))
    return dict(data=out,elements=len(t),volume_mm3=vol.sum(),residual=res.max(),imbalance_N=bal.max(),fixed=int(fix.sum()))
def panels(a,b,k,s,F,vol):
    m=a.mesh(k)
    cutter=passage(a,k,rod(s,490),True)
    cutter=tm.boolean.union([cutter])
    simpl=door.asbody(cutter).simplify(.025).to_mesh()
    cutter=tm.Trimesh(simpl.vert_properties[:,:3],simpl.tri_verts,process=False)
    # Retain ServiceLite's identical chip/retained tetrahedra on either side of the comparison.
    split=types.FunctionType(door.partition.__code__,dict(door.__dict__,cutter=lambda *args:cutter))
    try:
        x,el,lost=split([m],s,vol,-139.95)
    except (RuntimeError,AssertionError,ValueError) as e:
        print('Independent grids at identical resolution',k,str(e)[:90],flush=True)
        x=None
    if x is None:
        new=b.mesh(k).vertices
        centres=new[cKDTree(m.vertices).query(new)[0]>.001]
    else:
        centres=x[el[lost]].mean(1)
    near=cKDTree(centres)
    values=[]
    for u in [a,b]:
        if x is None:
            p,t,_=mesh([u.mesh(k)],vol)
        else:
            keep=np.ones(len(el),bool) if u is a else ~lost
            ix,j=np.unique(el[keep].ravel(),return_inverse=True)
            t=j.reshape(-1,4).astype('i4');p=x[ix]
        cells=p[t];mid=cells.mean(1)
        dv=abs(np.linalg.det(cells[:,1:]-cells[:,:1]))/6
        if 'Cheek' in k:
            end=m.bounds[1,2]
            fix=p[:,2]>=end-2.
            away=mid[:,2]<end-5.
        else:
            fix=inside(a.mesh('Pin shoulder '+s+' ball b'),p)|inside(a.mesh('Shoe cap shoe '+s),p)
            away=cKDTree(p[fix]).query(mid)[0]>3.
        share=np.bincount(t.ravel(),np.repeat(dv/4,4),minlength=len(p))/dv.sum()
        forces=share[:,None,None]*np.eye(3)[:,:2]*F
        assert abs(dv.sum()/u.mesh(k).volume-1)<.005
        values.append(stats(p,t,fix,forces,dict(raw=np.ones(len(mid),bool),member=away,cut=near.query(mid)[0]<4.)))
        values[-1]['paired_grid']=x is not None
    return values

def ends(a,s,F,level):
    k=rod(s,490)
    R=a.relative(k,'Shoe rod sleeve '+s+' 490')
    result={}
    for label,at in [('F1',0),('far',np.argmax(abs(R[:,2,3])))]:
        u=copy.copy(a)
        u.meshes=dict(a.meshes)
        u.meshes[k]=a.mesh(k).copy().apply_translation(R[at,:3,3])
        r=stress.bar(u,s,k,F,level)
        r['frame']=T[at];result[label]=r
    return result

def check(v):
    dif=100*np.abs(v[-1]/v[-2]-1.)
    change=100*(v[-1,1]/v[-1,0]-1)
    return dict(MPa=v.tolist(),difference_pct=dif.tolist(),increase_pct=change.tolist(),
                strength=bool(np.all(change<=5)),convergence=bool(np.all(dif<=10)))
def record(dst,d,label,step,row,extract):
    g=d['probes'].setdefault(label,dict(steps=[],results=[]))
    if step in g['steps']:return
    obj=row()
    g['steps'].append(step);g['results'].append(obj)
    values=np.array([extract(u) for u in g['results']])
    if len(values)>=2:g['test']=check(values)
    print(label,step,values[-1].tolist(),g.get('test',{}).get('difference_pct'),flush=True)
    log(dst,d)
def start(n,folder):
    dst=HERE/(n+'-stress.json')
    d=read(dst) if dst.exists() else dict(source=sha(src(n)),trial=sha(path(n,folder/'Models')),protocol=sha(HERE/'METHOD.md'),loads={},probes={})
    assert (d['source'],d['trial'],d['protocol'])==(sha(src(n)),sha(path(n,folder/'Models')),sha(HERE/'METHOD.md'))
    return dst,d
def paneltest():
    folder=CACHE/'30/caps'
    a=source('30');b=Source('30',folder)
    dst,d=start('30',folder)
    for s in 'LR':
        F=d['loads'][s]=load(a,s)
        for k in ['Armour octagon helmet A Cheek '+s,'Armour L facet cap G035' if s=='L' else 'Armour R facet cap G020']:
            for i in range(3):
                vol=([7.,4.,2.2] if 'Cheek' in k else [36.,21.,12.])[i]
                record(dst,d,k,vol,lambda:panels(a,b,k,s,F,vol),lambda r:[y['data']['member']['peak_MPa'] for y in r])
        for i in range(3):
            record(dst,d,rod(s,490),i,lambda:ends(a,s,F,i),lambda r:[[v['peak_MPa'] for v in r.values()]]*2)
if __name__=='__main__':paneltest()
