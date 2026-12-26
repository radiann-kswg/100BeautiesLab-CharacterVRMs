"""Transfer the selected 82 and 225 surfaces to indexed VRM meshes, preserving clips."""
from pathlib import Path
import sys, json
import numpy as np
from collections import defaultdict

out=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(out.parent))
from review import File, assets
from packet import digest, tag
cache=out.parents[5]/'.cache/stance-selected/faces'

def blade(rows):
    from Blade82 import compare as b
    for k,name,v,t,pr in b.parts:
        if k not in (4,11,82,83): continue
        norm=b.m.get(pr['attributes']['NORMAL'])
        for i,(tr,w) in enumerate(b.islands(v,t)):
            if (k==11 and w[:,2].max()>300) or (k in (82,83) and w[:,1].max()>1030):continue
            rows[k].append((name+' '+str(i),np.c_[w,norm[tr.ravel()]]))
    for label,raw,slots in [('Foil',b.foil('A'),{2:61,3:82,1:83,10:84,0:85}),
                            ('Jaw',b.panels('A'),{2:4,3:11})]:
        xyz=b.batch(raw)[:,:6].reshape(-1,3,6)
        colors=np.array([c for c,t in raw])
        assert set(colors)==set(slots)
        for color,k in slots.items():
            rows[k].append((label+' '+str(color),xyz[colors==color].reshape(-1,6)))
    return sum(len(x) for x in b.model('A').values())//3

def carriers(rows,m):
    from Feed225.feed import Feed
    slots={mesh['name']:k for k,mesh in enumerate(m.doc['meshes'])}
    class Transfer(Feed):
        def push(self,xyz,norm,mat,what=None,can_hide=False):
            super().push(xyz,norm,mat,what,can_hide)
            k=self.source_index
            if k is None:
                k=slots['chest '+mat]
                label='Guide '+mat+' '+str(len(rows[k]))
            else:
                if not m.doc['meshes'][k]['name'].startswith('chest '):return
                label=self.source_label
            rows[k].append((label,self.arr[-1][:,:6]))
    return Transfer('A').raw

def patch(m,n,rows):
    edits={}
    ranges={}
    def replace(i,x):
        a=m.doc['accessors'][i]
        k=a['bufferView']
        assert k not in edits and not a.get('byteOffset') and 'byteStride' not in m.doc['bufferViews'][k]
        ty={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']]
        if ty!='<f4':assert x.min()>=0 and x.max()<=np.iinfo(ty).max
        val=np.asarray(x,dtype=ty)
        if 'min' in a:a.update(min=val.min(0).tolist(),max=val.max(0).tolist())
        a['count']=len(val)
        edits[k]=val.tobytes()
    for node in m.nodes:
        k=node.get('mesh')
        if k not in rows:continue
        mesh=m.doc['meshes'][k]
        pr,=mesh['primitives']
        a=pr['attributes']
        assert set(a)=={'POSITION','NORMAL','JOINTS_0','WEIGHTS_0'}
        ix=m.get(pr['indices']).ravel()
        xyz=np.vstack([x for name,x in rows[k]]).astype('f')
        if len(ix)==len(xyz) and np.max(abs(m.get(a['POSITION'])[ix]*1000-xyz[:,:3]))<.0002:continue
        if n=='82' and k==85:
            assert node['name']=='leftHand Input' and pr['material']==8
            pr['material']=0
            node['name']=mesh['name']='leftHand Plate'
        j,=np.unique(m.get(a['JOINTS_0'])[:,0])
        vv,ind=np.unique(xyz,axis=0,return_inverse=True)
        assert np.allclose(np.linalg.norm(vv[:,3:],axis=1),1,atol=.001)
        replace(a['POSITION'],vv[:,:3]*.001)
        replace(a['NORMAL'],vv[:,3:])
        replace(a['JOINTS_0'],np.tile([j,0,0,0],(len(vv),1)))
        replace(a['WEIGHTS_0'],np.tile([1,0,0,0],(len(vv),1)))
        replace(pr['indices'],ind.reshape(-1,1))
        entries=ranges[node['name']]=[]
        cursor=0
        for name,x in rows[k]:
            entries.append([name,cursor,len(x)//3])
            cursor+=len(x)//3
    old=m.bin
    m.bin=bytearray()
    for i,v in enumerate(m.doc['bufferViews']):
        start=v.get('byteOffset',0)
        data=edits.get(i,old[start:start+v['byteLength']])
        m.bin.extend(bytes(-len(m.bin)%4))
        v.update(byteOffset=len(m.bin),byteLength=len(data))
        m.bin.extend(data)
    return ranges,edits

def write(n):
    if n=='82':
        base,=(out.parents[1]/'Axis'/tag(n)).glob('*.vrm')
    else:
        base,=assets.glob('*/Armed/'+tag(n)+'/*.vrm')
    assert digest(base)==digest(next((out.parents[1]/'Axis'/tag(n)).glob('*.vrm')))
    target=out.parent/'Supports/82/BaseA' if n=='82' else out/tag(n)
    target.mkdir(exist_ok=True)
    path=target/base.name
    m=File(base)
    rows=defaultdict(list)
    count=blade(rows) if n=='82' else carriers(rows,m)
    ranges,edits=patch(m,n,rows)
    phase=[]
    if n=='225':
        from pitch import align_phase, phase_mesh, uniform_caps
        edits.update(align_phase(m))
        caps=uniform_caps(m)
        assert caps==[f'Pallet{i:02d}' for i in range(0,31,5)]
        phase=[node['name'] for node in m.nodes if 'mesh' in node and phase_mesh(node['name'])]
        assert len(phase)==62
    cache.mkdir(exist_ok=True,parents=True)
    (cache/(n+'.json')).write_text(json.dumps(ranges),encoding='utf8')
    test=cache/base.name
    m.write(test)
    ref,v=File(base),File(test)
    for field in ['animations','skins','extensions','materials']:
        assert v.doc[field]==ref.doc[field]
    for i,a in enumerate(ref.doc['accessors']):
        if a['bufferView'] not in edits:assert np.array_equal(ref.get(i),v.get(i))
    points=[]
    tris=0
    for mesh in v.doc['meshes']:
        pr,=mesh['primitives']
        a=pr['attributes']
        assert np.all(v.get(a['WEIGHTS_0'])==[1,0,0,0])
        xyz=v.get(a['POSITION'])
        ix=v.get(pr['indices']).ravel()
        assert np.isfinite(xyz).all() and ix.max()<len(xyz)
        tris+=len(ix)//3
        points.append(xyz*1000)
    assert tris==count and tris<=250000,(tris,count)
    if path.exists() and digest(path)!=digest(test):raise FileExistsError(path)
    path.write_bytes(test.read_bytes())
    files={}
    for file in base.parent.glob('*-Armored-*.json'):
        (target/file.name).write_bytes(file.read_bytes())
        files[file.name]=digest(file)
    assert len(files)==3
    p=np.vstack(points)
    report=dict(source=digest(base),output=digest(path),triangles=tris,bones=len(v.joints),
                materials=len(v.doc['materials']),changed=list(ranges)+phase,sidecars=files,
                boundsMm=np.array([p.min(0),p.max(0)],float).round(3).tolist())
    if phase:
        report['alignedPitch']=phase
        report['fixedMarkerOnly']=caps
    (target/'faces.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(n,report['output'],tris,report['boundsMm'])
if __name__=='__main__':write(sys.argv[1])
