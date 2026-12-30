"""Build with the existing H skin and retain the complete 601-frame baseline."""
import sys
from pathlib import Path
root=Path(__file__).resolve().parent
route=root.parent/'72TS-Path-r12'
sys.path[:0]=[str(root.parent/'72TS-BodyDock-r11'),str(route)]
from carrier12 import *
import retreat12,subkeys12,verify

CORE='Transfer__Core'
LOW=['LowerKeeper__-1','LowerKeeper__1']
DIV=128
def refine(k,tracks,stroke):
    t,p,m=tracks[CORE,'translation']
    changes={CORE:subkeys12.refine(k,t,p)}
    f=np.arange(len(stroke))/DIV
    # Preserve every integer frame. Add both followers' break points in
    # descending order of linear interpolation error.
    use=np.arange(0,len(f),DIV)
    while True:
        err=abs(stroke-np.column_stack([np.interp(f,f[use],val[use]) for val in stroke.T])).max(1)
        if err.max()<.00032:break
        points=[a+err[a:b].argmax() for a,b in zip(use,use[1:]) if err[a:b].max()>=.00032]
        use=np.sort(np.r_[use,points])
    # The arms SLERP through the five extraction intervals. Follow the
    # same angle at 1/32 frames instead of cutting the chord at each end.
    front=np.r_[f[use],92+np.arange(1,5*32)/32,np.arange(97,301)]
    frame=np.r_[front,600-front[-2::-1]]
    times=np.interp(frame,np.arange(601),t).astype('f')
    assert np.all(np.diff(times)>0)
    for j,n in enumerate(LOW):
        _,v,m=tracks[n,'translation']
        s=(-1,1)[j]
        x=np.column_stack([np.interp(front,np.arange(301),val[:301]) for val in v.T])
        x[:len(use),2]=(-152.5+stroke[use,j])*.001
        arm=(front>92)&(front<97)
        a=np.radians(np.interp(front[arm],np.arange(601),83.1*phase(92,97)))
        x[arm,0]=s*(184-82*np.cos(a)+5*np.sin(a))*.001
        x[arm,1]=(-5+82*np.sin(a)+5*np.cos(a))*.001
        val=np.vstack([x,x[-2::-1]]).astype('f')
        val[np.searchsorted(times,t)]=v
        changes[n]=times,val
    return changes

def patch(src,dest,changes,glb=None):
    g,b=h.unpack(src)
    a=g['animations'][0]
    replacements={}
    stamps={}
    for ch in a['channels']:
        target=ch['target']
        n=g['nodes'][target['node']]['name']
        if n not in changes or target['path']!='translation':continue
        t,val=changes[n]
        sm=a['samplers'][ch['sampler']]
        if t.tobytes() not in stamps:
            stamps[t.tobytes()]=len(g['accessors'])
            g['accessors'].append(dict(bufferView=len(g['bufferViews']),componentType=5126,
                count=len(t),type='SCALAR',min=[0.],max=[25.]))
            replacements[len(g['bufferViews'])]=t.tobytes()
            g['bufferViews'].append(dict(buffer=0,byteLength=t.nbytes))
        sm['input']=stamps[t.tobytes()]
        ac=g['accessors'][sm['output']]
        assert ac['type']=='VEC3' and ac['count']==601 and val.dtype==np.float32
        ac['count']=len(t)
        replacements[ac['bufferView']]=val.tobytes()
    assert len(replacements)==5
    body=bytearray()
    for i,view in enumerate(g['bufferViews']):
        pos=view.get('byteOffset',0)
        data=replacements.get(i,b[pos:pos+view['byteLength']])
        body.extend(bytes(-len(body)%4))
        view.update(byteOffset=len(body),byteLength=len(data))
        body.extend(data)
    body.extend(bytes(-len(body)%4))
    g['asset']['generator']='72TS Body Dock r12'
    if glb is not None:
        g['extensions']['VRMC_vrm']['meta']['version']='WIP-TS-BodyDock-r12'
        g['nodes'][h.names(g)['TS350_Seat']]['extras']['source']=glb
    save(dest,h.pack(g,body))

