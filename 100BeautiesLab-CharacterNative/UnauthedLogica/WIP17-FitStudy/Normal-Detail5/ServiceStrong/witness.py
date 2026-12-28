"""Independent section bound, clearance checks, and rejection tests for local repairs."""
from analysis import *
import fcl
def capacity(a,s):
    # At the lower notch every path in group_a crosses two square returns.
    # Verify a superset of the full 10 mm slab, including all triangle interiors.
    g=group_a(a,s)
    yc=a.mesh('Shoe door sleeve '+s+' 383').bounds[:,1].mean()+1.1
    zc=-71.1
    parts=[]
    for k in g:
        m=a.mesh(k)
        if m.bounds[0,1]>yc+5 or m.bounds[1,1]<yc-5:continue
        slab=tm.creation.box([400,10,400]).apply_translation([0,yc,0])
        cut=tm.boolean.intersection([m,slab])
        if cut.is_empty:continue
        assert cut.is_volume and abs(cut.volume-160)<.02 and max(abs(cut.vertices[:,2]-zc))<2.001
        assert cut.extents[0]<4.002
        parts.append((k,cut.bounds[:,0].mean()))
    assert len(parts)==2
    F=UNITS[a.n]*G*1.5
    # Divergence-free test field. See README for its derivation.
    def bound(side):
        return 2*(2/np.sqrt(3)*side**3/4+(3/10)/np.sqrt(12)*side**4/12)
    work=F*(90-yc)
    from scipy.optimize import brentq
    need=brentq(lambda w:122.5*bound(w)-work,4,20)
    row=dict(**a.label,side=s,cut_y_mm=yc,force_N=F,min_work_Nmm=work,
             limit_work_Nmm=122.5*bound(4.002),lower_bound_MPa=work/bound(4.002),
             upper_SF=245*bound(4.002)/work,min_square_side_mm=need)
    return row,parts

def collision_objects(m):
    cm=tm.collision.CollisionManager()
    cm.add_object('m',m)
    return cm

def clearance(a,s):
    with np.load(CACHE/f'{a.tag()}-{s}.npz') as obj:
        x,t,u=obj['x'],obj['t'],obj['u']
    # Compare the same tetrahedral boundary in both states; require an initially
    # clear triangle pair also on the original VRM. Neighbours held in F1 pose.
    f=t[:,[[0,1,2],[0,3,1],[0,2,3],[1,3,2]]].reshape(-1,3)
    face,ct=np.unique(np.sort(f,axis=1),axis=0,return_counts=True)
    f=face[ct==1]
    keys=group_a(a,s)
    ref=collision_objects(tm.Trimesh(x,f,process=False))
    orig=collision_objects(tm.util.concatenate([a.mesh(k) for k in keys]))
    rows=[]
    nearest=[]
    for k in a.p:
        if a.bone(k)==a.bone(keys[0]):continue
        m=a.mesh(k)
        lo,hi=m.bounds
        if (lo>x.max(0)+3).any() or (hi<x.min(0)-3).any():continue
        if orig.in_collision_single(m) or ref.in_collision_single(m):continue
        gap=orig.min_distance_single(m)
        if not .0001<gap<3:continue
        d,pair=ref.min_distance_single(m,return_data=True)
        if d<.0001:continue
        j=pair.index('m')
        tri=f[j]
        b=tm.triangles.points_to_barycentric(x[tri][None],pair.point('m')[None])[0]
        normal=(pair.point('__external')-pair.point('m'))/d
        movement=np.einsum('j,jik,i->k',b,u[tri],normal)
        nearest.append((k,gap,d,movement))
    for j in range(3):
        for sign in [-1,1]:
            if not nearest:continue
            k,gap,d,motion=max(nearest,key=lambda e:sign*e[3][j]/e[2])
            part=a.mesh(k)
            shift=u[:,:,j]*sign
            hit=[]
            for scale in [.001,.005,.01,.02,.05,.1,.25,.5,1.]:
                if abs(motion[j])*scale<.5*d:continue
                if collision_objects(part).in_collision_single(tm.Trimesh(x+scale*shift,f,process=False)):
                    hit.append(scale);break
            rows.append(dict(**a.label,side=s,case='A'+'XYZ'[j],sign=sign,nearby=len(nearest),other=k,
                    original_gap_mm=gap,mesh_gap_mm=d,normal_motion_mm=sign*motion[j],
                    first_test_hit_fraction=hit[0] if hit else None))
    return rows

