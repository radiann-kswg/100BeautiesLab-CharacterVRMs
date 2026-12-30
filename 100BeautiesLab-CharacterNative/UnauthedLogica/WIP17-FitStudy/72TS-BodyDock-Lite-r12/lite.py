"""Stowed, simplified payload. Normal deployment remains a separate model."""
import sys
from pathlib import Path
FULL=Path(__file__).resolve().parent.parent/'72TS-BodyDock-r12b'
sys.path.insert(0,str(FULL))
from join import *

def hull(points):
    x=points.reshape(-1,3)
    x=np.unique(x[np.sum(x*x,axis=1)>.172**2],axis=0)
    ch=ConvexHull(x)
    assert -ch.equations[:,3].max()>.174
    return x[np.sort(ch.vertices)]

def payload_audit(k,src,dest,lite):
    a,b=h.unpack(src/'ball.glb')
    g,u=h.unpack(dest/'dock.glb')
    v,raw=h.unpack(dest/f'72TS{k}-Armored-WIP.vrm')
    old,ob=h.unpack(FULL/k/'dock.glb')
    l=first(old,ob);r=first(g,u)
    assert l.keys()==r.keys() and h.names(old)==h.names(g)
    for key,(t,p,m) in l.items():
        t1,p1,m1=r[key]
        assert m==m1 and np.array_equal(t,t1) and np.array_equal(p,p1),key
    assert g['materials']==old['materials']
    for i,node in enumerate(g['nodes']):
        if 'mesh' not in node or node['name']==CORE:continue
        before=list(h.mesh(old,ob,old['nodes'][i]))
        after=list(h.mesh(g,u,node))
        assert len(before)==len(after)
        for (p0,f0,x),(p1,f1,y) in zip(before,after):
            assert np.array_equal(p0,p1) and np.array_equal(f0,f1) and x['material']==y['material']
    full=np.vstack([p for p,m in shapes(old,ob).values()])
    actual=shapes(g,u)
    outer=hull(full)
    candidate=hull(np.vstack([p for p,m in actual.values()]))
    assert np.array_equal(outer,candidate),(outer.shape,candidate.shape)
    parts=defaultdict(list);labels=defaultdict(list);world=h.world(a);atlas=[]
    for i,node in enumerate(a['nodes']):
        if 'mesh' not in node:continue
        transform=h.C@world[i,:3]
        for vert,faces,pr in h.mesh(a,b,node):
            tri=((vert.astype(float)@transform[:,:3].T+transform[:,3])*1000-[0,0,174.7])*.001
            if pr['material']==16:atlas.append(h.array(a,b,pr['attributes']['TEXCOORD_0'])[faces])
            parts[pr['material']].append(tri.astype('f')[faces])
            labels[pr['material']].append(np.full(len(faces),i,int))
    # Match each triangle in its material and original part order, including
    # the skinned representation. Count all dropped faces by source node.
    marked=np.vstack(atlas)
    glbmarks=[h.array(g,u,pr['attributes']['TEXCOORD_0'])[f] for pos,f,pr in h.mesh(g,u,g['nodes'][h.names(g)[CORE]]) if pr['material']==16]
    assert np.array_equal(marked,np.vstack(glbmarks))
    joint=h.names(v)[CORE]
    bind=h.world(v)[joint]
    baked={}
    for node in v['nodes']:
        if 'skin' not in node:continue
        joints=v['skins'][node['skin']]['joints']
        if joint not in joints:continue
        bone=joints.index(joint)
        for pos,idx,pr in h.mesh(v,raw,node):
            mask=h.array(v,raw,pr['attributes']['JOINTS_0'])[:,0]==bone
            keep=mask[idx].all(1)
            assert np.array_equal(keep,mask[idx].any(1))
            if not keep.any():continue
            key=v['materials'][pr['material']]['name']
            if key=='Serial':assert np.array_equal(marked,h.array(v,raw,pr['attributes']['TEXCOORD_0'])[idx[keep]])
            assert key not in baked
            baked[key]=pos[idx[keep]]
    dropped=defaultdict(int);kept=defaultdict(int)
    for ma,blocks in parts.items():
        tri=np.vstack(blocks);ids=np.hstack(labels[ma])
        for is_vrm in [False,True]:
            if is_vrm:
                tri=(tri.astype(float)@bind[:3,:3].T+bind[:3,3]).astype('f')
            f=np.arange(len(tri)*3).reshape(-1,3)
            flat=h.collapsed(tri.reshape(-1,3),f)
            for i in ids[flat]:dropped[a['nodes'][i]['name']]+=1
            tri=tri[~flat];ids=ids[~flat]
            if not len(tri):continue
            key=a['materials'][ma]['name']
            ref=baked.pop(key) if is_vrm else actual[ma][0]
            assert np.array_equal(tri,ref),(key,tri.shape,ref.shape)
        for i,n in zip(*np.unique(ids,return_counts=True)):kept[a['nodes'][i]['name']]+=int(n)
    assert not baked
    arm={n:m for n,m in kept.items() if n.startswith('Arm__')}
    assert len(arm)==lite['counts']['arm_nodes'] and sum(arm.values())==lite['counts']['arm_triangles']
    assert 'Armor__Crown' in kept and 'Head__Plaque' in kept
    assert sum(kept.values())+sum(dropped.values())==lite['counts']['total']
    return dict(unchangedTracks=len(l),retainedArmNodes=len(arm),retainedArmFaces=sum(arm.values()),
        hullVertices=len(outer),hullEqual=True,serialUVFaces=len(marked),dropped=dict(dropped),transferTriangles=sum(kept.values()),
        glbTriangles=h.count(g),vrmTriangles=h.count(v),serialPartFaces=kept['Armor__Crown'],markPartFaces=kept['Head__Plaque'])

