"""Short closed-mode load transfer. No joint scaling, no changes to docking pose."""
from common5 import *
from scipy.interpolate import CubicSpline
from scipy.integrate import cumulative_trapezoid

# Yaw from +Z toward +X, rotation half-range and lateral bank in degrees.
CONFIG={'11':(63.5,10.,0.), '273':(72.75,7.,0.), '30':(80.5,15.,.8),
        '27':(2.,5.,0.),'280':(5.5,5.,0.)}
SUB=16

def mass_samples(m):
    # Same material point on each triangle at rest and in the open pose.
    # Surface distribution and two vertical reweightings, not measured mass.
    c=[]; y=[]; mass=[]
    for p,(v,_,_), (w,_,_) in zip(m.parts,m.pose(1),m.pose(88)):
        b=v[p['f']]
        c.append(b.mean(1)-C)
        y.append(w[p['f']].mean(1)[:,1])
        mass.append(np.linalg.norm(np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0]),axis=1))
    c=np.vstack(c); y=np.concatenate(y); mass=np.concatenate(mass)
    mid=y.min()+np.ptp(y)*.45
    return np.vstack([np.average(c,axis=0,weights=mass*k) for k in [1,1+(y<mid),1+(y>=mid)]])

def bake(n):
    src=path(n,MODELS)
    m=Rig(src)
    points=m.hull(m.skin({k:v[:1] for k,v in m.raw.items()}),0)-C
    # Bounding set for down vectors within 16 degrees. Never drop a possible support.
    yaw,half,beta=CONFIG[n]
    az=np.deg2rad(yaw)
    D=np.array([np.sin(az),0,np.cos(az)])
    A=np.cross(D,[0,1,0])
    pts=points[points[:,1]<-120]
    assert np.linalg.norm(points,axis=1).max()<175
    def orientation(theta,b):
        return R.from_rotvec(np.deg2rad(b)[:,None]*D)*R.from_rotvec(-np.deg2rad(theta)[:,None]*A)
    def floor(q):
        return np.concatenate([(-pts @ r[:,1].T).max(0) for r in np.array_split(q.as_matrix(),16)])
    deg=np.linspace(-half,half,round(half*80)+1)
    rot=orientation(deg,np.full(len(deg),beta))
    h=floor(rot)
    assert h.min()>157 # 120*cos(16°)+sqrt(175²-120²)*sin(16°) < 151 mm
    base=rot.as_matrix()
    # Roll path integrates the local contact velocity. Table is single-valued both ways.
    rows=[]; along=[]; across=[]
    for start in range(0,len(deg),48):
        section=base[start:start+48]
        down=-pts@section[:,1].T
        L=pts@(A@section).T
        contact=pts[down.argmax(0)]
        velo=np.cross(section@A,(section@contact[:,:,None])[:,:,0])
        along.extend(velo@D)
        across.extend(velo@A)
        for i in range(len(section)):
            row=[]
            for band in (.05,.10):
                lat=L[down[:,i]>=down[:,i].max()-band,i]
                row.append([lat.min(),lat.max()])
            rows.append(row)
    bands=np.array(rows)
    def integral(v):
        p=cumulative_trapezoid(v,np.deg2rad(deg),initial=0)
        return p-p[len(p)//2]
    travel=integral(along); side=integral(across)
    centers=mass_samples(m)
    # Geometric hypotheses only: no internal ballast has been added or animated.
    expected=(base@centers.T).transpose(0,2,1)@A
    delta=np.zeros_like(expected)
    if n=='11':delta[:]=-5.
    if n=='30':
        adjustment=CubicSpline(np.arange(-15,16,5),[.3126,.0258,-.296,.0671,.2917,-.0265,-.3069],bc_type='natural')(deg)
        delta[:]=np.array([8.6514,13.4836,4.5129])+adjustment[:,None]
    def margins(d):
        lo=bands[:,:,0,None];hi=bands[:,:,1,None]
        g=d[:,None,:]
        v=np.minimum(g-lo,hi-g)
        return [dict(minimum=round(float(k.min()),5),outside=int(np.sum(k.min(1)<0)),
                     byDistribution=k.min(0).round(5).tolist()) for k in v.transpose(1,0,2)]
    report=dict(yaw=yaw,half=half,bank=beta,count=len(h),heightSpan=float(np.ptp(h)),
                extremes=[float(travel[0]),float(travel[-1])],lateralSpan=float(np.ptp(side)),
                center=centers.round(6).tolist(),fixed=margins(expected),shifted=margins(expected+delta),
                bands=[.05,.10],centerOnly=margins(expected*0))
    t=np.arange(72*SUB+1)/SUB
    press=curve(t/12)*curve((72-t)/12)
    angle=half*(curve((t-12)/12)-2*curve((t-24)/24)+curve((t-48)/12))
    q=orientation(angle,press*beta)
    low=floor(q)
    y=low+(174.7-low)*(1-press)
    center=y[:,None]*[0,1,0]+np.interp(angle,deg,travel)[:,None]*D+np.interp(angle,deg,side)[:,None]*A
    offset=center-q.apply(C)
    # The same root-only world transform is projected onto hips for the embedded clip.
    file=File(src)
    file.doc['animations']=[a for a in file.doc['animations'] if a['name']!='CoreBalance']
    clip=dict(name='CoreBalance',channels=[],samplers=[])
    clock=file.put(t/24,bounds=True)
    one=file.put([0.],bounds=True)
    def channel(j,prop,v):
        clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=j,path=prop)))
        clip['samplers'].append(dict(input=clock if len(v)>1 else one,output=file.put(v),interpolation='LINEAR'))
    for (j,prop),v in m.raw.items():
        if j!=m.root:channel(j,prop,v[:1])
    def root(prop,default):
        key=(m.root,prop)
        return m.raw[key][0] if key in m.raw else m.nodes[m.root].get(prop,default)
    channel(m.root,'translation',(q.apply(np.asarray(root('translation',[0.,0.,0.]))*1000)+offset)/1000)
    channel(m.root,'rotation',(q*R.from_quat(root('rotation',[0,0,0,1]))).as_quat())
    file.doc['animations'].append(clip)
    file.write(src)
    uid=digest(src)
    old=read(name(n,'surface'));old.update(trial=uid,deploySource=digest(path(n,OUT.parent/'Deploy-35/Models')) if n=='280' else digest(ground(n)))
    save(name(n,'surface'),old)
    save(name(n,'balance'),dict(model='7274IS'+n,trial=uid,fps=24,sub=SUB,
        position=(offset*[-.001,.001,.001]).round(10).ravel().tolist(),
        rotation=(q.as_quat()*[1,-1,-1,1]).round(10).ravel().tolist()))
    save(OUT/f'support-{n}.json',dict(trial=uid,**report))
    print(n,uid[:12],np.ptp(h).round(4),travel[[0,-1]].round(4),report['fixed'][1],report['shifted'][1],flush=True)

if __name__=='__main__':
    for n in sys.argv[1:] or IDS:bake(n)
