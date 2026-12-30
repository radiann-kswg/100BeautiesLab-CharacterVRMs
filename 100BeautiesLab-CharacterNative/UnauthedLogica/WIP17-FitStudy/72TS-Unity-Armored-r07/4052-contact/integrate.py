"""Join the verified 4052 wheel correction to the r07 armored VRM without re-skinning."""
import sys, json, re, hashlib
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
root=here.parents[1]
sys.path.insert(0,str(here.parent))
import prepare as ref
import audit as check
from h_rig import sha, read, unpack, pack, paths, names
from armored import target,carrier,save

normal=root/'72TS-Normal-Detail-r08/4052'
transfer=root/'72TS-Transfer-Check-r07/4052-contact'
newglb=transfer/'72TS4052-H-Detail-r08.glb'
old=target('4052')
dest=here/'72TS4052'/old.name
original=read(here.parent/'inputs.json')
def dump(data):
    return (json.dumps(data,indent=2)+'\n').encode()

def build():
    prev=read(old.parent/'build.json')
    prior=carrier('4052')
    before=next(x for x in original['items'] if x['id']=='4052')
    assert sha(old)==prev['sha']==before['sha']
    assert sha(prior)==prev['carrier']==before['carrier']
    meta=read(transfer/'carrier.json')
    source=normal/'72TS4052-CoreDeploy205-r08.glb'
    vrm=normal/'72TS4052-Normal-r08-WIP.vrm'
    assert meta['core']==sha(source) and meta['sha']==sha(newglb)
    assert all(sha(f) in (normal/'checks.json').read_text(encoding='utf-8-sig') for f in (vrm,source))
    assert read(transfer/'station.json')['normal']==sha(vrm)
    d,b=unpack(newglb)
    d0,b0=unpack(prior)
    assert d['nodes'][1:]==d0['nodes'][1:]
    for field in ('meshes','materials','images','textures','animations','accessors','bufferViews'):
        assert d[field]==d0[field],field
    tracks,base=paths(d,b),paths(d0,b0)
    assert tracks.keys()==base.keys()
    g,raw=unpack(old)
    data=bytearray(raw)
    a=g['animations'][0]
    embedded=paths(dict(g,animations=[a]),data)
    assert embedded.keys()==base.keys()
    # Ignore only the modified output accessors when comparing the H GLB binary payloads.
    restore=bytearray(b)
    changed=set()
    for channel in a['channels']:
        tar=channel['target']
        name=g['nodes'][tar['node']]['name']
        k=name,tar['path']
        t,x,mode=tracks[k]
        ot,ox,om=base[k]
        vt,vx,vm=embedded[k]
        assert np.array_equal(t,ot) and np.array_equal(t,vt) and mode==om==vm
        if np.array_equal(x,ox):continue
        assert mode=='STEP' and k[1]=='translation' and np.array_equal(ox,vx)
        assert re.fullmatch(r'Wheel[0-3]__(?:tread(?:[0-9]|1[0-5])__4|sole(?:[0-9]|1[0-5])__[0-3])',name)
        assert np.array_equal(x[[0,-1]],ox[[0,-1]])
        assert abs(np.linalg.norm(x.astype(float)-ox,axis=1).max()*1000-.03)<.0001
        vx[:]=x
        changed.add(name)
    assert len(changed)==320
    for (name,prop),(_,v,_) in paths(d,restore).items():
        if name in changed and prop=='translation':v[:]=base[name,prop][1]
    assert restore==b0
    # Reverse just the new wheel translations and demand a byte-exact original VRM BIN.
    restored=bytearray(data)
    for (name,prop),(_,v,_) in paths(dict(g,animations=[a]),restored).items():
        if name in changed and prop=='translation':v[:]=base[name,prop][1]
    assert restored==raw
    g['asset']['generator']='72TS4052 H / normal r08 wheel contact'
    g['extensions']['VRMC_vrm']['meta']['version']='WIP-TS350-H-r08-wheel'
    g['nodes'][names(g)['TS350_Seat']]['extras']['source']=meta['sha']
    dest.parent.mkdir(exist_ok=True)
    save(dest,pack(g,data))
    gg,bb=unpack(dest)
    assert gg==g and bb==data
    for key,(_,v,_) in paths(dict(gg,animations=gg['animations'][:1]),bb).items():
        if key[0] in changed:assert np.array_equal(v,tracks[key][1])
    for name,digest in prev['files'].items():
        assert sha(old.parent/name)==digest
        save(dest.parent/name,(old.parent/name).read_bytes())
    info=dict(prev,sha=sha(dest),carrier=meta['sha'],normal=sha(vrm),core=meta['core'],
              previous=sha(old),changedTranslations=len(changed),restoredBinaryIdentical=True)
    save(dest.parent/'build.json',dump(info))
    print('4052 integrated',info['sha'],flush=True)

