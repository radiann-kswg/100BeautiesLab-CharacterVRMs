"""4060 stowed payload replacement, no new deployment or locomotion curves."""
from pathlib import Path
import sys
from copy import deepcopy
WIP=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(WIP/'72TS4060-BodyDock-r11e'))
from interpolate import K,GLB,VRM,PAD,CORE,Scene,h,save,dump,vrm,verify,write_variant,np
from inspect_core import payload_audit,compare,pin
BASE=WIP/'72TS4060-BodyDock-r12'/K
LITE=WIP/'72TS4060-ClosedLite-r13'
FEED=[('Follower__'+str(i),'translation') for i in (-1,1)]

def assemble(g,b):
    s=Scene(K,LITE/'ball.glb')
    assert s.g['materials']==g['materials']
    s.g['nodes']=deepcopy(g['nodes'])
    s.nodes=h.names(g)
    paths=h.paths(g,b)
    uniform=paths[CORE,'rotation'][0]
    assert {k for k,(t,_,_) in paths.items() if len(t)>601}==set(PAD+FEED)
    for key,(t,p,m) in paths.items():
        idx=np.searchsorted(t,uniform)
        assert np.array_equal(t[idx],uniform)
        s.tracks[key]=p[idx],m
    a,raw=s.ball
    assert not a.get('animations') and not a.get('skins')
    world=h.world(a)
    for i,node in enumerate(g['nodes']):
        if 'mesh' not in node:continue
        s.g['nodes'][i].pop('mesh')
        name=node['name']
        if name==CORE:
            for j,item in enumerate(a['nodes']):
                if 'mesh' not in item:continue
                M=h.C@world[j,:3]
                for v,f,p in h.mesh(a,raw,item):
                    x=(v.astype(float)@M[:,:3].T+M[:,3])*1000-[0,0,174.7]
                    uv=p['attributes'].get('TEXCOORD_0')
                    s.add(name,p['material'],x,f,None if uv is None else h.array(a,raw,uv))
        else:
            for v,f,p in h.mesh(g,b,node):
                uv=p['attributes'].get('TEXCOORD_0')
                s.add(name,p['material'],v.astype(float)*1000,f,None if uv is None else h.array(g,b,uv))
    return s,paths

def build(out,normal):
    src=out/'base'/K
    dest=out/K
    lite=h.read(LITE/'study.json')
    parent=h.read(BASE/'build.json')
    assert lite['input']==pin(normal/'72TS4060-Armor-r12.glb','a7aff8ad4c3bbba44f6580d516616c26a22efb0ddbf666820f5477916c2698fc')
    assert lite['normal_vrm']==pin(normal/'72TS4060-Normal-r12-WIP.vrm','1b6301af1ce6fd657f32d63aa960c84493087d4dc7bff4cfca937abf701c8310')
    assert lite['ball']==pin(LITE/'ball.glb','a7866ad648951718a5b10d4eef870fc95824d1a6cf7ebb827a70a3c6269736c8')
    assert parent['glb']==lite['dock_glb']==pin(BASE/GLB,'aa368ddf29eff02f55966383d94ff04e058b036d68888dfeddcc9cb82117ac45')
    assert parent['vrm']==pin(BASE/VRM,'7e75beebce98c6a959e4b62db853dbf2f566ad1a7c8115e7549791ef9368782c')
    assert h.read(BASE/'audit.json')['glb']==parent['glb']
    s,paths=assemble(*h.unpack(BASE/GLB))
    save(src/GLB,s.finish())
    info=vrm(K,src/GLB,src/VRM)
    s.inputs.update(parent=parent['glb'],parentVrm=parent['vrm'],normal=lite['normal_vrm'],
        normalMotion=lite['input'],liteStudy=h.sha(LITE/'study.json'),feedAudit=h.sha(BASE/'audit.json'))
    info.update(glb=h.sha(src/GLB),inputs=s.inputs,stage='lite-r13',ballSource=LITE.name+'/ball.glb')
    dump(src/'build.json',info)
    verify(K,out/'base',out/'base')
    audit=h.read(src/'verify.json')
    for name in (GLB,VRM):
        path=src/name
        sha=None if name==GLB else h.sha(dest/GLB)
        for pair,label in [(PAD,'rails'),(FEED,'feed')]:
            nxt=out/label/name
            write_variant(path,paths[pair[0]][0],{k:paths[k][1] for k in pair},nxt,sha)
            path=nxt
        g,u=h.unpack(path)
        g['asset']['generator']='72TS4060 Body Dock Lite r13'
        if sha:g['extensions']['VRMC_vrm']['meta']['version']='WIP-TS-BodyDock-Lite-r13'
        save(dest/name,h.pack(g,bytearray(u)))
    for f,sha in info['files'].items():
        assert sha==parent['files'][f]==h.sha(BASE/f)
        save(dest/f,(src/f).read_bytes())
    result=compare(K,BASE/VRM,dest/VRM,0)
    checks=payload_audit(K,LITE,dest,lite)
    faces=result['coreFaces']
    assert faces==checks['transferTriangles']
    assert checks['glbTriangles']==lite['estimated_total']<=250000
    assert checks['vrmTriangles']==info['triangles']==faces+lite['body_dock']<=250000
    assert result['unchangedTracks']==checks['unchangedTracks']==info['tracks']
    info.update(glb=h.sha(dest/GLB),vrm=h.sha(dest/VRM),transferTriangles=faces,
        reserve=250000-info['triangles'],supportKeys=len(paths[PAD[0]][0]),feedKeys=len(paths[FEED[0]][0]),
        closed=dict(meshes=lite['parts'],triangles=lite['counts']['total'],serial=lite['serial']))
    dump(dest/'build.json',info)
    audit.update(glb=info['glb'],vrm=info['vrm'],supportKeys=info['supportKeys'],feedKeys=info['feedKeys'],
        vrmComparison=result,closedPayload=checks)
    dump(dest/'verify.json',audit)
    print(info['glb'],info['vrm'],faces,info['triangles'],flush=True)

if __name__=='__main__':build(*map(Path,sys.argv[1:3]))