def build(k,out):
    src=W/'72TS-ClosedLite-r12'/k
    ball=src/'ball.glb'
    lite=h.read(src/'study.json')
    original=W/'72TS-ArmorCore-r12'/k
    normal=W/'72TS-NormalVRM-r12'/k
    smooth=W/'72TS-Smooth-r13'/k
    source=W/'72TS-NormalVRM-r11'/k/f'72TS{k}-SeatRelease.glb'
    ref=FULL/k
    existing=h.read(ref/'build.json')
    study=h.read(original/'study.json')
    certified=h.read(original/'outside.json')
    match=h.read(normal/'support.json')
    transition=h.read(smooth/'support.json')
    assert match['ball']==certified['ball']==study['ball']==lite['input']==transition['ball']==existing['inputs']['ball']==h.sha(original/'ball.glb')
    assert match['motion']==transition['source']==study['sha256']==h.sha(original/'CoreDeploy.glb')
    assert lite['ball']==lite['sha256']==h.sha(ball)
    assert lite['pads']==8 and lite['contact_error_mm']==0 and not lite['audit']['crossings']
    assert certified['all_extrema_unchanged'] and not lite['views']['outline_scanlines']
    assert lite['counts']['seats']==2*match['panels'] and lite['counts']['arm_nodes']==match['rigidSupports']
    pin(source,existing['inputs']['seat'])
    pin(ref/'dock.glb',existing['glb'])
    name=f'72TS{k}-Armored-WIP.vrm'
    pin(ref/name,existing['vrm'])
    S=Scene(k,ball)
    assert sum(n['name'].startswith('Arm__') for n in S.ball[0]['nodes'])==match['rigidSupports']
    samples=np.loadtxt(OLD/(k+'-contact.csv'),delimiter=',')
    S.stroke=samples[::DIV,1:]
    armor(S);side_doors(S);seat(S,source)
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
    # The static light proxy has no animated wheels. Projection of the
    # full moving soles belongs to the independent deployment test.
    info.update(glb=h.sha(base/'dock.glb'),inputs=S.inputs,ballSource=ball.relative_to(W).as_posix(),stage='lite-r12')
    dump(base/'build.json',info)
    verify.verify(k,out/'base',out/'base')
    results=h.read(base/'verify.json')
    audit={}
    for file in ('dock.glb',name):
        patched=out/'intermediate'/k/file
        patch(base/file,patched,changes,None if file=='dock.glb' else h.sha(dest/'dock.glb'))
        g,b=h.unpack(patched)
        g['asset']['generator']='72TS Body Dock Lite r12'
        if file==name:g['extensions']['VRMC_vrm']['meta']['version']='WIP-TS-BodyDock-Lite-r12'
        save(dest/file,h.pack(g,bytearray(b)))
        audit[file]=readback(base/file,dest/file,changes,samples[:,1:])
    assert audit['dock.glb']==audit[name]
    payload=payload_audit(k,src,dest,lite)
    check=compare(k,ref/name,dest/name,0)
    assert payload['transferTriangles']==check['coreFaces']
    assert info['triangles']==payload['vrmTriangles']<=250000
    assert payload['glbTriangles']<=250000
    assert info['triangles']-check['coreFaces']==existing['triangles']-check['oldFaces']==lite['body_dock']
    for file,sha in info['files'].items():
        assert sha==existing['files'][file]
        save(dest/file,(base/file).read_bytes())
    info['inputs'].update(parent=existing['glb'],parentVrm=existing['vrm'],normal=pin(normal/f'72TS{k}-Normal-r12-WIP.vrm',match['vrm']),
        normalMotion=match['motion'],fullBall=lite['input'],mounts=pin(original/'mounts.json',match['mounts']),
        smooth=pin(smooth/f'72TS{k}-Normal-r13-WIP.vrm',transition['vrm']),smoothMotion=pin(smooth/'CoreDeploy.glb',transition['motion']),
        surface=h.sha(original/'outside.json'),contact=h.sha(OLD/(k+'-contact.csv')),liteStudy=h.sha(src/'study.json'))
    info.update(glb=h.sha(dest/'dock.glb'),vrm=h.sha(dest/name),keys=existing['keys'],reserve=250000-info['triangles'],
                rigidSupports=match['rigidSupports'],panels=match['panels'],transferTriangles=payload['transferTriangles'])
    dump(dest/'build.json',info)
    results.update(glb=info['glb'],vrm=info['vrm'],payload=payload,armAndDockTracks=check,audit=audit)
    dump(dest/'verify.json',results)
    print(k,info['glb'],info['vrm'],payload,flush=True)

if __name__=='__main__':
    for k in ('4030','4052'):build(k,Path(sys.argv[1]))

