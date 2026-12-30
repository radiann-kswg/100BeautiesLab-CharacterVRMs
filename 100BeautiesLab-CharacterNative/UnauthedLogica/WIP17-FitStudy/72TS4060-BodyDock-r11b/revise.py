"""Read-only r11 inputs. Rebuild only 4060 in a fresh directory."""
import sys
from pathlib import Path
R11=Path(__file__).resolve().parent.parent/'72TS-BodyDock-r11'
sys.path.insert(0,str(R11))
from parts import *
from verify import poses,verify
import ramp4060

BASE='9a9ddc1da8c6a4c5c8b29988ade321a2b6de1be0b8c60528b7bde8bd4552584b'
K='4060'
original=R11/K/'dock.glb'
def build(out):
    assert h.sha(original)==BASE
    S=Scene(K,ar.carrier(K))
    S.inputs['baseDock']=BASE
    S.g['asset']['generator']='72TS4060 Body Dock r11b'
    armor(S)
    ramp4060.door(S)
    folder=out/K
    path=folder/'dock.glb'
    save(path,S.finish())
    name='72TS4060-Armored-WIP.vrm'
    # Retag the WIP version without touching the r11 exporter or its inputs.
    tmp=out/'binding'/name
    info=vrm(K,path,tmp)
    g,b=h.unpack(tmp)
    g['asset']['generator']=S.g['asset']['generator']
    g['extensions']['VRMC_vrm']['meta']['version']='WIP-TS-BodyDock-r11b-proxy'
    save(folder/name,h.pack(g,bytearray(b)))
    for file in info['files']:save(folder/file,(tmp.parent/file).read_bytes())
    info.update(vrm=h.sha(folder/name),glb=h.sha(path),inputs=S.inputs,stage='proxy',
                serialAtlas=str(ar.carrier(K).relative_to(W).as_posix()))
    dump(folder/'build.json',info)
    print('H',info['vrm'],info['glb'],flush=True)

def geometry(folder,real=False):
    g,b=h.unpack(folder/'dock.glb')
    old,raw=h.unpack(original)
    ids=h.names(g)
    assert ids==h.names(old)
    a=poses(g,b)
    Hinv=np.linalg.inv(a(ids['H'])[0])
    def local(n):return Hinv@a(ids[n])
    def pts(n,mat=None):
        return np.vstack([p for p,f,m in h.mesh(g,b,g['nodes'][ids[n]])
                        if mat is None or g['materials'][m['material']]['name']==mat]).astype('d')*1000
    A=h.paths(g,b);B=h.paths(old,raw)
    assert A.keys()==B.keys()
    for (n,key),(t,v,mode) in A.items():
        if real and (n,key)==('Transfer__Core','translation'):
            delta=abs(v-B[n,key][1])
            assert delta[:265].max()==0 and delta[:,0].max()==0 and delta[266:335,1].max()==0
        elif not n.startswith(('Ram__','Feed__')):
            assert mode==B[n,key][2] and np.array_equal(v,B[n,key][1]),n
    for n in ids:
        if not (n.startswith('4060_') or n=='Transfer__Core'):continue
        if real and n=='Transfer__Core':continue
        node=g['nodes'][ids[n]]
        if 'mesh' not in node:continue
        for x,y in zip(h.mesh(g,b,node),h.mesh(old,raw,old['nodes'][ids[n]]),strict=True):
            assert all(np.array_equal(p,q) for p,q in zip(x[:2],y[:2]))
    core=local('Transfer__Core')[:,:3,3]*1000
    radius=float(np.linalg.norm(pts('Transfer__Core'),axis=1).max())
    reports={}
    for s in [-1,1]:
        n=f'Feed__{s}_3'
        center=local(n)[:,:3,3]*1000
        assert abs(local(n)[:,:3,:3]-np.eye(3)).max()<1e-6
        stroke=center[151,1]-center[151:206,1]
        assert abs(stroke-np.linspace(0,30,55)).max()<.0001
        roller=pts(n,gold)
        c=(roller.min(0)+roller.max(0))/2
        r=np.linalg.norm((roller-c)[:,1:],axis=1).max()
        dx=np.abs(center[:,0,None]+roller[:,0]-core[:,0,None]).min(axis=1)
        radial=np.linalg.norm((center+c-core)[:,1:],axis=1)-r
        d=np.hypot(dx,radial)
        assert d.min()>radius
        reports[n]=dict(strokeMm=float(stroke[-1]),minAxisCylinderDistanceMm=float(d.min()),
            envelopeGapMm=float(d.min()-radius),f210DistanceMm=float(d[210]))
    # Fixed deck. Find inner wall, rear and base bounds in the affected height range.
    deck=g['nodes'][ids['4060_TS_deck_1']]
    triangles=np.vstack([p[f] for p,f,m in h.mesh(g,b,deck)]).astype(float)*1000
    strip=triangles[(triangles[:,:,2].max(1)>-201.01)&(triangles[:,:,2].min(1)<160)]
    wall=strip[(strip[:,:,1].max(1)>75)&(strip[:,:,2].max(1)>-200.99)]
    wall=wall[(wall[:,:,0].min(1)<240)&(wall[:,:,0].max(1)>-240)]
    assert (abs(wall[:,:,0]).min(1)>187.99).all() and wall[:,:,1].max()<195.01
    # Convex component bounds, no replicate of the transfer team's triangle sweep.
    fixed=pts('Dock__Frame')
    assert abs(fixed[:,0]).max()<188 and fixed[:,1].min()>75
    slide=pts('Ramp__Slide')
    origin=local('Ramp__Slide')[:,:3,3]*1000
    assert np.allclose(local('Ramp__Slide')[:,:3,:3],np.eye(3))
    for p,f,m in h.mesh(g,b,g['nodes'][ids['Ramp__Slide']]):
        t=p[f].astype(float)*1000+origin[0]
        assert ((abs(t[:,:,0]).max(1)<188)|(t[:,:,1].min(1)>195.01)).all()
    assert slide[:,2].min()+origin[0,2].min()>-201 and slide[:,2].max()+origin[0,2]<160
    assert slide[:,1].min()+origin[:,1].min()>75
    minimum=1e6
    for n in ids:
        if not n.startswith('Ram__'):continue
        q=local(n)[:301]
        positions=pts(n)@q[:,:3,:3].transpose(0,2,1)+1000*q[:,None,:3,3]
        assert radius<abs(positions[:,:,0]).min() and abs(positions[:,:,0]).max()<240
        assert positions[:,:,2].max()<160
        minimum=min(minimum,float(positions[:,:,1].min()))
    assert minimum>195.01
    result=dict(glb=h.sha(folder/'dock.glb'),base=BASE,frames=601,coreRadiusMm=radius,
        rollers=reports,frameXMaxMm=float(abs(fixed[:,0]).max()),deckXMinMm=float(abs(wall[:,:,0]).min()),
        deckRearMm=float(wall[:,:,1].max()),ramYMinMm=minimum)
    print(result,flush=True)
    dump(folder/'geometry.json',result)
if __name__=='__main__':
    out=Path(sys.argv[1])
    build(out)
    verify(K,out,out)
    geometry(out/K)

