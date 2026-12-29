"""Join the original r06 mechanisms to the two r05c hemispheres and 38 guides.
No mesh conversion, source retargeting, or synchronized Blender/Unity processes.
"""
from pathlib import Path
import hashlib, json, struct
import numpy as np

HERE=Path(__file__).resolve().parent
NORMAL=HERE.parent/'Normal-72TS-Roundtrip-r06'
EXTERIOR=HERE.parent/'Armed37-Check-r07'/'Core350-H-r02'
EXTERIOR_IDS={'4030':'e26561995bcf','4052':'f791aca8220f','4060':'affdc0fc7ccc'}
SOURCES=(*EXTERIOR_IDS,'4060-drive')
def read(q):
    return json.loads(q.read_text('utf-8-sig'))
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):
    raw=p.read_bytes()
    tag,ver,sz,n,t=struct.unpack_from('<4s4I',raw)
    assert tag==b'glTF' and ver==2 and sz==len(raw) and t==0x4e4f534a
    assert struct.unpack_from('<I4s',raw,20+n)==(len(raw)-28-n,b'BIN\0')
    return json.loads(raw[20:20+n]),raw[28+n:]
def array(g,b,i):
    a=g['accessors'][i];v=g['bufferViews'][a['bufferView']]
    assert not v.get('byteStride') and a['componentType'] in [5126,5125]
    cols={'VEC2':2,'VEC3':3,'VEC4':4,'SCALAR':1}[a['type']]
    return np.frombuffer(b,'<f' if a['componentType']==5126 else '<I',count=a['count']*cols,offset=v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,cols)
def pack(g,b):
    g['buffers']=[dict(byteLength=len(b))]
    j=json.dumps(g,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
    j+=b' '*(-len(j)%4)
    return struct.pack('<4s4I',b'glTF',2,28+len(j)+len(b),len(j),0x4e4f534a)+j+struct.pack('<I4s',len(b),b'BIN\0')+b
def files(tag):
    k=tag[:4]
    return NORMAL/(tag+'.glb'),EXTERIOR/('72TS'+k+'-H-r05c.glb'),HERE/('72TS'+tag+'-Shell.glb')
def make(tag):
    k=tag[:4];drive=tag.endswith('-drive')
    normal,source,out=files(tag)
    expected=(read(NORMAL/'drive-readback.json') if drive else next(x for x in read(NORMAL/'readback.json') if x['file']==normal.name))
    assert sha(normal)==expected['sha256'] and sha(source).startswith(EXTERIOR_IDS[k])
    g,b=load(normal);h,raw=load(source);buf=bytearray(b)
    a,=g['animations'];old,=h['animations']
    assert g['materials']==h['materials'][:11]
    g['materials']+=h['materials'][11:17]
    g['textures']=h['textures'];g['samplers']=h['samplers'];g['images']=[]
    def blob(d):
        j=len(g['bufferViews'])
        g['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=len(d)))
        buf.extend(d);buf.extend(bytes(-len(buf)%4))
        return j
    def add(values):
        x=np.ascontiguousarray(values)
        idx=x.dtype.kind=='u'
        x=x.astype('<u4' if idx else '<f4',copy=False)
        n=len(g['accessors']);width=1 if x.ndim==1 else x.shape[1]
        g['accessors'].append(dict(bufferView=blob(x.tobytes()),componentType=5125 if idx else 5126,
           count=len(x),type=['','SCALAR','VEC2','VEC3','VEC4'][width],min=np.atleast_1d(x.min(0)).tolist(),max=np.atleast_1d(x.max(0)).tolist()))
        return n
    for im in h['images']:
        v=h['bufferViews'][im['bufferView']];s=v['byteOffset']
        g['images'].append(dict(im,bufferView=blob(raw[s:s+v['byteLength']])))
    # Interior samples are at frames 19..223 (inclusive). STEP changes occur halfway
    # between adjacent quarter-frame probes. Keep every one of the 205 local poses.
    if not drive:
        a['name']='CoreDeploy'
        frames=np.arange(205,dtype=float)+19
        frames[1:118]-=.125
        # Match the forward transition at t+0.875 to its return at 242-t-0.875.
        frames[118:]=np.arange(117,204)+19+.125
        clock=add(frames/24)
        for sampler in a['samplers']:
            assert sampler['interpolation']=='STEP' and g['accessors'][sampler['input']]['count']==205
            sampler['input']=clock
        # r06's original defaults are the open pose. Park every moving node at key zero.
        for ch in a['channels']:
            target=ch['target'];idx=a['samplers'][ch['sampler']]['output']
            g['nodes'][target['node']][target['path']]=array(g,b,idx)[0].tolist()
    remap={};copied={}
    def copy(i):
        if i not in copied:copied[i]=add(array(h,raw,i))
        return copied[i]
    root=g['nodes'][0]
    root['name']='72TS'+tag+' r06 shell'
    root['extras']=dict(normal=sha(normal),shell=sha(source),scope='core only',frames=175 if drive else 243,fps=8 if drive else 24)
    for i,o in enumerate(h['nodes']):
        if not o['name'].startswith(('Shell__','ShellRail__')):continue
        node=dict(o);mesh=h['meshes'][node['mesh']]
        node['mesh']=len(g['meshes'])
        g['meshes'].append(mesh)
        for p in mesh['primitives']:
            assert p['material']<17
            p['attributes']={k:copy(j) for k,j in p['attributes'].items()}
            p['indices']=copy(p['indices'])
        remap[i]=len(g['nodes']);root['children'].append(remap[i]);g['nodes'].append(node)
    assert len(remap)==40
    if not drive:
        # H-r05c records 77 poses including endpoints, one per quarter frame.
        # The middle dwell is extended to fit all the interior keys at original speed.
        lead=np.r_[0.,(np.arange(1,77)-.5)/4]
        shell_clock=add(np.r_[lead,242-lead[1:][::-1],242]/24)
    count=0
    for channel in old['channels']:
        obj=channel['target']['node']
        if obj not in remap:continue
        s=old['samplers'][channel['sampler']]
        assert s['interpolation']=='STEP' and channel['target']['path']=='translation'
        ts=array(h,raw,s['input']).ravel()*24;x=array(h,raw,s['output'])
        assert np.allclose(ts[:77],197.875+np.arange(77)*.25,atol=.0001,rtol=0)
        assert np.array_equal(x[:77],x[-77:][::-1]) and (x[76:-76]==x[76]).all()
        idx=remap[obj];count+=1
        if drive:
            g['nodes'][idx]['translation']=x[76].tolist()
        else:
            values=np.vstack((x[:77],x[-76:],x[0]))
            a['channels'].append(dict(sampler=len(a['samplers']),target=dict(node=idx,path='translation')))
            a['samplers'].append(dict(interpolation='STEP',input=shell_clock,output=add(values)))
    assert count==38
    for obj in g['nodes']+g['meshes']:obj['name']=obj['name'].replace('/','__')
    assert len(set(o['name'] for o in g['nodes']))==len(g['nodes'])
    g['asset']['generator']='72TS r06 shell clearance study'
    out.write_bytes(pack(g,buf))
    print(out.name,sha(out)[:12],len(g['nodes'])-1,flush=True)
if __name__=='__main__':
    for tag in SOURCES:make(tag)
