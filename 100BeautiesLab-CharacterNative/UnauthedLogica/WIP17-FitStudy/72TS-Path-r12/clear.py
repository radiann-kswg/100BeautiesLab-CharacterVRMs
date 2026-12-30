"""r12 combined trajectory. Check all H triangles while rolling, all STEP states at the hold."""
import sys,json,csv,io
from pathlib import Path
from types import SimpleNamespace
import numpy as np

HERE=Path(__file__).resolve().parent
W=HERE.parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(HERE),str(W/'72TS-Path-r11')]
from dock_read import CORE,h
from measure import query,runlength
import transfer_gpu as gpu
from controller import timeline
from retreat12 import apply,BALL
from floor12 import certify
from subkeys12 import refine


class Study:
    def __init__(self,path,k,preview):
        self.k=k
        self.sha=h.sha(path)
        g,b=h.unpack(path)
        self.g=g
        self.b=b
        self.orig=h.paths(g,b)
        self.inputs=dict(ball=BALL[k])
        self.tracks={}
        self.extended={}
        for key,(times,x,mode) in self.orig.items():
            base=(np.arange(601)/24).astype('f')
            if len(times)!=601:
                self.extended[str(key)]=len(times)
                ids=np.searchsorted(times,base)
                assert np.array_equal(times[ids],base),key
                x=x[ids]
            else:assert np.array_equal(times,base)
            assert np.array_equal(x,x[::-1]),key
            self.tracks[key]=(x,mode)
        if preview:
            apply(self)
            self.tracks={key:(x.astype('f'),mode) for key,(x,mode) in self.tracks.items()}
            key=(CORE,'translation')
            self.orig[key]=(*refine(k,self.orig[key][0],self.tracks[key][0]),'LINEAR')
        else:
            inputs=h.read(path.with_name('build.json'))['inputs']
            assert inputs['retreat']==h.sha(HERE/(k+'-roll.csv'))
            assert inputs['ball']==BALL[k]
        self.p={}
        self.r={}
        self.tri={}
        def walk(i,parent):
            obj=g['nodes'][i]
            n=h.clean(obj['name'])
            assert n not in self.p and not {'skin','scale','matrix'}.intersection(obj)
            def channel(prop,default):
                return np.broadcast_to(np.asarray(self.tracks.get((n,prop),(obj.get(prop,default),))[0],float),(601,len(default)))
            p=channel('translation',[0,0,0])*1000
            r=h.mat(channel('rotation',[0,0,0,1]))
            if parent is None:
                assert n=='H' and abs(r-h.C.T).max()<1.e-6
                p=p@h.C.T
                r=r@h.C
            else:
                p=self.p[parent]+np.einsum('tij,tj->ti',self.r[parent],p)
                r=self.r[parent]@r
            self.p[n],self.r[n]=p,r
            if 'mesh' in obj:
                self.tri[n]=np.vstack([v[f] for v,f,m in h.mesh(g,b,obj)]).astype(float)*1000
            for j in obj.get('children',[]):walk(j,n)
        walk(0,None)
        assert len(g['nodes'])==len(self.p)
        self.center=self.p[CORE]
        self.radius=float(np.linalg.norm(self.tri[CORE],axis=2).max())
        assert self.radius<175
        assert np.array_equal(self.center,self.center[::-1])
        for n in self.p:
            if n!=CORE:
                assert abs(self.p[n][266:335]-self.p[n][300]).max()<.0001,n
                assert abs(self.r[n][266:335]-self.r[n][300]).max()<1.e-6,n
        assert abs(self.r[CORE][300]-np.eye(3)).max()<1.e-6
        assert abs(self.center[296:305]-self.center[300]).max()<.0001
        self.axis=0 if k=='4030' else 1
        self.roll=certify(self,self.orig[CORE,'translation'])
        self.deviation=max(r['center_chord_error'] for r in self.roll.values())
        print(k,'roll',self.roll,flush=True)
        for (n,prop),(ts,x,mode) in self.orig.items():
            if n==CORE or len(x)==601:continue
            m=(ts>266/24)&(ts<334/24)
            assert abs(x[m]-x[m][0]).max()<1.e-6


