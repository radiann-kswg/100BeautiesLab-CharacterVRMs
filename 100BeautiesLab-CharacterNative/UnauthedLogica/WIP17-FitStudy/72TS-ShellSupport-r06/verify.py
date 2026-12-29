"""Read back the actual millimetre projections of the articulated r06 GLBs."""
from assemble import HERE,NORMAL,SOURCES,array,files,load,read,sha
import json
import numpy as np
from scipy.spatial.transform import Rotation

# Supporting planes of the split shells. XY is the floor, the stroke is along X.
params={'4030':(22.,252.),'4052':(-23.,272.),'4060':(90.,320.)}
origin=np.array([0.,0.,174.7])
tol=0.0002
def norm(a):
    return np.linalg.norm(a,axis=-1)
def floor_radius(tri):
    # Minimum projection on a unit vector is a lower bound for the radius
    # of all convex combinations of a triangle's vertices.
    d=tri.mean(1)
    d=d/norm(d)[:,None]
    return np.einsum('ijk,ik->ij',tri,d).min()
def trajectories(g,b,frames):
    nodes=g['nodes'];a,=g['animations']
    pos=np.tile(np.array([n.get('translation',[0,0,0]) for n in nodes]),(len(frames),1,1))
    rot=np.tile(np.array([n.get('rotation',[0,0,0,1]) for n in nodes]),(len(frames),1,1))
    for ch in a['channels']:
        t=ch['target'];i=t['node'];s=a['samplers'][ch['sampler']]
        ts=array(g,b,s['input']).ravel()
        assert np.all(np.diff(ts)>0) and ts[0]>=0
        x=array(g,b,s['output'])
        assert len(ts)==len(x) and np.isfinite(x).all()
        if s['interpolation']=='STEP':
            assert np.array_equal(x[np.maximum(0,np.searchsorted(ts,np.arange(969)/96,side='right')-1)],x[np.maximum(0,np.searchsorted(ts,np.arange(968,-1,-1)/96,side='right')-1)])
        assert np.max(abs(x[0]-nodes[i][t['path']]))<1e-7
        if s['interpolation']=='LINEAR':
            assert t['path']=='translation' and np.array_equal(frames,ts)
            pos[:,i]=x
        else:
            assert s['interpolation']=='STEP' and t['path'] in ('translation','rotation')
            idx=np.maximum(0,np.searchsorted(ts,frames,side='right')-1)
            (pos if t['path']=='translation' else rot)[:,i]=x[idx]
            assert np.array_equal(x[idx],x[idx[::-1]]),nodes[i]['name']
    return pos*1000,rot
