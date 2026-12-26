"""Build 7274IS06 A from the r3 source and the reviewed Drive06 profiles."""
from pathlib import Path
from collections import defaultdict
import sys,json
import numpy as np

root=Path(__file__).resolve().parents[1]
source=root.parent/'Drive06'
sys.path.insert(0,str(source))
import study as draft
from packet import File,digest

out=root/'7274IS06'
cache=root.parents[5]/'.cache/stance-selected/drive'
cache.mkdir(parents=True,exist_ok=True)
draft.cache=cache
src=draft.src
keys=[src.nodes[j]['name'] for j in src.joints]

def groups(m):
    for node in m.nodes:
        if 'mesh' not in node:continue
        p,=m.doc['meshes'][node['mesh']]['primitives']
        a=p['attributes']
        j,=np.unique(m.get(a['JOINTS_0'])[:,0])
        assert np.all(m.get(a['WEIGHTS_0'])==[1,0,0,0])
        yield node['name'],keys[j],p

def refresh(m,index,data,edits):
    a=m.doc['accessors'][index]
    v=a['bufferView']
    assert v==index and not a.get('byteOffset')
    ty={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']]
    x=np.asarray(data,dtype=ty)
    if 'min' in a:a.update(min=x.min(0).tolist(),max=x.max(0).tolist())
    a['count']=len(x)
    edits[v]=x.tobytes()

def repack(m,edits):
    original=m.bin
    m.bin=bytearray()
    for i,view in enumerate(m.doc['bufferViews']):
        start=view.get('byteOffset',0)
        raw=edits.get(i,original[start:start+view['byteLength']])
        m.bin.extend(bytes(-len(m.bin)%4))
        view.update(byteOffset=len(m.bin),byteLength=len(raw))
        m.bin.extend(raw)

def write():
    out.mkdir(parents=True,exist_ok=True)
    target=out/draft.vrm.name
    model=File(draft.vrm)
    edits={}
    class Selected(draft.Drive):
        def push(self,xyz,norm,mat,what=None,can_hide=False):
            self.names.append(mat)
            super().push(xyz,norm,mat,what,can_hide)
        def __init__(self):
            self.names=[]
            super().__init__('A')
    a=Selected()
    cursor=0
    parts={}
    for name,key,p in groups(model):
        if key=='Core':
            cursor+=1
            continue
        attrs=p['attributes']
        ranges=[];count=0;rows=[]
        for label,first,n in draft.labels[name]:
            x=a.arr[cursor]
            assert a.names[cursor]==model.doc['materials'][p['material']]['name'][3:]
            cursor+=1
            if label.removeprefix('Armor ').partition('.')[0]=='Tread block':
                assert n==44 and len(x)==60
            else:assert len(x)==n*3
            ranges.append([label,count,len(x)//3])
            count+=len(x)//3
            rows.append(x[:,:6])
        xyz=np.vstack(rows)
        ix=src.get(p['indices']).ravel()
        old=src.get(attrs['POSITION'])
        if len(ix)==len(xyz):
            delta=xyz[:,:3]-old[ix]*1000.
            if np.abs(delta).max()<.0001:continue
            # Keep the existing vertex and normal indices for translated rigid pieces.
            pos=old.copy()
            pos[ix]=old[ix]+np.rint(delta)*.001
            assert np.max(np.abs(pos[ix]*1000.-xyz[:,:3]))<.001
            refresh(model,attrs['POSITION'],pos,edits)
        else:
            # Recover indexed treads without welding vertices across hard edges.
            assert 'Wheel' in key
            parts[name]=ranges
            x,ids=np.unique(xyz,axis=0,return_inverse=True)
            for attr,val in [('POSITION',x[:,:3]*.001),('NORMAL',x[:,3:]),
                             ('JOINTS_0',np.tile([keys.index(key),0,0,0],(len(x),1))),
                             ('WEIGHTS_0',np.tile([1,0,0,0],(len(x),1)))]:
                refresh(model,attrs[attr],val,edits)
            refresh(model,p['indices'],ids.reshape(-1,1),edits)

    # Move each parent pivot and its recoil child together. The actuator curve
    # stays in its parent's local space, so VRM and sidecars keep the same keys.
    offset={k:np.zeros(3) for k in keys}
    for bone in draft.stations:
        i=int(bone[-1])
        offset[bone]=np.array(a.offsets[bone])*.001
        offset[bone[:-7]+['UpperArm','LowerArm','Hand'][i]]=offset[bone]
    parents={c:v['name'] for v in model.nodes for c in v.get('children',[])}
    ibid=model.skin['inverseBindMatrices']
    ib=src.get(ibid).reshape(-1,4,4).transpose(0,2,1).copy()
    for i,j in enumerate(model.joints):
        k=keys[i]
        if not offset[k].any():continue
        node=model.nodes[j]
        shift=offset[k]-offset[parents[j]]
        if shift.any():node['translation']=(np.array(node['translation'])+shift).tolist()
        assert np.allclose(ib[i,:3,:3],np.eye(3))
        ib[i,:3,3]-=offset[k]
    refresh(model,ibid,ib.transpose(0,2,1).reshape(-1,16),edits)
    repack(model,edits)
    fixed=defaultdict(list)
    for mat,x in zip(a.names[cursor:],a.arr[cursor:]):
        fixed[mat].append(x)
    for mat,groupset in fixed.items():
        vs=np.vstack(groupset)
        data,ids=np.unique(vs[:,:6],axis=0,return_inverse=True)
        model.add('chest','IS '+mat,data[:,:3]*.001,data[:,3:],ids.reshape(-1,1))
        first=0;ranges=[]
        for i,x in enumerate(groupset):
            ranges.append(['Drive '+mat+' '+str(i+1),first,len(x)//3])
            first+=len(x)//3
        parts[model.nodes[-1]['name']]=ranges
    (cache/'parts.json').write_text(json.dumps(parts),encoding='utf8')
    model.write(target)
    report=dict(model='7274IS06',variant='A',source=digest(draft.vrm),output=digest(target),
                offsetsMm={k:(1000*v).round(3).tolist() for k,v in offset.items() if v.any()})
    q=File(target)
    for sub in ['materials','animations','extensions']:
        assert q.doc[sub]==src.doc[sub]
    for clip in q.doc['animations']:
        for samp in clip['samplers']:
            for k in ['input','output']:assert np.array_equal(src.get(samp[k]),q.get(samp[k]))
    report['motion']={}
    for suffix in ('cycle','tray','lights'):
        p,=draft.vrm.parent.glob('*-Armored-'+suffix+'.json')
        (out/p.name).write_bytes(p.read_bytes())
        report['motion'][suffix]=digest(out/p.name)
    xyz=[];counts={}
    for name,key,p in groups(q):
        pos=q.get(p['attributes']['POSITION'])
        ix=q.get(p['indices']).ravel()
        assert np.allclose(np.linalg.norm(q.get(p['attributes']['NORMAL']),axis=1),1,atol=1.e-5)
        xyz.append(pos[ix]*1000)
        counts[key]=counts.get(key,0)+len(ix)//3
    v=np.vstack(xyz)
    assert len(v)==3*a.raw and a.raw==246469
    assert len(q.doc['materials'])<=40
    assert np.allclose(v.min(0),a.bound[0]) and np.allclose(v.max(0),a.bound[1])
    assert np.max(abs(v[:len(v)-sum(len(x) for x in a.arr[cursor:])]-a.data[:sum(len(x) for x in a.arr[:cursor]),:3]))<.001
    report.update(triangles=a.raw,materials=len(q.doc['materials']),bones=len(keys),
                  boundsMm=np.array([v.min(0),v.max(0)],float).round(4).tolist(),rigid=counts)
    (out/'drive.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print('06-A',report['output'],a.raw,report['offsetsMm'])

if __name__=='__main__':write()