def test_candidate(a,s,key,kind,modified,local=None):
    """Stop once a *new* pair/time is found. Exact F1/88/118/205 first."""
    original=a.mesh(key)
    before,after=[fcl.CollisionObject(tm.collision.mesh_to_BVH(m)) for m in (original,modified)]
    row=dict(**a.label,side=s,part=key,trial=kind,tested_volume_mm3=modified.volume-original.volume)
    if local:
        peers=[local]
    else:
        peers=[k for k in a.p if a.bone(k)!=a.bone(key)]
    mf=modified.bounds
    frames=T if local else np.arange(1,205.01,.25)
    ids=np.searchsorted(T,frames)
    frameset=[1.,88.,118.,205.,4.,6.,35.,60.,80.,2.,3.,5.]
    rel={}
    for k in peers:
        bone=a.bone(k)
        if bone not in rel:rel[bone]=a.relative(k,key)
    req=fcl.CollisionRequest(num_max_contacts=1)
    def at(k,i):
        M=rel[a.bone(k)][i]
        obj.setTransform(fcl.Transform(M[:3,:3],M[:3,3]))
        return bool(fcl.collide(after,obj,req,fcl.CollisionResult())) and not fcl.collide(before,obj,req,fcl.CollisionResult())
    for k in peers:
        m=a.mesh(k)
        z=rel[a.bone(k)][ids]
        cn=points(m.bounds.mean(0)[None,:],z)[:,0,:]
        ext=abs(z[:,:3,:3])@(m.extents/2)
        ok=((cn+ext>=mf[0])&(cn-ext<=mf[1])).all(1)
        if not ok.any():continue
        obj=fcl.CollisionObject(tm.collision.mesh_to_BVH(m))
        test=list(dict.fromkeys([int(np.searchsorted(frames,v)) for v in frameset]+np.where(ok)[0].tolist()))
        i=next((i for i in test if ok[i] and at(k,ids[i])),None)
        if i is not None:
            row.update(reject_pair=k,frame=frames[i],samples=len(frames),
                       extra_for_pair=sum(at(k,j) for j in ids[ok]))
            return row
    row.update(reject_pair=None,frame=None,samples=len(frames),extra_for_pair=0)
    return row
def union(x,y):return tm.boolean.union([x,y])
def repairs(a,s,parts):
    rows=[]
    if a.n!='30':
        y=a.mesh('Shoe door sleeve '+s+' 383').bounds[:,1].mean()+1.1
        for k,x in parts:
            for size in (8.,10.,12.):
                piece=tm.creation.box([size,15.2,size]).apply_translation([x,y,-71.1])
                rows.append(test_candidate(a,s,k,f'bridge_{size:g}',union(a.mesh(k),piece)))
        for lv in a.levels:
            tag=s+' '+lv
            key='Shoe rod sleeve '+tag
            m=a.mesh(key)
            z=m.bounds[1,2]
            center=m.bounds.mean(0)
            slab=tm.creation.box([40,40,1.]).apply_translation([*center[:2],z-.5])
            end=tm.boolean.intersection([m,slab])
            v=end.vertices.copy()
            v[:,2]=z-.1+8.2*(1+v[:,2]-z)
            piece=tm.Trimesh(v,end.faces,process=False)
            rows.append(test_candidate(a,s,key,'sleeve_front_8.1',union(m,piece)))
    else:
        for lv in a.levels:
            tag=s+' '+lv
            key='Rail door rod '+tag
            m=a.mesh(key)
            ctr=m.bounds.mean(0)
            plate='EdgeRod'+s+lv+' plate'
            # The pin crosses the original 0.03 mm air gap.
            pin=tm.creation.cylinder(radius=1.8,height=.2,sections=24).apply_translation([*ctr[:2],m.bounds[0,2]-.015])
            rows.append(test_candidate(a,s,key,'tenon',union(m,pin),plate))
            if lv=='490':
                for length in [1.,3.,6.1]:
                    v=m.vertices.copy()
                    v[v[:,2]>ctr[2],2]+=length
                    q=tm.Trimesh(v,m.faces,process=False)
                    rows.append(test_candidate(a,s,key,f'lengthen_{length:g}',q))
    return rows
if __name__=='__main__':
    sections=[];trials=[];gaps=[]
    for n in UNITS:
        for ed in ['ServiceFit','ServiceDrive']:
            a=Unit(n,ed)
            for s in 'LR':
                if ed=='ServiceFit':
                    parts=[]
                    if n!='30':
                        row,parts=capacity(a,s)
                        sections.append(row)
                    tests=repairs(a,s,parts)
                    trials+=tests
                    print(n,s,[(t['trial'],t['reject_pair'],t['extra_for_pair']) for t in tests],flush=True)
                gaps+=clearance(a,s)
                print(a.tag(),s,'gap witnesses',len(gaps),flush=True)
    table(HERE/'section_bound.csv',sections)
    table(HERE/'repair_trials.csv',trials)
    table(HERE/'clearance.csv',gaps)