def separation(d):
    # The H is motionless throughout the roll. For all straight GLB center
    # segments, use a circumsphere to bound every orientation, even between keys.
    center=d.center[266:297]
    seg=np.stack([center[:-1],center[1:]],axis=1)
    floor=np.full(len(seg),np.inf)
    critical=['']*len(seg)
    far=(-np.inf,None)
    records={}
    for n,t in d.tri.items():
        if n==CORE:continue
        hull=t@d.r[n][300].T+d.p[n][300]
        peak=float(hull[:,:,d.axis].max())
        if peak>far[0]:far=(peak,n)
        box=np.maximum(0.,np.maximum(hull.min((0,1))-center.max(0),center.min(0)-hull.max((0,1))))
        if np.linalg.norm(box)>300:continue
        dist=query(hull,seg)-d.deviation
        if dist.min()<300:
            records[n]=[int(dist.argmin())+266,float(dist.min()-175.)]
        for i in np.flatnonzero(dist<floor):critical[i]=n
        floor=np.minimum(floor,dist)
    assert floor.min()>175.
    return dict(closest=critical[int(floor.argmin())],segment_start=int(floor.argmin())+266,
                min_R175=float(floor.min()-175.),nearest_by_node=records,
                farthest_component=far[1],extent=far[0]),floor,critical


def ground(d):
    v=d.tri[CORE].reshape(-1,3)
    tf=np.concatenate([d.center[:,None,:],d.r[CORE].transpose(0,2,1)],1)
    a,_=gpu.transform({CORE:(v,np.arange(len(v)).reshape(-1,3))},tf[:,None,:,:])
    z=a[:,0,2]
    assert abs(z[266:335]).max()<.001
    assert abs(z-z[::-1]).max()<.001
    assert z.min()>-.001
    return dict(touch=runlength(abs(z)<.001),min_z=float(z.min()),peak_abs_rolling=float(abs(z[266:335]).max())),z


def normal(d,src,extent):
    # Every STEP state is included, even when two channels use different times.
    g,b=h.unpack(src)
    paths=h.paths(g,b)
    assert set(g['nodes'][0]['children'])==set(range(1,len(g['nodes'])))
    assert abs(h.mat(g['nodes'][0]['rotation'])[0]-h.C.T).max()<1.e-6
    assert 'translation' not in g['nodes'][0]
    times=np.unique(np.concatenate([t for t,_,_ in paths.values()]))
    points={}
    world=h.world(g)
    dropped={}
    low=np.full(len(times),np.inf)
    owner=None
    for i,n in enumerate(g['nodes'][1:],1):
        name=h.clean(n['name'])
        assert not {'scale','matrix','skin'}.intersection(n)
        def get(key,default):
            if (name,key) in paths:
                t,x,m=paths[name,key]
                assert m=='STEP'
                return x[np.maximum(0,np.searchsorted(t,times,'right')-1)].astype(float)
            return np.broadcast_to(n.get(key,default),(len(times),len(default)))
        p=get('translation',[0,0,0])*1000
        r=h.mat(get('rotation',[0,0,0,1]))
        assert abs(p[0]-p[-1]).max()<.0001 and abs(r[0]-r[-1]).max()<1.e-6
        radius=0.
        for v,f,m in h.mesh(g,b,n):
            M=h.C@world[i,:3]
            closed=(v.astype(float)@M[:,:3].T+M[:,3])*1000-[0,0,174.7]
            lost=h.collapsed((closed*.001).astype('f'),f)
            if lost.any():dropped[name]=dropped.get(name,0)+int(lost.sum())
            v=v.astype(float)*1000
            radius=max(radius,float(np.linalg.norm(v,axis=1).max()))
            tri=v[f]@r[0].T+p[0]-[0,0,174.7]
            points.setdefault(m['material'],[]).append(tri[~lost])
        bound=d.center[300,d.axis]+p[:,d.axis]-radius-extent
        if bound.min()<low.min():owner=name
        low=np.minimum(low,bound)
    assert low.min()>0
    obj=d.g['nodes'][h.names(d.g)[CORE]]
    maximum=0.
    count=0
    for v,f,m in h.mesh(d.g,d.b,obj):
        actual=v[f].astype(float)*1000
        source=np.vstack(points.pop(m['material']))
        assert actual.shape==source.shape,(m['material'],actual.shape,source.shape)
        maximum=max(maximum,float(abs(actual-source).max()))
        count+=len(f)
    assert maximum<.001 and not points
    return dict(sha=h.sha(src),times=len(times),end=float(times[-1]),triangles=count,collapsed=dropped,
                clearance_lower=float(low.min()),nearest=owner,time=float(times[int(low.argmin())]),
                closed_max_component_error=maximum)


def save(path,text):
    if not path.exists():
        with path.open('xb') as f:f.write(text.encode())
    assert path.read_bytes()==text.encode(),path


