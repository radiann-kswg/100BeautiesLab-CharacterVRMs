"""Compare rigid support envelopes and the endpoints of two virtual profiles."""
from fit import *
import hashlib

def sample(points,labels,tilt):
    # Orthogonal projection onto each plane's normal (center to ground).
    th=np.deg2rad(np.arange(720)/2)
    beta=np.deg2rad(tilt)
    normals=np.column_stack([np.cos(beta)*np.sin(th),-np.cos(beta)*np.cos(th),np.full_like(th,np.sin(beta))])
    h=points@normals.T
    top=h.max(0)
    tag=np.asarray(['lamp' in x for x in labels])
    is_port=np.asarray(['port under' in x for x in labels])
    hit=h[tag].max(0)
    opposite=np.minimum(h[points[:,2]>.01].max(0),h[points[:,2]<-.01].max(0))
    return {'tilt_deg':tilt,'lamp_leads':int((top-hit<=1e-6).sum()),
        'lamp_margin_mm':round(float((top-hit).min()),6),
        'port_margin_mm':round(float((top-h[is_port].max(0)).min()),6),
        'paired_within_0.1mm':int((top-opposite<=.1).sum())},top

def profile(doc,k):
    items=doc['base']+([] if k=='base' else doc[k])
    a=np.array([p[3:] for p in items])
    labels=[p[0] for p in items]
    h=ConvexHull(a[:,:2])
    path=a[h.vertices,:2]
    lengths=np.linalg.norm(np.roll(path,-1,axis=0)-path,axis=1)
    rmax=np.linalg.norm(path,axis=1).max()
    rmin=-h.equations[:,2].max()
    tilt=[]
    for beta in [0,-1,1,-2,2,-5,5]:
        measurement,y=sample(a,labels,beta)
        if beta==0:series=y
        tilt.append(measurement)
    return {'R3_mm':round(float(np.linalg.norm(a,axis=1).max()),6),
            'range_mm':np.round([rmin,rmax],6).tolist(),'variation_mm':round(float(rmax-rmin),6),
            'max_projected_step_mm':round(float(lengths.max()),6),
            'owners':sorted({labels[i] for i in h.vertices}),'sweep720':tilt},series

def crosses(u,v,tri):
    # Finite segment vs. triangles. Does not detect coplanar overlap or full containment.
    a,b,c=tri.transpose(1,0,2)
    d=v-u
    normal=np.cross(d,c-a)
    det=((b-a)*normal).sum(1)
    f=np.divide(1.,det,out=np.zeros_like(det),where=abs(det)>1e-9)
    h=u-a
    r=f*(h*normal).sum(1)
    w=np.cross(h,b-a)
    s=f*(w@d)
    t=f*((c-a)*w).sum(1)
    return ((abs(det)>1e-9)&(r>=0)&(s>=0)&(r+s<=1)&(t>0)&(t<1)).any()

def dock(parts,t,P,info,k):
    dockparts={nm:xyz(v,t[87,j])[f] for nm,j,v,f in parts if 'dock port under' in nm or 'hip drive' in nm}
    assert len(dockparts)==6
    reports=[]
    for lift in [0.,24.]:
        collisions=[]
        allpts=[]
        for side in 'LR':
            rows=np.array(info[k]['pieces']['keel'+side]['F88_theta_xyz_mm'])
            lanes=2 if k=='B' else 1
            for lane in range(lanes):
                strand=rows[lane::lanes]
                v=strand[:,1:]+[0,lift,0]
                allpts.extend(v)
                for idx,(p,q) in enumerate(zip(v,v[1:])):
                    for nm,tri in dockparts.items():
                        if (np.minimum(p,q)>tri.max((0,1))).any() or (np.maximum(p,q)<tri.min((0,1))).any():continue
                        if crosses(p,q,tri):
                            collisions.append([side,lane,*strand[idx:idx+2,0],nm])
        allpts=np.array(allpts)
        clearances={nm:float(np.maximum(tri.min((0,1))-allpts.max(0),
            allpts.min(0)-tri.max((0,1))).max().round(5)) for nm,tri in dockparts.items()}
        reports.append(dict(keel_y_retract_mm=10+lift,hits=collisions,
            AABB_max_axis_gap_mm=clearances,outside=int(errors(P,allpts)[:,0].sum())))
    return reports

def audit(n):
    doc,P,m,t,p=init(n)
    endpoint=json.loads((here/(n+'-F88.json')).read_bytes())
    assert doc['source']['sha256']==endpoint['sourceSHA256']
    report={'source':doc['source']['source'],'sha256':doc['source']['sha256'],
            'gpu':ctx.info['GL_RENDERER'],'files':{f:hashlib.sha256((here/f).read_bytes()).hexdigest() for f in [n+'.json',n+'-F88.json']}}
    curves={}
    for k in ['base','A','B']:
        out,y=profile(doc,k)
        if k!='base':
            assert not endpoint[k]['parked']['outside_silhouette']
            out['F88_keel']=dock(p,t,P,endpoint,k)
            assert out['F88_keel'][0]['hits']
            lifted=out['F88_keel'][1]
            assert not lifted['hits'] and min(lifted['AABB_max_axis_gap_mm'].values())>0 and not lifted['outside']
        report[k]=out;curves[k]=y
        print(n,k,out['variation_mm'],out['max_projected_step_mm'],out['sweep720'][0], [r['hits'] for r in out.get('F88_keel',[])])
    assert report['B']['variation_mm']<report['A']['variation_mm']<report['base']['variation_mm']
    return report,curves

if __name__=='__main__':
    reports={}
    for n in ['181','381']:
        reports[n],curves=audit(n)
    (here/'metrics.json').write_text(json.dumps(reports,indent=2)+'\n',encoding='utf8')
