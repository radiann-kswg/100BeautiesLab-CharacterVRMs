"""Paired F1 support cases and CoreDeploy rod cases. No writes to the input files."""
from solid import *
from travel import distance
import time

def group_a(a,s):
    ks=[a.frame(s),'Rail door post '+s,'Rail shoulder arm '+s,'Pin shoulder '+s+' ball a']
    if a.n=='30':
        ks+=['Lid bay wall '+s]+[k for k in a.same(ks[0]) if k.startswith('Pin vent pin')]
    return ks

def join(a,s,kind):
    post=a.mesh('Rail door post '+s)
    face=a.mesh(a.shell(s) if kind=='shell' else 'Shoe rail shoe '+s+'R')
    z=tm.boolean.intersection([post,face])
    bodies=z.split(only_watertight=False)
    upper=[b for b in bodies if b.bounds[1,1]>0]
    land=max(upper,key=lambda b:b.volume)
    return land

def patches(x,area,land):
    # Interpenetrating design solids give a footprint, not an admissible
    # unilateral contact. Use distributed equal and opposite traction probes.
    b=land.bounds
    d=np.linalg.norm(np.maximum(0,np.maximum(b[0]-x,x-b[1])),axis=1)
    radius=max(.15,float(np.partition(d[area>0],5)[5])+.0001)
    return weighted(area,d<=radius),radius

def get_mesh(a,s,group,keys,fine,vol,seed=None):
    ms=[a.mesh(k) for k in keys]
    opts={'tol':.08} if group=='shell' and a.n=='11' and s=='R' else {}
    if group=='column' and a.n in ('27','280') and s=='R':
        opts={'tol':.105,'ratio':5.}
    x,t,v=mesh(ms,vol,seed,**opts)
    return x,t,v,ms

def stats(a,s,group,keys,fine,geom,fix,loads,names,exclude,extra=None):
    x,t,V,ms=geom
    vm,u,vol,res,bal=solve(x,t,fix,loads)
    centers=x[t].mean(1)
    assert abs(vol.sum()/V-1)<.01
    rows=[]
    elem=0
    for key,m in zip(keys,ms):
        mask=inside(m,centers) if len(keys)>1 else np.ones(len(t),bool)
        ids=np.where(mask)[0]
        assert len(ids),key
        elem+=len(ids)
        nd=np.unique(t[ids])
        us=np.linalg.norm(u[nd],axis=1)
        for i,name in enumerate(names):
            ok=ids[~exclude(centers[ids],i)]
            if len(ok):
                peak=ok[vm[ok,i].argmax()]
                stress=float(vm[peak,i])
                pos=centers[peak].round(4).tolist()
            else:stress=None;pos=None
            rows.append(dict(**a.label,side=s,group=group,part=key,changed=key in a.changed,
                         case=name,mesh='fine' if fine else 'coarse',n_nodes=len(x),tetra=len(t),
                         union_mm3=V,mesh_volume_ratio=vol.sum()/V,part_tet=len(ids),assessed=len(ok),
                         resultant_N=float(np.linalg.norm(loads[:,:,i].sum(0))),peak_raw_MPa=vm[ids,i].max(),
                         peak_MPa=stress,peak_xyz_mm=pos,Al_SF=245/stress if stress else None,
                         ABS_SF=40/stress if stress else None,deflection_mm=us[:,i].max(),
                         ABS_deflection_mm=us[:,i].max()*E/2200,relative_residual=res[i],
                         equilibrium_error_N=bal[i],**(extra or {})))
    return rows,u

def support(a,s,group,fine):
    f=UNITS[a.n]*1.5*G
    if group=='column':
        ks=group_a(a,s)
        geom=get_mesh(a,s,group,ks,fine,4. if fine else 10.,bridge_seeds(a,s,fine))
    elif group=='shell':
        ks=[a.shell(s)]
        geom=get_mesh(a,s,group,ks,fine,18. if fine else 55.)
    elif group=='shoe':
        ks=['Shoe rail shoe '+s+'R','Rail rail cross rod '+s+'R']
        geom=get_mesh(a,s,group,ks,fine,.12 if fine else .30)
    x,t,v,ms=geom
    area=seats(x,t)
    y=x[:,1]
    extra={}
    if group=='column':
        fix=y<=-90
        w=weighted(area,(y>=90)&(x[:,2]<-80))
        loads=[load3(w,f)]
        names=['A'+k for k in 'XYZ']
        lands=[]
        for kind in (['shell','shoe'] if a.n in ('27','280') else ['shell']):
            land=join(a,s,kind)
            w,pad=patches(x,area,land)
            extra[kind+'_transfer_xyz']=(w@x).round(5).tolist()
            extra[kind+'_pad_mm']=pad
            extra[kind+'_overlap_mm3']=land.volume
            names+=['transfer_'+kind+'_'+k for k in 'XYZ']
            loads.append(load3(w,f))
            lands.append(land.bounds)
        def exclude(c,i):
            no=c[:,1]<=-85
            if i<3:return no|(c[:,1]>=85)
            b=lands[i//3-1]
            return no|(np.linalg.norm(np.maximum(0,np.maximum(b[0]-c,c-b[1])),axis=1)<5)
    else:
        land=join(a,s,group)
        w,pad=patches(x,area,land)
        extra[group+'_pad_mm']=pad
        extra[group+'_transfer_xyz']=(w@x).round(5).tolist()
        extra[group+'_overlap_mm3']=land.volume
        fix=y<=-90 if group=='shell' else abs(x[:,0])<=abs(x[:,0]).min()+2
        loads=[load3(w,-f)]
        names=['transfer_'+group+'_'+k for k in 'XYZ']
        b=land.bounds
        def exclude(c,i):
            no=c[:,1]<=-85 if group=='shell' else abs(c[:,0])<=abs(x[:,0]).min()+4
            return no|(np.linalg.norm(np.maximum(0,np.maximum(b[0]-c,c-b[1])),axis=1)<(5 if group=='shell' else 1.5))
    rows,u=stats(a,s,group,ks,fine,geom,fix,np.concatenate(loads,axis=2),names,exclude,extra)
    if fine and group=='column':
        # Preserve the post's free displacement for a separate collision recheck.
        np.savez(CACHE/f'{a.tag()}-{s}.npz',x=x,t=t,u=u[:,:,:3])
    return rows

def compute(a,s,group,job):
    file=CACHE/f'{a.tag()}-{s}-{group}.json'
    st=time.time()
    rows=[]
    for fine in (False,True):
        rows+=job(a,s,group,fine)
    save(file,rows)
    print(file.stem,len(rows),round(time.time()-st,2),max(round(r['peak_MPa'] or 0,2) for r in rows),flush=True)
    return rows
if __name__=='__main__':
    import faulthandler
    faulthandler.dump_traceback_later(35)
    n,ed,s,group=sys.argv[1:]
    if group in ['column','shell','shoe']:job=support
    else:
        from bending import bending
        job=bending
    compute(Unit(n,ed),s,group,job)