def readback(src,dest,changes,stroke):
    old,raw=h.unpack(src)
    g,b=h.unpack(dest)
    assert old['meshes']==g['meshes'] and old.get('skins')==g.get('skins')
    assert old['animations'][1:]==g['animations'][1:]
    def block(view,u):
        p=view.get('byteOffset',0)
        return u[p:p+view['byteLength']]
    assert sum(block(x,raw)!=block(y,b) for x,y in zip(old['bufferViews'],g['bufferViews']))==3
    original=h.paths(dict(old,animations=old['animations'][:1]),raw)
    actual=h.paths(dict(g,animations=g['animations'][:1]),b)
    assert actual.keys()==original.keys()
    report={}
    for (n,k),(t,v,m) in original.items():
        tm,val,mode=actual[n,k]
        assert m==mode
        idx=np.searchsorted(tm,t)
        assert np.array_equal(tm[idx],t) and np.array_equal(val[idx],v) and np.array_equal(val,val[::-1])
        if n not in changes or k!='translation':
            assert len(tm)==len(t)
            continue
        assert np.array_equal(tm,changes[n][0]) and np.array_equal(val,changes[n][1])
        if n==CORE:continue
        f=np.arange(len(stroke))/DIV
        goal=stroke[:,LOW.index(n)]-152.5
        gaps=np.hstack([goal-1000*np.interp(np.interp(a,np.arange(601),t),tm,val[:,2]) for a in (f,600-f)])
        report[n]=dict(samples=len(gaps),minMm=float(gaps.min()),maxMm=float(gaps.max()))
        assert abs(gaps).max()<.001,report
    return report

def build(k,out,probe):
    ball=W/'72TS-ArmorCore-r11'/k/'ball.glb'
    source=W/'72TS-NormalVRM-r11'/k/f'72TS{k}-SeatRelease.glb'
    assert h.read(source.parent/f'{k}-seat.json')['ball']==h.sha(ball)
    assert h.read(ball.parent/'study.json')['ball']==h.sha(ball)
    reference=here/k/'dock.glb'
    csv=probe/(k+'-contact.csv')
    assert csv.read_text().startswith('# '+h.sha(reference))
    samples=np.loadtxt(csv,delimiter=',')
    assert np.array_equal(samples[:,0],np.arange(92*DIV+1)/DIV)
    S=Scene(k,ball)
    S.stroke=samples[::DIV,1:]
    armor(S);side_doors(S);seat(S,source)
    retreat12.apply(S)
    base=out/'base'/k
    dest=out/k
    name=f'72TS{k}-Armored-WIP.vrm'
    save(base/'dock.glb',S.finish())
    g,b=h.unpack(base/'dock.glb')
    orig,body=h.unpack(reference)
    def core(g,b):
        return np.vstack([v[f] for v,f,pr in h.mesh(g,b,g['nodes'][h.names(g)[CORE]])])
    assert np.array_equal(core(g,b),core(orig,body))
    tracks=h.paths(g,b)
    for prop in ['rotation','translation']:
        assert np.array_equal(tracks[CORE,prop][1][:93],h.paths(orig,body)[CORE,prop][1][:93])
    info=vrm(k,base/'dock.glb',base/name)
    info.update(glb=h.sha(base/'dock.glb'),inputs=S.inputs,ballSource=ball.relative_to(W).as_posix(),stage='r11')
    dump(base/'build.json',info)
    verify.verify(k,out/'base',out/'base')
    changes=refine(k,tracks,samples[:,1:])
    patch(base/'dock.glb',dest/'dock.glb',changes)
    patch(base/name,dest/name,changes,h.sha(dest/'dock.glb'))
    info['inputs'].update(original=h.sha(reference),contact=h.sha(csv),rollSub=h.sha(route/(k+'-sub.csv')),subkeys=h.sha(route/'subkeys12.py'))
    info.update(stage='r12',glb=h.sha(dest/'dock.glb'),vrm=h.sha(dest/name),keys={n:len(t) for n,(t,v) in changes.items()})
    for f in info['files']:save(dest/f,(base/f).read_bytes())
    dump(dest/'build.json',info)
    result=h.read(base/'verify.json')
    result.update(glb=info['glb'],vrm=info['vrm'],extraTracks=info['keys'],division=DIV)
    result['support']=readback(base/'dock.glb',dest/'dock.glb',changes,samples[:,1:])
    assert result['support']==readback(base/name,dest/name,changes,samples[:,1:])
    dump(dest/'verify.json',result)
    print(k,info['glb'],info['vrm'],info['keys'],result['support'],flush=True)
if __name__=='__main__':
    for k in ('4030','4052'):build(k,*map(Path,sys.argv[1:3]))
