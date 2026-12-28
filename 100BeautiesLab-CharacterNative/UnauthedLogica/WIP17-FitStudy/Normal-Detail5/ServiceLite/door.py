"""Paired door meshes. The two cutouts are material regions in the shared tetrahedral grid."""
from lite import *
from solid import mf,tetgen,inside,solve,seats,weighted,mesh,cKDTree
def doorname(s):return 'Armour back shell A Door A '+s
def asbody(m):return mf.Manifold(mf.Mesh(m.vertices.astype('f4'),m.faces.astype('u4')))
def cutter(s,upper=-139.95):
    # Same convex cutter dimensions as FitBrake/relief.py, in F1 millimetres.
    sign=1 if s=='L' else -1
    shapes=[]
    for h in [-41.65,48.35]:
        ends=[tm.creation.cylinder(radius=.72,height=20,sections=24).apply_translation([sign*71.32,h+2.5*j,-149.95]) for j in (-1,1)]
        bar=tm.creation.box([16,6.44,20]).apply_translation([sign*82,h,-149.95])
        body=tm.util.concatenate(ends+[bar]).convex_hull
        if h>0:body.apply_translation([0,0,upper+139.95])
        shapes.append(body)
    return tm.util.concatenate(shapes)

def partition(ms,s,vol,upper=-139.95):
    union=tm.boolean.union(ms)
    raw=asbody(union).simplify(.035)
    tool=cutter(s,upper)
    chip,kept=raw.split(asbody(tool))
    assert kept.volume()>0 and chip.volume()>0
    meshes=[m.to_mesh() for m in (kept,chip)]
    coords=np.vstack([t.vert_properties[:,:3] for t in meshes])
    v,inv=np.unique(coords,axis=0,return_inverse=True)
    f=inv.ravel()[np.vstack([meshes[0].tri_verts,meshes[1].tri_verts+len(meshes[0].vert_properties)])]
    _,i=np.unique(np.sort(f,axis=1),axis=0,return_index=True)
    t=tetgen.TetGen(v.astype(float),f[i].astype('i4'))
    x,el,*_=t.tetrahedralize(fixedvolume=True,maxvolume=vol,minratio=7.,steinerleft=42000,opt_iterations=2)
    p=x[el];cell=abs(np.linalg.det(p[:,1:]-p[:,:1]))/6
    lost=inside(tool,p.mean(1))
    print(s,len(x),len(el),lost.sum(),cell[lost].sum(),chip.volume(),cell.sum(),union.volume,flush=True)
    assert abs(cell[lost].sum()/chip.volume()-1)<.01
    assert abs(cell.sum()/union.volume-1)<.005
    return x,el,lost

def keys(a,s):
    return [k for k in a.same(doorname(s)) if 'panel' not in k]

def compare(a,b,s,fine,check=False,upper=-139.95):
    ks=keys(a,s); ms=[a.mesh(k) for k in ks]
    ax=a.mesh('Pin hinge pin '+s)
    x,el,lost=partition(ms,s,1.5 if check else (3. if fine else 7.),upper)
    rows=[]
    for cur,keep in [(a,np.ones(len(el),bool)),(b,~lost)]:
        ii,t=np.unique(el[keep].ravel(),return_inverse=True)
        t=t.reshape(-1,4).astype('i4');p=x[ii]
        cells=p[t];mid=cells.mean(1)
        dv=abs(np.linalg.det(cells[:,1:]-cells[:,:1]))/6
        # Restrain the parts of both knuckles situated on the hinge pin.
        fix=inside(ax,p)&np.logical_or.reduce([inside(a.mesh('Pin door knuckle '+s+' '+lv),p) for lv in a.levels])
        assert fix.sum()>=6
        # Full side load, distributed as inertia on the connected door body.
        share=np.bincount(t.ravel(),np.repeat(dv/4,4),minlength=len(p))/dv.sum()
        f=share[:,None,None]*np.eye(3)[:,:2]*force('30',s)
        vm,u,vol,res,bal=solve(p,t,fix,f)
        away=cKDTree(p[fix]).query(mid)[0]>1.
        for k in ks:
            valid=inside(cur.mesh(k),mid)&away
            for where,mask in [('member',valid)]+([('notch',valid&(abs(mid[:,0])>68)&(mid[:,2]<-138)&
                        (np.minimum(abs(mid[:,1]+41.65),abs(mid[:,1]-48.35))<6.5))] if k==ks[0] else []):
                idx=np.flatnonzero(mask)
                assert len(idx)
                i,j=np.unravel_index(vm[idx].argmax(),(len(idx),2))
                rows.append(dict(side=s,part=k,zone=where,mesh='check' if check else ('fine' if fine else 'coarse'),
                         edition=cur.ed,case='B_'+'XY'[j],MPa=vm[idx[i],j],xyz_mm=mid[idx[i]].tolist(),
                         F_N=force('30',s),fixed=int(fix.sum()),elements=len(idx),volume_mm3=dv.sum(),
                         residual=res.max(),imbalance_N=bal.max()))
        print(s,fine,cur.ed,[(v['part'],v['zone'],round(v['MPa'],4)) for v in rows[-6:]],flush=True)
    return rows

if __name__=='__main__':
    a=Source('30',DRIVE);b=Source('30',BRAKE)
    origins('30')
    for s in sys.argv[1:] or 'LR':
        data=compare(a,b,s,False)+compare(a,b,s,True)+compare(a,b,s,True,True)
        log(WORK/f'door-{s}.json',data)
