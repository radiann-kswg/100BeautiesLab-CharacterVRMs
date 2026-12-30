"""4060 full-size feed carriage. All local geometric dimensions in mm."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'72TS4060-BodyDock-r11e'/'4060'
sys.path.insert(0,str(OLD.parent))
from interpolate import *
DIVISION=256
def wheel(s):return f'Follower__{s}'

def trace(g,b,probe):
    t=h.paths(g,b)[CORE,'rotation'][0]
    rows=np.loadtxt(probe/'touch.csv',delimiter=',')
    f=rows[:,0];goal=rows[:,1:].copy()
    assert np.array_equal(f,np.arange(84*DIVISION,152*DIVISION+1)/DIVISION)
    # Transfer load at 151, release by 152, pull the empty carriage inward.
    goal*=np.minimum(1.,152-f[:,None])
    keep=list(range(0,len(f),DIVISION//4))
    stack=list(zip(keep,keep[1:]))
    while stack:
        i,j=stack.pop()
        if j-i<2:continue
        pred=goal[i]+(goal[j]-goal[i])*np.arange(1,j-i)[:,None]/(j-i)
        err=abs(pred-goal[i+1:j]).max(1)
        if err.max()>.00012:
            n=i+1+int(err.argmax());stack.extend([(i,n),(n,j)]);keep.append(n)
    keep=sorted(keep)
    front=np.r_[np.arange(84),f[keep],np.arange(153,301)]
    times=np.interp(np.r_[front,600-front[-2::-1]],np.arange(601),t).astype('f')
    assert np.all(np.diff(times)>0)
    changes={}
    for j,s in enumerate(SIDES):
        pos=np.zeros((len(times),3),'f')
        pos[:len(front),2]=np.interp(front,f,goal[:,j],right=0.)*.001
        pos[len(front):]=pos[len(front)-2::-1]
        changes[wheel(s),'translation']=pos
    return times,changes

def chassis(g,b,times,changes):
    S=Scene(K,OLD/GLB)
    assert S.g['materials']==g['materials']
    S.g['nodes']=deepcopy(g['nodes']);S.nodes=h.names(g)
    paths=h.paths(g,b)
    uniform=paths[CORE,'rotation'][0]
    for key,(t,p,mode) in paths.items():
        j=np.searchsorted(t,uniform)
        assert np.array_equal(t[j],uniform)
        S.tracks[key]=p[j],mode
    for i,n in enumerate(g['nodes']):
        if 'mesh' not in n:continue
        S.g['nodes'][i].pop('mesh')
        name=n['name']
        if name.startswith('Feed__'):continue
        for p,f,pr in h.mesh(g,b,n):
            uv=pr['attributes'].get('TEXCOORD_0')
            S.add(name,pr['material'],p.astype(float)*1000,f,None if uv is None else h.array(g,b,uv))
    for s in SIDES:
        parent=f'Feed__{s}_3'
        p=S.tracks[parent,'translation'][0].astype(float)*1000
        mount=S.node(f'Cradle__{s}',p=[62*s,0,0])
        # Leave enough radial space for up to .446 mm offset between
        # consecutive sleeve axes as the feed descends towards the ramp.
        ring(S,mount,steel,(0,0,-185),9.65,10.35,-181,-28,axis='y',N=32)
        ring(S,mount,gold,(0,0,-185),10.35,10.9,-34,-28,axis='y',N=32)
        box(S,mount,dark,(0,-184.49,-185),(24,6.98,24))
        for x in (-9,9):
            bolt(S,mount,x,-181,-194,1.5)
        for j in range(4):
            name=f'Feed__{s}_{j}'
            rear=-158+j*5
            end=-23+j*5
            R=8.85-1.55*j
            if j<3:
                ring(S,name,(silver,steel)[j%2],(0,0,-185),R-.65,R,rear,end,axis='y',N=32)
                ring(S,name,gold,(0,0,-185),R,R+.36,end-3,end,axis='y',N=32)
            else:
                rod(S,name,silver,(0,rear,-185),(0,-4,-185),3.5,32)
                box(S,name,steel,(0,0,-186),(15,8,5))
                for e in (-1,1):
                    x=e*10.
                    ring(S,name,dark,(x,0,0),1.7,3.4,-189,-182.8,N=24)
                    ring(S,name,gold,(x,0,0),3.4,3.85,-183.5,-182.8,N=24)
        lift=changes[wheel(s),'translation'][np.searchsorted(times,uniform)].astype(float)*1000
        follower=S.node(wheel(s),parent,p=lift)
        # Keep original contact surface and place the axle in two sliding cheeks.
        rod(S,follower,gold,(-7,0,-174.14),(7,0,-174.14),8)
        rod(S,follower,steel,(-12.5,0,-174.14),(12.5,0,-174.14),2)
        for e in (-1,1):
            x=e*10.
            box(S,follower,silver,(x,0,-176.14),(4,6,9))
            rod(S,follower,silver,(x,0,-190.5),(x,0,-180.64),1.45,24)
            rod(S,follower,dark,(x,0,-191.7),(x,0,-190.5),2.55,24)
        assert p[151,1]==p[:,1].max()
    return S

def export_pair(src,tmp,dest,t,data,sha=None):
    # Restore the r11e variable-rate ramp channels first, then add the two wheel channels.
    old,raw=h.unpack(OLD/GLB)
    prior=h.paths(old,raw)
    leaf={key:prior[key][1] for key in PAD}
    a=tmp/'rails'/src.name
    b=tmp/'wheels'/src.name
    write_variant(src,prior[PAD[0]][0],leaf,a,sha)
    write_variant(a,t,data,b,sha)
    g,u=h.unpack(b)
    g['asset']['generator']='72TS4060 Body Dock r12'
    if sha:g['extensions']['VRMC_vrm']['meta']['version']='WIP-TS-BodyDock-r12'
    save(dest,h.pack(g,bytearray(u)))
    old,raw=h.unpack(OLD/src.name)
    expected=h.paths(dict(old,animations=old['animations'][:1]),raw)
    paths=h.paths(dict(g,animations=g['animations'][:1]),u)
    assert set(paths)==set(expected)|set(data)
    for key,(tt,v,m) in expected.items():
        a1,b1,c1=paths[key]
        assert np.array_equal(tt,a1) and np.array_equal(v,b1) and m==c1,key
    for key,v in data.items():
        tt,p,m=paths[key]
        assert np.array_equal(tt,t) and np.array_equal(p,v) and m=='LINEAR'
    if not sha:
        for n in old['nodes']:
            if 'mesh' not in n or n['name'].startswith('Feed__'):continue
            x=list(h.mesh(old,raw,n));y=list(h.mesh(g,u,g['nodes'][h.names(g)[n['name']]]))
            assert len(x)==len(y)
            for (v,f,p),(v1,f1,p1) in zip(x,y):
                assert np.array_equal(v,v1) and np.array_equal(f,f1) and p['material']==p1['material'],n['name']
    return len(expected)

def build(out,probe):
    info=h.read(OLD/'build.json')
    assert h.sha(OLD/GLB)==info['glb'] and h.sha(OLD/VRM)==info['vrm']
    assert (probe/'touch.csv').read_text().startswith('# '+info['glb'])
    g,b=h.unpack(OLD/GLB)
    t,data=trace(g,b,probe)
    S=chassis(g,b,t,data)
    base=out/'base'/K
    dest=out/K
    save(base/GLB,S.finish())
    new=vrm(K,base/GLB,base/VRM)
    new.update(glb=h.sha(base/GLB),stage='r11',inputs=dict(info['inputs']),ballSource=info['ballSource'])
    dump(base/'build.json',new)
    verify(K,out/'base',out/'base')
    audit=h.read(base/'verify.json')
    for name in (GLB,VRM):
        audit[name+'UnchangedTracks']=export_pair(base/name,out/'intermediate',dest/name,t,data,
                                                    None if name==GLB else h.sha(dest/GLB))
    new['inputs'].update(parent=info['glb'],parentVrm=info['vrm'],probe=h.sha(probe/'touch.csv'))
    new.update(glb=h.sha(dest/GLB),vrm=h.sha(dest/VRM),stage='r12',closed=info['closed'],
               supportKeys=info['supportKeys'],feedKeys=len(t))
    for f,sha in new['files'].items():
        assert sha==info['files'][f]
        save(dest/f,(base/f).read_bytes())
    dump(dest/'build.json',new)
    audit.update(glb=new['glb'],vrm=new['vrm'],feedKeys=len(t))
    dump(dest/'verify.json',audit)
    print(new['glb'],new['vrm'],len(t),flush=True)
if __name__=='__main__':build(*map(Path,sys.argv[1:3]))