def verify_vrm(d,path):
    doc,buf=h.unpack(path)
    assert doc['animations'][0]['name']=='CoreDeploy'
    clips=h.paths(dict(doc,animations=doc['animations'][:1]),buf)
    for prop in ('translation','rotation'):
        key=(CORE,prop)
        assert all(np.array_equal(a,b) for a,b in zip(clips[key],d.orig[key]))
    times,positions,_=clips[CORE,'translation']
    point=positions.astype(float)
    parents=h.parent_of(doc)
    core=h.names(doc)[CORE]
    parent=core
    while parent in parents:
        parent=parents[parent]
        n=doc['nodes'][parent]
        key=h.clean(n['name'])
        assert not {'scale','matrix'}.intersection(n) and (key,'rotation') not in clips
        r=h.mat(n.get('rotation',[0,0,0,1]))[0]
        t=n.get('translation',[0,0,0])
        if (key,'translation') in clips:
            tm,x,mode=clips[key,'translation']
            assert mode=='LINEAR'
            t=np.stack([np.interp(times,tm,a) for a in x.T],1)
        point=point@r.T+t
    base=(np.arange(601)/24).astype('f')
    offset=d.center-d.tracks[CORE,'translation'][0].astype(float)*1000
    expected=np.stack([np.interp(times,base,a) for a in offset.T],1)+positions.astype(float)*1000
    err=float(abs(point@h.C.T*1000-expected).max())
    assert err<.001,err
    active=kept=0
    for n in doc['nodes']:
        if 'skin' not in n or core not in doc['skins'][n['skin']]['joints']:continue
        joint=doc['skins'][n['skin']]['joints'].index(core)
        for _,f,p in h.mesh(doc,buf,n):
            a=p['attributes']
            assert np.all(h.array(doc,buf,a['WEIGHTS_0'])[:,0]==1)
            mask=h.array(doc,buf,a['JOINTS_0'])[:,0][f]==joint
            assert np.all(mask.all(1)==mask.any(1))
            count=int(mask[:,0].sum())
            active+=count
            kept+=len(f)-count
    assert active>0
    return dict(sha=h.sha(path),keys=len(times),max_center_error=err,core_faces=active,retained_in_same_skins=kept)


def run(root,mode,k):
    path=root/k/'dock.glb'
    d=Study(path,k,mode=='preview')
    hit,z=ground(d)
    gap,mins,names=separation(d)
    print(k,'ground',hit,'closest',gap['closest'],gap['min_R175'],'center',d.center[300],flush=True)
    src=W/'72TS-ArmorCore-r11'/k/'CoreDeploy.glb'
    norm=normal(d,src,gap['extent'])
    print(k,'normal',norm,flush=True)
    a=d.center
    distance=float(a[300,d.axis]-a[266,d.axis])
    assert abs(distance-np.loadtxt(HERE/(k+'-roll.csv'),delimiter=',',skiprows=1)[-1,2])<.001
    out=dict(model=k,mode=mode,source=d.sha,route=h.sha(HERE/(k+'-roll.csv')),hook=h.sha(HERE/'retreat12.py'),
             device=gpu.dev,extra_keys=d.extended,ground=hit,continuous_ground=d.roll,closed_radius=d.radius,roll=gap,normal=norm,
             center_landed=a[266].tolist(),center_clear=a[300].tolist(),distance=distance,
             return_error=float(abs(a-a[::-1]).max()),H_triangles=sum(map(len,d.tri.values()))-len(d.tri[CORE]))
    if mode=='check':
        out['vrm']=verify_vrm(d,path.with_name('72TS'+k+'-Armored-WIP.vrm'))
        print('VRM',out['vrm'],flush=True)
    assert min(x['continuous_lower'] for x in d.roll.values())>-.001
    assert max(x['continuous_upper'] for x in d.roll.values())<.001
    assert np.max(abs(d.center[266:297]-d.center[266:297][0]),axis=0)[1-d.axis]<.001
    text=io.StringIO()
    rows=csv.writer(text,lineterminator='\n')
    rows.writerow(['dock_frame','world_X_mm','world_Y_mm','world_Z_mm','bottom_mm','next_segment_R175_lower_mm','closest'])
    for i in range(601):
        j=min(i,599-i)-266
        entry=[mins[j]-175,names[j]] if 0<=j<30 else ['','']
        rows.writerow([i,*a[i],z[i],*entry])
    prefix=k+'-'+mode+'-'+d.sha[:8]
    save(HERE/(prefix+'.json'),json.dumps(out,indent=2,allow_nan=False)+'\n')
    save(HERE/(prefix+'.csv'),text.getvalue())
    save(HERE/(prefix+'-control.csv'),timeline(k,a[300]))


if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    mode,root,*units=sys.argv[sys.argv.index('--')+1:]
    for k in units:run(Path(root),mode,k)