def select(version):
    file,source=(old,carrier('4052')) if version=='r07' else (dest,newglb)
    ref.target=check.target=lambda k:file
    ref.carrier=check.carrier=lambda k:source
    ref.src=file.parent.parent
    ref.pins={'4052':sha(file)}
    return file

def stage(trial):
    # Reuse the complete r07 playback test. Hook the extra measurements into the same LateUpdate.
    trial.mkdir(exist_ok=True,parents=True)
    items=[]
    for version in ('r07','r08'):
        file=select(version)
        folder=trial/version
        folder.mkdir(exist_ok=True)
        item=ref.prepare('4052',folder)
        item['version']=version
        (folder/'location.txt').write_text(str(ref.src),encoding='utf8')
        items.append(item)
    assert items[0]['timesSHA']==items[1]['timesSHA']
    harness=here.parent/'TSArmoredR07.cs.txt'
    for name,h in original['scripts'].items():
        assert sha(harness if name==harness.name else ref.player/name)==h
    s=harness.read_text(encoding='utf8').replace('TSArmoredR07','TS4052Contact').replace('R07H','H4052')
    def edit(find,sub):
        nonlocal s
        assert s.count(find)==1,find
        s=s.replace(find,sub)
    edit('static string dir =>','static string home =>')
    edit('public static void Begin()', 'string dir => Path.Combine(home,item.version);\n    Ground4052 ground;\n    public static void Begin()')
    edit('Path.Combine(dir,"inputs.json")','Path.Combine(home,"inputs.json")')
    edit('string id,sha,file;', 'string id,sha,file,version;')
    edit('frame=bad=other=0;', 'ground=new Ground4052(meshes,times,dir);frame=bad=other=0;')
    edit('signals?.Dispose();','ground?.Dispose();signals?.Dispose();')
    edit('log.Dispose();signals.Dispose();','ground.Finish();ground.Dispose();ground=null;log.Dispose();signals.Dispose();')
    edit('var weights=keys.Select','ground.Record(frame);\n        var weights=keys.Select')
    # Side-on image of the deck. Raw measurements, not pixels, determine contact.
    edit('if(frame==0 || (cycle', '''if(frame==300){
            var center=core.position+Vector3.up*.12f;
            Shot(center,Vector3.left,.37f,"-side");
            Shot(core.position+Vector3.up*.26f,new Vector3(-.70f,.28f,-1).normalized,.48f,"-deployed");
        }
        if(frame==0 || (cycle''')
    files={'TS4052Contact.cs':s.encode(),'Ground4052.cs':(here/'Ground4052.cs.txt').read_bytes(),
           'Height.compute':(here/'Height.compute.txt').read_bytes()}
    for n in ('TS350Player','TS350Playback'):files[n+'.cs']=(ref.player/(n+'.cs.txt')).read_bytes()
    scripts={}
    for name,content in files.items():
        save(trial/name,content)
        scripts[name]=sha(trial/name)
    save(trial/'inputs.json',dump(dict(items=items,scripts=scripts)))

if __name__=='__main__':
    build()
    if len(sys.argv)>1:stage(Path(sys.argv[1]))

