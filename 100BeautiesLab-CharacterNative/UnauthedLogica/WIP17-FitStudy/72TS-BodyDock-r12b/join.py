"""Add the stowed arms to the full H payload. Do not change the approved r12 trajectory."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'72TS-BodyDock-r12'
sys.path.insert(0,str(OLD))
from assemble import *
from scipy.spatial import ConvexHull

def first(g,b):
    return h.paths(dict(g,animations=g['animations'][:1]),b)

def pin(path,expected):
    assert h.sha(path)==expected,path
    return expected

def shapes(g,b):
    return {pr['material']:(v[f],pr) for v,f,pr in h.mesh(g,b,g['nodes'][h.names(g)[CORE]])}

def compare(k,old,new,count):
    a,b=h.unpack(old);g,u=h.unpack(new)
    assert h.names(a)==h.names(g)
    assert a['materials']==g['materials']
    before=first(a,b);after=first(g,u)
    assert before.keys()==after.keys()
    for key,(t,p,m) in before.items():
        y,v,i=after[key]
        assert np.array_equal(t,y) and np.array_equal(p,v) and m==i,key
    assert a['animations'][1:]==g['animations'][1:]
    if old.suffix=='.glb':
        x=shapes(a,b);y=shapes(g,u)
        for mat,(v,pr) in x.items():
            assert np.array_equal(v,y[mat][0][:len(v)]),mat
        arms=np.vstack([v[len(x[mat][0]) if mat in x else 0:] for mat,(v,pr) in y.items()])
        prior=np.vstack([v for v,pr in x.values()]).reshape(-1,3).astype(float)*1000
        R=float(np.linalg.norm(arms.astype(float)*1000,axis=2).max())
        inside=float(-ConvexHull(prior[np.linalg.norm(prior,axis=1)>173.99]).equations[:,3].max())
        assert len(arms)==count and R<inside,(len(arms),count,R,inside)
        for j,node in enumerate(g['nodes']):
            if 'mesh' not in node or node['name']==CORE:continue
            left=list(h.mesh(a,b,a['nodes'][j]));right=list(h.mesh(g,u,node))
            assert len(left)==len(right)
            for (v,f,p),(v1,f1,p1) in zip(left,right):
                assert np.array_equal(v,v1) and np.array_equal(f,f1) and p['material']==p1['material']
        return dict(unchangedTracks=len(before),newFaces=len(arms),armRadiusMm=R,originalHullInradiusMm=inside,
                    coreFaces=sum(len(v) for v,p in y.values()))
    def bound(doc,body):
        faces=0
        for n in doc['nodes']:
            if 'skin' not in n:continue
            joints=doc['skins'][n['skin']]['joints']
            if h.names(doc)[CORE] not in joints:continue
            ix=joints.index(h.names(doc)[CORE])
            for v,f,p in h.mesh(doc,body,n):
                mask=h.array(doc,body,p['attributes']['JOINTS_0'])[:,0]==ix
                assert (mask[f].all(1)==mask[f].any(1)).all()
                faces+=int(mask[f].all(1).sum())
        return faces
    return dict(unchangedTracks=len(before),coreFaces=bound(g,u),oldFaces=bound(a,b))

def build_full(k,out):
    ball=W/'72TS-ArmorCore-r12'/k/'ball.glb'
    normal=W/'72TS-NormalVRM-r12'/k
    source=W/'72TS-NormalVRM-r11'/k/f'72TS{k}-SeatRelease.glb'
    ref=OLD/k
    existing=h.read(ref/'build.json')
    study=h.read(ball.parent/'study.json')
    certified=h.read(ball.parent/'outside.json')
    match=h.read(normal/'support.json')
    assert match['ball']==certified['ball']==study['ball']==h.sha(ball)
    assert match['motion']==study['sha256']==h.sha(ball.with_name('CoreDeploy.glb'))
    assert certified['contacts']==8 and certified['pad_discrepancy_mm']==0 and certified['all_extrema_unchanged']
    assert certified['arm_radius_mm']<certified['reference_sphere_in_hull_mm']
    pin(source,existing['inputs']['seat'])
    pin(ref/'dock.glb',existing['glb'])
    name=f'72TS{k}-Armored-WIP.vrm'
    pin(ref/name,existing['vrm'])
    S=Scene(k,ball)
    assert sum(n['name'].startswith('Arm__') for n in S.ball[0]['nodes'])==match['rigidSupports']
    samples=np.loadtxt(OLD/(k+'-contact.csv'),delimiter=',')
    S.stroke=samples[::DIV,1:]
    armor(S);side_doors(S);seat(S,source)
    # Keep the released path, including the 3 non-uniform samplers.
    a,b=h.unpack(ref/'dock.glb')
    tracks=h.paths(a,b)
    uniform=(np.arange(601)/24).astype('f')
    changes={}
    assert tracks.keys()==S.tracks.keys()
    for key,(t,p,mode) in tracks.items():
        idx=np.searchsorted(t,uniform)
        assert np.array_equal(t[idx],uniform)
        S.tracks[key]=p[idx],mode
        if len(t)>601:
            assert key[1]=='translation'
            changes[key[0]]=t,p
    assert set(changes)==set([CORE,*LOW])
    base=out/'base'/k;dest=out/k
    save(base/'dock.glb',S.finish())
    info=vrm(k,base/'dock.glb',base/name)
    info.update(glb=h.sha(base/'dock.glb'),inputs=S.inputs,ballSource=ball.relative_to(W).as_posix(),stage='r11')
    dump(base/'build.json',info)
    verify.verify(k,out/'base',out/'base')
    results=h.read(base/'verify.json')
    audit={}
    for file in ('dock.glb',name):
        patched=out/'intermediate'/k/file
        patch(base/file,patched,changes,None if file=='dock.glb' else h.sha(dest/'dock.glb'))
        g,b=h.unpack(patched)
        g['asset']['generator']='72TS Body Dock r12b full supports'
        if file==name:g['extensions']['VRMC_vrm']['meta']['version']='WIP-TS-BodyDock-r12b'
        save(dest/file,h.pack(g,bytearray(b)))
        audit[file]=compare(k,ref/file,dest/file,study['counts']['arm_triangles'])
        audit[file]['support']=readback(base/file,dest/file,changes,samples[:,1:])
    assert audit['dock.glb']['support']==audit[name]['support']
    assert audit['dock.glb']['coreFaces']-info['collapsed'].get(CORE,{}).get('total',0)==audit[name]['coreFaces']
    assert audit[name]['coreFaces']-audit[name]['oldFaces']==study['counts']['arm_triangles']
    for file,sha in info['files'].items():
        assert sha==existing['files'][file]
        save(dest/file,(base/file).read_bytes())
    info['inputs'].update(parent=existing['glb'],parentVrm=existing['vrm'],normal=pin(normal/f'72TS{k}-Normal-r12-WIP.vrm',match['vrm']),
        normalMotion=match['motion'],mounts=pin(ball.parent/'mounts.json',match['mounts']),
        surface=h.sha(ball.parent/'outside.json'),contact=h.sha(OLD/(k+'-contact.csv')))
    info.update(stage='r12b',glb=h.sha(dest/'dock.glb'),vrm=h.sha(dest/name),keys=existing['keys'],
                rigidSupports=match['rigidSupports'],panels=match['panels'],transferTriangles=audit[name]['coreFaces'])
    dump(dest/'build.json',info)
    results.update(glb=info['glb'],vrm=info['vrm'],audit=audit)
    dump(dest/'verify.json',results)
    print(k,info['glb'],info['vrm'],info['transferTriangles'],info['triangles'],flush=True)

if __name__=='__main__':
    for k in ('4030','4052'):build_full(k,Path(sys.argv[1]))
