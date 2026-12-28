"""Kinematic witnesses, inertial loads, axial coverage and bearing estimates."""
from model import *
from scipy.spatial import ConvexHull
import math
def moving(a,s):
    bones=['Door '+t+' '+s for t in ('A','B','hinge','carriage')]
    return [k for k in a.p if a.r.nodes[a.bone(k)]['name'] in bones]
def inertia(a,s):
    rows=[]
    for k in moving(a,s):
        m=a.mesh(k)
        closed=m.is_watertight and m.is_winding_consistent and abs(m.volume)>1e-8
        vol=abs(m.volume) if closed else 1.5*m.area
        kg=vol*2.7e-6
        x=m.vertices
        if np.linalg.matrix_rank(x-x[0])==3:x=x[ConvexHull(x).vertices]
        # Norm of any affine motion difference is convex. Extremes occur on the hull.
        def peak(t):
            ids=np.searchsorted(T,t)
            acc=np.diff(a.matrices(k)[ids],2,axis=0)[:,:3,:]*(24/(t[1]-t[0]))**2/1000
            y=np.linalg.norm(points(x,acc),axis=-1)
            i,j=np.unravel_index(y.argmax(),y.shape)
            return float(y[i,j]),t[i+1],x[j].round(5).tolist()
        g,t,pos=peak(np.arange(1,206))
        q,f,_=peak(np.arange(1,205.01,.25))
        rows.append(dict(**a.label,side=s,part=k,bone=a.r.nodes[a.bone(k)]['name'],
                    method='volume' if closed else 'area*1.5',kg=kg,amax24_m_s2=g,F24=t,pointF1_mm=pos,amax96_m_s2=q,F96=f))
    return rows
def distance(x,y):
    cm=tm.collision.CollisionManager()
    cm.add_object('a',x)
    return float(cm.min_distance_single(y))
def overlap(a,s,lv,load):
    tag=s+' '+lv
    rod='Rail door rod '+tag
    sock='Shoe rod sleeve '+tag
    door='Shoe door sleeve '+tag
    m,w=a.mesh(rod),a.mesh(sock)
    b=a.relative(rod,sock)
    assert abs(b[:,:3,:3]-np.eye(3)).max()<1.e-6
    assert abs(b[:,:2,3]).max()<.0001
    lo,hi=m.bounds[:,2,None]+b[:,2,3]
    z=a.mesh(door).bounds[:,2].mean()
    base=np.minimum(hi,z+7)-np.maximum(lo,z-7)
    span=np.minimum(hi,w.bounds[1,2])-np.maximum(lo,w.bounds[0,2])
    idx=int(span.argmin())
    u=m.vertices[:,:2]
    diameter=max(np.linalg.norm(j-u,axis=1).max() for j in u)
    radial=distance(m,w)
    res=dict(**a.label,side=s,level=lv,D_mm=diameter,F1_bore_mm=base[0],F1_all_mm=span[0],
             minF=T[idx],travel_mm=np.ptp(b[:,2,3]),worst_signed_mm=span[idx],
             min_bore_mm=max(0.,base.min()),min_all_mm=max(0.,span.min()),min_ratio=max(0.,span.min())/diameter,
             below_D=int((span<diameter).sum()),zero_samples=int((span<=0).sum()),
             first_zero=T[np.argmax(span<=0)] if min(span)<=0 else None,
             last_zero=T[np.where(span<=0)[0][-1]] if min(span)<=0 else None,
             radial_min_F1_mm=radial,**load)
    if a.n=='30':
        plate='EdgeRod'+s+lv+' plate'
        arm='Shoe hinge arm '+tag
        assert a.bone(plate)==a.bone(rod)==a.bone(arm)
        res.update(plate_gap_mm=distance(m,a.mesh(plate)),arm_gap_mm=distance(m,a.mesh(arm)),
                   end_axial_gap_mm=m.bounds[0,2]-a.mesh(plate).bounds[1,2])
    else:
        arm='Shoe hinge arm '+tag
        rear=max(0.,diameter-span[idx])
        # The swept axial continuation of the stock profile must occupy this volume.
        # Uniform extrusion of original 14 mm section, sampled just inside its flat end.
        slab=tm.creation.box([40,40,1.]).apply_translation([*w.bounds.mean(0)[:2],w.bounds[1,2]-.5])
        land=tm.boolean.intersection([w,slab])
        v=land.vertices.copy()
        v[:,2]=w.bounds[1,2]+rear*(1+v[:,2]-w.bounds[1,2])
        ext=tm.Trimesh(v,land.faces,process=False)
        reach=a.mesh(arm).copy().apply_transform(b[idx])
        assert ext.is_volume and reach.is_volume
        hit=tm.boolean.intersection([ext,reach])
        res.update(required_front_mm=rear,front_extension_arm_mm3=max(0.,hit.volume))
    # Projected bearing load and tilt sensitivity only, not a Hertz or contact FE value.
    for name,length in [('F1',base[0]),('minimum',base.min()),('total_F1',span[0])]:
        res[name+'_projected_MPa']=load['B_N']/(diameter*length) if length>0 else None
        res[name+'_angle_deg']=math.degrees(math.atan(2*radial/length)) if length>0 else None
    return res
def run(a):
    inertia_rows=[]; records=[]
    for s in 'LR':
        rows=inertia(a,s)
        inertia_rows+=rows
        mass=sum(r['kg'] for r in rows)
        worst=max(rows,key=lambda v:v['amax24_m_s2'])
        am=worst['amax24_m_s2']
        a96=max(r['amax96_m_s2'] for r in rows)
        load=dict(kg_side=mass,peak24_m_s2=am,at_frame=worst['F24'],at_part=worst['part'],
                  B_N=3*mass*(G+am),peak96_m_s2=a96,B96_N=3*mass*(G+a96))
        for lv in a.levels:
            r=overlap(a,s,lv,load)
            records.append(r)
            print(a.tag(),s,lv,*[round(r.get(k) or 0,5) for k in ('F1_bore_mm','worst_signed_mm','radial_min_F1_mm','plate_gap_mm','front_extension_arm_mm3','B_N','B96_N')],flush=True)
    return inertia_rows,records
if __name__=='__main__':
    loads=[]; gaps=[]
    for n in UNITS:
        for ed in ('ServiceDrive','ServiceFit'):
            x,y=run(Unit(n,ed))
            loads+=x; gaps+=y
    table(HERE/'mass.csv',loads)
    table(HERE/'bearings.csv',gaps)
