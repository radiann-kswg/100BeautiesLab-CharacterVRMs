"""Compare saved VRM parts in their original per-material index order."""
import sys,struct,json,hashlib
from pathlib import Path
root=Path(__file__).resolve().parent
cache=Path(sys.argv[1])
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):
    b=p.read_bytes()
    n=struct.unpack_from('<I',b,12)[0]
    g=json.loads(b[20:20+n])
    def data(i):
        v=g['bufferViews'][g['accessors'][i]['bufferView']]
        start=28+n+v.get('byteOffset',0)
        return memoryview(b)[start:start+v['byteLength']]
    parts={}
    for pr in g['meshes'][0]['primitives']:
        indices=data(pr['indices']).cast('I')
        flags=pr['attributes']
        arrays={a:data(i) for a,i in flags.items()}
        widths={a:len(arr)//g['accessors'][flags[a]]['count'] for a,arr in arrays.items()}
        offset=0
        for name,start,nv,nt,slot in pr['extras']['parts']:
            digest=hashlib.sha256()
            for a,w in sorted(widths.items()):
                digest.update(arrays[a][start*w:(start+nv)*w])
            digest.update(struct.pack('<%dI'%(nt*3),*(i-start for i in indices[offset:offset+nt*3])))
            offset+=nt*3
            parts[name,pr['material'],slot]=digest.hexdigest()
        assert offset==len(indices)
    tracks=[sha(data(s['output'])) for a in g['animations'] for s in a['samplers']]
    return g,parts,tracks,sha(b)
compat='--r02' in sys.argv[2:]
old=json.loads((cache/('models-r02.json' if compat else 'models-r01.json')).read_bytes())
for m in old['models']:
    if m['form']=='Armed' or (compat and m['unit'] not in ('72IUS8214','72IUS8216')):
        for x in [m['vrm'],*m['motions'],m['source'],m['inspection']]:
            assert sha((root/x['file']).read_bytes())==x['sha256']
        continue
    p=root/m['vrm']['file']
    oldg,oldp,oldt,h=read(cache/p.name)
    g,parts,tracks,h2=read(p)
    assert h==m['vrm']['sha256']
    assert oldt==tracks and oldg['nodes']==g['nodes'] and oldg['materials']==g['materials']
    for motion in m['motions']:assert sha((root/motion['file']).read_bytes())==motion['sha256']
    different=sorted({k[0] for k in oldp.keys()|parts.keys() if oldp.get(k)!=parts.get(k)})
    dest=root/'Normal'/('r03' if compat else 'r02')/m['unit']
    if compat:
        mark=json.loads((dest/'stamp.json').read_bytes())
        before=json.loads((root/m['stamp']['file']).read_bytes())
        assert set(different)=={mark['plate'],mark['frontLabel'],before['label'],mark['label']},different
    else:
        assert len(different)==1 and different[0].endswith('Crown disc'),different
    r=json.loads((p.parent/'vrm-check.json').read_bytes())
    prior=json.loads((cache/(m['model']+'.json')).read_bytes())
    pairs=set(prior['fixed'])
    if compat:pairs={key.replace(before['label'],mark['label']) for key in pairs}
    assert pairs==set(r['fixed'])
    assert r['movingPairs']==0 and abs(r['heightMm']-prior['heightMm'])<.0001 and abs(r['diameterMm']-prior['diameterMm'])<.0001
    result=dict(model=m['model'],previous=h,current=h2,changed=different,
                unchangedMeshes=r['meshes']-(3 if compat else 1),identicalNodes=len(g['nodes']),identicalMaterials=len(g['materials']),
                identicalTracks=len(tracks))
    result['identicalFixedPairsAfterLabelRename' if compat else 'identicalFixedPairs']=len(r['fixed'])
    result['triangleDelta']=r['triangles']-prior['triangles']
    print(result)
    (dest/'delta.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
