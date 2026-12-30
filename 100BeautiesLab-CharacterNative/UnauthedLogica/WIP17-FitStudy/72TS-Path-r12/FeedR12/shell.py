"""Check the closed surface and bound every changed face against both tracks. mm."""
import sys,json
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
W=HERE.parent.parent
sys.path.insert(0,str(W/'72TS-ArmoredVRM-r07'))
import h_rig as h

def closed(src):
    g,b=h.unpack(src)
    paths=h.paths(g,b)
    assert set(g['nodes'][0]['children'])==set(range(1,len(g['nodes'])))
    assert abs(h.mat(g['nodes'][0]['rotation'])[0]-h.C.T).max()<1e-6
    data={}
    for n in g['nodes'][1:]:
        name=n['name']
        assert 'scale' not in n and 'matrix' not in n
        def get(key,default):
            if (name,key) not in paths:return np.asarray(n.get(key,default),float)
            t,x,m=paths[name,key]
            assert t[0]>=0 and m=='STEP' and np.array_equal(x[0],x[-1]),(name,key)
            return x[0].astype(float)
        rot=h.mat(get('rotation',[0,0,0,1]))[0]
        offset=get('translation',[0,0,0])*1000-[0,0,174.7]
        data[name]=np.vstack([v.astype(float)[f] for v,f,p in h.mesh(g,b,n)])@rot.T*1000+offset
    return data

def clearance(dock):
    g,b=h.unpack(dock)
    names=h.names(g)
    p=h.paths(g,b)
    body='Dock__Body'
    core='Transfer__Core'
    def parent(n):
        return g['nodes'][h.parent_of(g)[names[n]]]['name']
    assert parent(core)==parent('Ramp__Slide')==body and parent('Ramp__Leaf')=='Ramp__Slide'
    def track(n,key='translation'):
        t,x,m=p[n,key]
        assert m=='LINEAR'
        return t.astype(float),x.astype(float)
    result={}
    for side in ['-1','1']:
        for rail in [False,True]:
            src='Ramp__Slide' if rail else 'Feed__'+side+'_3'
            n=('Support__' if rail else 'Follower__')+side
            assert parent(n)==('Ramp__Leaf' if rail else src) and parent(src)==body
            for name in (src,n,core,'Ramp__Leaf'):
                item=g['nodes'][names[name]]
                assert not {'scale','matrix'}.intersection(item)
                if name not in (core,'Ramp__Leaf'):
                    assert 'rotation' not in item and (name,'rotation') not in p
                if name=='Ramp__Leaf':
                    assert 'translation' not in item and (name,'translation') not in p
            tq,q=track('Ramp__Leaf','rotation')
            assert np.all(q[:,1:3]==0) and np.all(np.sum(q[1:]*q[:-1],1)>0)
            ts=np.unique(np.concatenate([tq]+[track(a)[0] for a in [core,src,n]]))
            if rail:
                wide=np.where(np.diff(ts)>.01)[0]
                ts=np.unique(np.r_[ts,(ts[wide,None]+np.diff(ts)[wide,None]*np.arange(1,64)/64).ravel()])
            def at(a):
                t,v=track(a)
                return 1000*np.stack([np.interp(ts,t,c) for c in v.T],axis=1)
            u=at(core)-at(src)
            # In the leaf basis each component has interpolation error at most
            # (theta^2 max|u| + 2 |theta| |du|)/8 on one key interval.
            if rail:
                a=np.interp(ts,tq,2*np.unwrap(np.arctan2(q[:,0],q[:,3])))
                da=abs(np.diff(a))
                length=np.linalg.norm(u,axis=1)
                bound=(da**2*np.maximum(length[1:],length[:-1])+2*da*np.linalg.norm(np.diff(u,axis=0),axis=1))/8
                x,y,z=u.T
                u=np.column_stack([x,y*np.cos(a)+z*np.sin(a),z*np.cos(a)-y*np.sin(a)])
            else:bound=np.zeros(len(ts)-1)
            u-=at(n)
            # Every triangle is inside its primitive box. Enclose each
            # centre segment by its endpoint box plus the rotation bound.
            low=np.minimum(u[:-1],u[1:])
            high=np.maximum(u[:-1],u[1:])
            dist=[]
            for v,f,prim in h.mesh(g,b,g['nodes'][names[n]]):
                v=v.astype(float)*1000
                gap=np.maximum(0,np.maximum(v.min(0)-high,low-v.max(0)))
                dist.append(np.linalg.norm(gap,axis=1)-bound)
            z=np.min(dist,axis=0)
            i=z.argmin()
            result[n]=dict(intervals=len(z),minimum_radius=float(z[i]),frame_range=(ts[i:i+2]*24).tolist())
    return result

if __name__=='__main__':
    old=W/'72TS4060-Armor-r11/72TS4060-Armor-r11.glb'
    if not old.exists():old=W.parents[2]/'.cache/72TS-VRM-r11/peer-0f587fd4'/old.parent.name/old.name
    new=Path(sys.argv[1]) if len(sys.argv)>1 else W/'72TS4060-Armor-r12/72TS4060-Armor-r12.glb'
    dock=W/'72TS4060-BodyDock-r12/4060/dock.glb'
    record=h.read(HERE.parent/'Feed/4060-aa368ddf.json')
    assert h.sha(dock)==record['glb'] and h.sha(old).startswith('9f24b01e1330') and h.sha(new).startswith('b6fb8d849bfe')
    limits=clearance(dock)
    print(limits,flush=True)
    a,b=closed(old),closed(new)
    assert a.keys()<=b.keys()
    delta=max(float(abs(a[n]-b[n]).max()) for n in a)
    added={n:float(np.linalg.norm(b[n],axis=2).max()) for n in b.keys()-a.keys()}
    owner=max(added,key=added.get)
    for v in limits.values():v['reserve']=v['minimum_radius']-added[owner]
    report=dict(old=h.sha(old),new=h.sha(new),dock=h.sha(dock),armed_vrm=record['vrm'],
        same_parts=len(a),same_faces=sum(map(len,a.values())),max_component_mm=delta,
        added_parts=len(added),added_faces=sum(len(b[n]) for n in added),
        added_max_radius=added[owner],outermost=owner,contact_bounds=limits)
    print(report)
    assert delta==0 and min(v['reserve'] for v in limits.values())>.001
    with (HERE/'4060-b6fb8d84.json').open('x',encoding='utf8') as out:
        json.dump(report,out,indent=2,allow_nan=False)
        out.write('\n')
