"""Extract only the stationary closed presentation for the armed tray.
The full proof artefacts are inputs, never overwritten. No new mesh or simplification.
"""
from pathlib import Path
import json,struct,hashlib,math
D=Path(__file__).resolve().parent
def glb(path):
    blob=path.read_bytes()
    n=struct.unpack_from('<I',blob,12)[0]
    doc=json.loads(blob[20:20+n])
    def view(i):
        v=doc['bufferViews'][i];a=v.get('byteOffset',0)+n+28
        return blob[a:a+v['byteLength']]
    return doc,view,hashlib.sha256(blob).hexdigest()
def build(source):
    k=source['key']
    original,raw,sha=glb(D/('72TS'+k+'-ShellSupport.glb'))
    assert sha==source['glb_sha256']
    out={n:original[n] for n in ('asset','scenes','scene','materials','samplers','textures')}
    buf=bytearray()
    views=[];accessors=[];meshes=[];ix={}
    def put(i):
        j=len(views);data=raw(i)
        views.append(dict(buffer=0,byteOffset=len(buf),byteLength=len(data)))
        buf.extend(data);buf.extend(b'\0'*(-len(buf)%4))
        return j
    def copy(i):
        if i not in ix:
            ix[i]=len(accessors)
            acc=original['accessors'][i]
            accessors.append(dict(acc,bufferView=put(acc['bufferView'])))
        return ix[i]
    nodes=[dict(name='72TS'+k+' TrayOnly r01',rotation=original['nodes'][0]['rotation'])]
    selected=[]
    for obj in original['nodes'][1:]:
        name=obj['name']
        if name not in ('Landing/post','Landing/pad','Keel') and not name.startswith(('Shell/','ShellRail/')):continue
        selected.append(obj)
        ps=original['meshes'][obj['mesh']]['primitives']
        nodes.append(dict(obj,mesh=len(meshes)))
        meshes.append(dict(name=name,primitives=[dict(p,attributes={s:copy(v) for s,v in p['attributes'].items()},indices=copy(p['indices'])) for p in ps]))
    assert len(selected)==43
    nodes[0]['children']=list(range(1,len(nodes)))
    img=original['images'][0]
    out.update(nodes=nodes,meshes=meshes,accessors=accessors,bufferViews=views,
        images=[dict(img,bufferView=put(img['bufferView']))],buffers=[dict(byteLength=len(buf))])
    js=json.dumps(out,separators=(',',':')).encode();js+=b' '*(-len(js)%4)
    path=D/('72TS'+k+'-TrayOnly.glb')
    path.write_bytes(struct.pack('<4sIIII',b'glTF',2,len(js)+len(buf)+28,len(js),0x4e4f534a)+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
    dst,read,light=glb(path)
    assert dst['buffers'][0]['byteLength']==len(buf)
    assert raw(img['bufferView'])==read(dst['images'][0]['bufferView'])
    assert dst['materials']==original['materials'] and 'animations' not in dst
    # Check every byte of each retained position, index, UV, and all transforms.
    for a,b in zip(selected,dst['nodes'][1:],strict=True):
        assert dict(a,mesh=b['mesh'])==b
        for p,q in zip(original['meshes'][a['mesh']]['primitives'],dst['meshes'][b['mesh']]['primitives'],strict=True):
            assert p['material']==q['material']
            for key,i in dict(p['attributes'],indices=p['indices']).items():
                j=dict(q['attributes'],indices=q['indices'])[key]
                x=original['accessors'][i];y=dst['accessors'][j]
                assert dict(x,bufferView=y['bufferView'])==y and raw(x['bufferView'])==read(y['bufferView'])
    tri=sum(accessors[p['indices']]['count']//3 for m in meshes for p in m['primitives'])
    print(path.name,light[:12],tri,path.stat().st_size)
    return dict(key=k,source=sha,sha256=light,meshes=len(selected),triangles=tri,removed=source['triangles']-tri,
        bytes=path.stat().st_size,byte_match=True,closed_only=True)
if __name__=='__main__':
    rows=[build(r) for r in json.loads((D/'readback.json').read_text('utf8'))]
    (D/'tray-only.json').write_text(json.dumps(rows,indent=2)+'\n','utf8')
