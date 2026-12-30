"""Read-only cross-check of the two dock teams' full core variants."""
from pathlib import Path
import json,hashlib,struct,math,zipfile,sys
HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'72IUS-Dock-r01'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())

def verify(k):
    a=k.startswith('8')
    d=SRC/('8214-pair/candidate' if a else '6264-pair')/k
    c=read(d/'check.json');vi=read(d/'views.json')
    path=next((d/'WithCore' if a else d).glob('*.vrm'))
    assert sha(path)==vi['loaded' if a else 'vrm']
    assert not c['moving' if a else 'movingHits']
    if a:assert sha(path)==read(d/'WithCore/check.json')['sha256']
    for f,h in vi['views' if a else 'files'].items():assert sha(d/f)==h
    with path.open('rb') as io:
        header=io.read(20)
        assert header[:4]==b'glTF' and struct.unpack_from('<I',header,8)[0]==path.stat().st_size
        g=json.loads(io.read(struct.unpack_from('<I',header,12)[0]))
    assert len(g['extensions']['VRMC_vrm']['humanoid']['humanBones'])>=15
    bones={n.get('name') for n in g['nodes']}
    tris=sum(g['accessors'][pr['indices']]['count']//3 for mesh in g['meshes'] for pr in mesh['primitives'])
    assert tris==(read(d/'WithCore/check.json')['triangles'] if a else c['triangles'])
    files=[path];data={}
    for tag,n in [('tray',205),('cycle',96),('lights',96)]:
        f=next(d.glob('*-'+tag+'.json'))
        assert sha(f)==c['files'][f.name]
        obj=read(f)
        assert obj['frames']==n and obj['fps']==24
        if tag=='lights':assert len(obj['weights'])==96
        else:
            for track in obj['tracks']:
                v=track['data'];length=4 if track['rotation'] else 3
                assert track['bone'] in bones and len(v)==n*length and all(map(math.isfinite,v))
                if tag=='tray':assert max(abs(x-y) for x,y in zip(v[:length],v[-length:]))<1e-5
        data[tag]=dict(file=f.name,tracks=len(obj.get('tracks',[])),frames=n)
        files.append(f)
    info=dict(id=k,triangles=tris,files={f.name:sha(f) for f in files},motion=data)
    return files,info

if __name__=='__main__':
    results=[];bundle=[]
    for k in ['8214','8216','6264','62256']:
        files,data=verify(k)
        results.append(data)
        print(k,data['triangles'],len(data['files']))
        bundle.extend((f,k+'/'+f.name) for f in files)
    out=HERE/'72IUS-verified.json'
    out.write_text(json.dumps(results,indent=2)+'\n',encoding='utf-8')
    if len(sys.argv)==2:
        bundle.extend((f,f.name) for f in [out,HERE/'72IUS-Dock.png',HERE/'72IUS.md'])
        with zipfile.ZipFile(sys.argv[1],'x',compression=zipfile.ZIP_STORED) as z:
            for f,entry in bundle:z.write(f,entry)
        with zipfile.ZipFile(sys.argv[1]) as z:
            assert len(z.infolist())==19
            for f,entry in bundle:assert hashlib.sha256(z.read(entry)).hexdigest()==sha(f)