def validate(tag):
    k=tag[:4];drive=tag.endswith('-drive')
    source,ext,dest=files(tag);g,b=load(dest);src,bin0=load(source)
    n=g['nodes'];names=[o['name'] for o in n];count=len(src['nodes'])
    assert len(n)==count+40 and set(n[0]['children'])==set(range(1,len(n)))
    assert all(not (set(o)&{'scale','matrix','children'}) for o in n[1:])
    assert n[0]['rotation']==src['nodes'][0]['rotation']
    assert n[0]['extras']['normal']==sha(source) and n[0]['extras']['shell']==sha(ext)
    assert b.startswith(bin0) and g['accessors'][:len(src['accessors'])]==src['accessors']
    for m,old in zip(g['meshes'],src['meshes']):
        assert m['primitives']==old['primitives']
    a,=g['animations'];old,=src['animations']
    paths={(c['target']['node'],c['target']['path']) for c in old['channels']}
    assert a['channels'][:len(old['channels'])]==old['channels']
    for s,o in zip(a['samplers'],old['samplers']):
        assert s['output']==o['output'] and s['interpolation']==o['interpolation']
        if not drive:
            f=array(g,b,s['input']).ravel()
            idx=np.searchsorted(f,(19+np.arange(205))/24,side='right')-1
            assert np.array_equal(np.maximum(0,idx),np.arange(205))
    angle,stroke=params[k];basis=Rotation.from_euler('z',angle,degrees=True).as_matrix()
    # Every distinct STEP state, including all 1/4-frame shell poses.
    frames=(np.arange(175)/8 if drive else np.r_[np.arange(76)/4,19+np.arange(205),223+np.arange(1,77)/4]/24)
    p,q=trajectories(g,b,frames)
    p=p@basis
    def verts(i):
        m=g['meshes'][n[i]['mesh']]
        ids={pr['attributes']['POSITION'] for pr in m['primitives']}
        assert len(ids)==1
        return array(g,b,ids.pop()).astype(float)*1000
    def mesh(i):
        return verts(i)@basis
    half=names.index('Shell__1')
    travel=p[:,half,0]
    assert abs(travel.max()-stroke)<tol and abs(p[:,half,1:]).max()<tol
    if not drive:
        assert (np.diff(travel[:77])>0).all() and travel[0]==0
        assert abs(travel[76:-76]-stroke).max()<tol
        for poses in [p,q]:
            assert (poses[:77,1:count]==poses[0,1:count]).all()
    for i,base in enumerate(src['nodes'][1:],1):
        assert n[i]['mesh']==base['mesh'] and n[i]['name']==base['name'].replace('/','__')
        for path in ('translation','rotation'):
            if (i,path) not in paths:assert n[i][path]==base[path]
    assert (q[:,count:]==[0,0,0,1]).all()
    # The complete interior is parked during shell travel. The rail and shoe
    # always stay in a lateral strip starting at |x|=7.45, z=4..9.7.
    shellR=0.;safe=1e6;hole=1e6;lap=1e6;seat=1e6;railR=0.
    for s in [-1,1]:
        i=names.index('Shell__'+str(s))
        assert abs(p[:,i]-np.c_[s*travel,travel*0,travel*0]).max()<tol
        v=mesh(i);v[:,0]*=s
        assert v[:,0].min()>-tol and v[:,2].min()>0
        shellR=max(shellR,norm(v-origin).max())
        for pr in g['meshes'][n[i]['mesh']]['primitives']:
            tri=v[array(g,b,pr['indices']).reshape(-1,3)]
            if pr['material']==15:
                lug=tri.reshape(-1,3)
                assert lug[:,0].min()>41.4 and lug[:,0].max()<44.51 and abs(lug[:,1]).max()<3 and lug[:,2].min()>4
                assert abs(lug[:,2].max()-9.4)<tol
            else:
                safe=min(safe,floor_radius(tri-origin))
                low=tri[tri[:,:,2].min(1)<4+tol,:,:2]
                if len(low):hole=min(hole,floor_radius(low))
        for j in range(19):
            i=names.index('ShellRail__%d__%02d'%(s,j))
            x=mesh(i)+p[0,i];x[:,0]=s*x[:,0]-travel[0]*j/18
            assert abs(s*(p[:,i,0]-p[0,i,0])-(travel-travel[0])*j/18).max()<tol
            assert abs(p[:,i,1]).max()<tol and np.ptp(p[:,i,2])<tol
            lo=x.min(0);hi=x.max(0)
            assert abs(lo[0]-7.45)<tol and abs(lo[1]+3)<tol and abs(hi[1]-3)<tol
            assert abs(lo[2]-(4+j*.3))<tol and abs(hi[2]-(4.3+j*.3))<tol
            railR=max(railR,norm(x-origin).max())
            if j:lap=min(lap,tip-7.45-stroke/18)
            tip=hi[0]
            if j<18:seat=min(seat,lug[:,0].min()-tip)
            else:assert tip>44.5
    assert railR<safe and shellR<=175 and min(lap,seat)>0 and hole>9
    inner=0.;pad=0.;rail=1e6;gap=1e6;floor=1e6
    # Conservative oriented boxes in the shell basis at every archived pose.
    # For feed segments the rotation is fixed. If the supporting side changes,
    # test the swept box instead of checking just the segment endpoints.
    closest={}
    for i in range(1,count):
        name=names[i];v=verts(i)
        R=Rotation.from_quat(q[:,i]).as_matrix().transpose(0,2,1)@basis
        c=p[:,i]
        if not drive:
            radius=norm(v@R[0]+c[0]-origin).max()
            if name=='Landing__pad':pad=radius
            else:inner=max(inner,radius)
        if name in ('Landing__pad','Landing__post'):
            assert np.ptp(c,axis=0).max()<tol and np.ptp(R,axis=0).max()<tol
            x=v@R[0]+c[0]
            disk=name=='Landing__pad'
            assert abs(norm(x[:,:2]).max()-(9 if disk else 7))<tol
            assert abs(x[:,2].min()-(0 if disk else 4))<tol
            assert abs(x[:,2].max()-(4 if disk else 45))<tol
            if not disk and 7.45-norm(x[:,:2]).max()<rail:
                rail=7.45-norm(x[:,:2]).max();closest['rail']=name
            continue
        mid=(v.max(0)+v.min(0))/2
        center=c+mid@R
        extent=np.ptp(v,axis=0)*.5@abs(R)
        lo=center-extent;hi=center+extent
        if drive:
            assert np.ptp(R,axis=0).max()<tol
            lo=np.minimum(lo[:-1],lo[1:]);hi=np.maximum(hi[:-1],hi[1:])
        cross=stroke-np.maximum(-lo[:,0],hi[:,0])
        bridge=np.maximum.reduce([lo[:,2]-9.7,lo[:,1]-3,-3-hi[:,1],7.45-np.maximum(-lo[:,0],hi[:,0])])
        if cross.min()<gap:gap=cross.min();closest['opening']=name
        if bridge.min()<rail:rail=bridge.min();closest['rail']=name
        floor=min(floor,lo[:,2].min())
    print(tag,'skin',safe,'pad/port',pad,hole,'rail',rail,'open',gap,'floor',floor,closest,flush=True)
    assert gap>tol and rail>tol and floor>=-tol
    if not drive:assert 0<pad<=175 and 0<inner<safe
    tris=sum(g['accessors'][pr['indices']]['count']//3 for m in g['meshes'] for pr in m['primitives'])
    return dict(file=dest.name,sha256=sha(dest),parts=len(n)-1,triangles=tris,source=sha(source),external=sha(ext),
       samples=len(frames),closed_radius=None if drive else max(pad,inner,shellR,railR),interior_R=None if drive else inner,
       cavity=safe,closed_margin=None if drive else safe-inner,minimum_open_gap=gap,
       guide_gap=rail,min_guide_lap=lap,seat_margin=seat,port_margin=hole-9,closest=closest,
       shell_R=shellR,guide_R=railR,ground_lower_bound=floor)
if __name__=='__main__':
    out=[validate(tag) for tag in SOURCES]
    (HERE/'results.json').write_text(json.dumps(out,indent=2,ensure_ascii=False)+'\n','utf-8')
