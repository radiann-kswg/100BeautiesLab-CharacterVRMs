"""72TS H. Reuse the first skin and the weapon cycle from the archived production VRMs.

Writer, motion, rigid skinning and binding math follow the Core350-VRM-r01
production scripts. The former carrier and all former normal skins are discarded.
"""
import hashlib
import json
import struct
from collections import defaultdict
from copy import deepcopy
from pathlib import Path
import numpy as np

C = np.array([[1.,0.,0.],[0.,0.,-1.],[0.,1.,0.]])
DTS = {5126:"<f4", 5123:"<u2", 5125:"<u4"}
WIDTH = {"SCALAR":1, "VEC2":2, "VEC3":3, "VEC4":4, "MAT4":16}
RIG = Path(__file__).resolve().parent.parent/"Armed37-Check-r07/Core350-VRM-r01"
PINS = {
    "4030": "1f3d3e545e6e06f14400ec61c9911ea7b7baf942c3f9b36d7ce049aff742e8e4",
    "4052": "b61780f3463cdcb480dc38fe513fe047dc599d63913ebe4887e73255107fe8d7",
    "4060": "749d89128978a34696584eef13d5521780352d7b2d80c5a4e75a96e47550c37f",
}


def base(k):
    f = RIG/("72TS"+k)/f"72TS{k}-Armored-WIP.vrm"
    assert sha(f) == PINS[k]
    return f


def exterior(k, original):
    g = deepcopy(original)
    lookup = names(g)
    seat = lookup["TS350_Seat"]
    assert g["nodes"][lookup[k+"_Core_1"]].pop("children") == [seat]
    g["nodes"] = g["nodes"][:seat]
    g["scenes"][0]["nodes"] = [i for i in g["scenes"][0]["nodes"] if i < seat]
    g["materials"] = g["materials"][:next(i for i,m in enumerate(g["materials"]) if m["name"]=="ivory")]
    for label in ("images", "textures", "samplers"):
        g.pop(label)
    return g


def armor(k, original, raw, w):
    audit = read(base(k).parent/"audit.json")
    assert audit["sha"] == PINS[k]
    mesh0 = original["meshes"][0]
    parts = []
    for pr in mesh0["primitives"]:
        attrs = {k:array(original,raw,i) for k,i in pr["attributes"].items()}
        parts.append(w.primitive(pr["material"],attrs,array(original,raw,pr["indices"])))
    w.g["meshes"].append(dict(name=mesh0["name"], primitives=parts))
    skin = deepcopy(original["skins"][0])
    skin["inverseBindMatrices"] = w.copyacc(original,raw,skin["inverseBindMatrices"])
    w.g["skins"].append(skin)
    return audit["removed"]


def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()


def read(f):return json.loads(f.read_text('utf-8-sig'))


def unpack(file):
    buf=file.read_bytes()
    h,ver,n,j,t=struct.unpack_from('<4sIII4s',buf)
    size,kind=struct.unpack_from('<I4s',buf,j+20)
    doc=json.loads(buf[20:j+20])
    assert (h,ver,n,t,kind)==(b'glTF',2,len(buf),b'JSON',b'BIN\0')
    assert size==n-28-j==doc['buffers'][0]['byteLength']
    return doc,buf[28+j:]


def pack(d,data):
    data.extend(bytes(-len(data)%4))
    d['buffers'][0]['byteLength']=len(data)
    header=json.dumps(d,ensure_ascii=False,allow_nan=False,separators=(',',':')).encode()
    header+=b' '*(-len(header)%4)
    return struct.pack('<4sIII4s',b'glTF',2,len(header)+len(data)+28,len(header),b'JSON')+header+struct.pack('<I4s',len(data),b'BIN\0')+data


def clean(s):return s.replace('/','__')


def Rquat(q):
    x,y,z,w=(q/np.linalg.norm(q,axis=1,keepdims=True)).T
    rot=np.stack((1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+y*w),2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x),2*(x*z-y*w),2*(y*z+w*x),1-2*(x*x+y*y)),1).reshape(-1,3,3)
    return C@rot@C.T


def mat(q):return C.T@Rquat(np.atleast_2d(np.asarray(q,dtype=float)))@C


def names(g):return {clean(n['name']):i for i,n in enumerate(g['nodes'])}


def paths(g,b):
    a,=g['animations'];out={}
    for c in a['channels']:
        s=a['samplers'][c['sampler']];n=g['nodes'][c['target']['node']];key=clean(n['name']),c['target']['path']
        times=array(g,b,s['input']).ravel()
        assert np.isfinite(times).all() and (np.diff(times)>0).all() and key not in out
        out[key]=times,array(g,b,s['output']),s['interpolation']
    return out


def array(d,data,i):
    a=d['accessors'][i]
    view=d['bufferViews'][a['bufferView']]
    assert not view.get('byteStride') and not a.get('byteOffset',0)
    result=np.frombuffer(data,DTS[a['componentType']],count=a['count']*WIDTH[a['type']],offset=view['byteOffset']).reshape(a['count'],-1)
    assert result.nbytes==view['byteLength'] and view['byteOffset']%4==0
    return result


def mesh(g,b,n):
    ps=g['meshes'][n['mesh']]['primitives']
    for p in ps:
        attr=p['attributes'];assert p.get('mode',4)==4
        v=array(g,b,attr['POSITION'])
        f=array(g,b,p['indices']).reshape(-1,3) if 'indices' in p else np.arange(len(v)).reshape(-1,3)
        assert f.min()>=0 and f.max()<len(v) and np.isfinite(v).all()
        yield v,f,p


def parent_of(g):
    return {j:i for i,n in enumerate(g['nodes']) for j in n.get('children',[])}


def world(g):
    # All nodes are rigid. Column vectors in GLTF coordinates, metres.
    W=np.zeros((len(g['nodes']),4,4))
    def walk(i,p):
        n=g['nodes'][i];assert 'matrix' not in n and 'scale' not in n and W[i,3,3]==0
        m=np.eye(4);m[:3,3]=n.get('translation',[0,0,0])
        if 'rotation' in n:m[:3,:3]=mat(n['rotation'])[0]
        W[i]=p@m
        for j in n.get('children',[]):walk(j,W[i])
    for i in g['scenes'][0]['nodes']:walk(i,np.eye(4))
    assert (W[:,3,3]==1).all()
    return W


def count(g):
    return sum(g['accessors'][p['indices']]['count']//3 for m in g['meshes'] for p in m['primitives'])


class Writer:
    def __init__(self,g):
        self.g=g;self.b=bytearray()
        for key in ('accessors','bufferViews','meshes','skins','animations'):g[key]=[]
    def blob(self,v):
        self.b.extend(bytes(-len(self.b)%4));i=len(self.g['bufferViews'])
        self.g['bufferViews'].append(dict(buffer=0,byteOffset=len(self.b),byteLength=len(v)))
        self.b.extend(v)
        return i
    def acc(self,a,kind=5126,bounds=False):
        x=np.ascontiguousarray(a,dtype=DTS[kind]);assert x.ndim==2 and len(x)>0
        if kind==5126:assert np.isfinite(x).all()
        i=len(self.g['accessors'])
        d=dict(bufferView=self.blob(x.tobytes()),componentType=kind,count=len(x),
               type={1:'SCALAR',2:'VEC2',3:'VEC3',4:'VEC4',16:'MAT4'}[x.shape[1]])
        if bounds:d.update(min=x.min(0).tolist(),max=x.max(0).tolist())
        self.g['accessors'].append(d)
        return i
    def copyacc(self,d,b,i):
        return self.acc(array(d,b,i),d['accessors'][i]['componentType'],'min' in d['accessors'][i])
    def primitive(self,mat,attrs,idx):
        assert len(set(len(v) for v in attrs.values()))==1
        ii=self.acc(idx.reshape(-1,1),5125)
        return dict(attributes={k:self.acc(v,5123 if k=='JOINTS_0' else 5126,k=='POSITION') for k,v in attrs.items()},indices=ii,material=mat)


def motion(k,h,raw,d,b,w,mapping):
    g=w.g
    act=deepcopy(d['animations'][0]);clock={};parents=parent_of(h);rest=world(h)
    axes=C.T
    assert len(act['samplers'])==len(act['channels'])
    for chan in act['channels']:
        s=act['samplers'][chan['sampler']];key=chan['target'];src=key['node'];n=d['nodes'][src]['name']
        if s['input'] not in clock:clock[s['input']]=w.copyacc(d,b,s['input'])
        s['input']=clock[s['input']]
        i=mapping[src];key['node']=i
        if n.startswith(k+'_'):
            assert '_Door_' in n and s['interpolation']=='LINEAR'
            val=array(d,b,s['output']).astype('d')
            if key['path']=='translation':
                val=val@axes.T+d['nodes'][0]['translation']-rest[parents[i],:3,3]
            else:
                val[:,:3]=val[:,:3]@axes.T
                for j in range(1,len(val)):
                    if np.dot(val[j-1],val[j])<0:val[j]*=-1
            s['output']=w.acc(val)
        else:s['output']=w.copyacc(d,b,s['output'])
    # Keep the authored 96-frame weapon cycle. Do not expose a second, obsolete tray motion.
    cycle,=[deepcopy(a)for a in h['animations'] if a['name']=='cycle']
    cache={}
    for s in cycle['samplers']:
        for key in ('input','output'):
            if s[key] not in cache:cache[s[key]]=w.copyacc(h,raw,s[key])
            s[key]=cache[s[key]]
    g['animations']=[act,cycle]


def insert(k,w,d,b):
    g=w.g;lookup=names(g);seat=lookup[k+'_Core_1'];root=len(g['nodes'])
    g['nodes'][seat].setdefault('children',[]).append(root)
    g['nodes'].append(dict(name='TS350_Seat',rotation=d['nodes'][0]['rotation'],children=[]))
    mapping={0:root};mesh_nodes=[]
    for j,n in enumerate(d['nodes'][1:],1):
        name=n['name']
        if name.startswith(k+'_'):
            mapping[j]=lookup[name]
            continue
        item=deepcopy(n);mapping[j]=len(g['nodes'])
        if 'mesh' in item:
            mesh_nodes.append(j);del item['mesh']
        g['nodes'].append(item)
    for j,i in mapping.items():
        if j==0 or (not d['nodes'][j]['name'].startswith(k+'_') and 'children'in d['nodes'][j]):
            g['nodes'][i]['children']=[mapping[ix]for ix in d['nodes'][j]['children'] if not d['nodes'][ix]['name'].startswith(k+'_')]
    assert len(mapping)==len(d['nodes'])
    # Reuse the H materials by index (including the colour-corrected 4052 expressions).
    nmat=len(g['materials'])
    assert [x['name'] for x in g['materials']]==[x['name']for x in d['materials'][17:17+nmat]]
    mats={17+i:i for i in range(nmat)}
    for j,ma in enumerate(d['materials']):
        if j in mats:continue
        mats[j]=len(g['materials']);g['materials'].append(deepcopy(ma))
    assert not g.get('images')
    g['images']=[];g['samplers']=d['samplers'];g['textures']=d['textures']
    for im in d['images']:
        v=d['bufferViews'][im['bufferView']];off=v.get('byteOffset',0)
        g['images'].append(dict(im,bufferView=w.blob(b[off:off+v['byteLength']])))
    return mapping,mesh_nodes,mats


def normals(v,f):
    q=v[f]
    x=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    # GLB inspection renderers recompute smooth normals at shared indices.
    normals=np.stack([sum(np.bincount(f[:,j],weights=comp,minlength=len(v)) for j in range(3)) for comp in x.T],axis=-1)
    size=np.linalg.norm(normals,axis=-1)
    bad=size<1e-18
    if np.any(bad):
        fallback=np.zeros_like(normals);fallback[f.ravel()]=np.repeat(x,3,axis=0)
        normals[bad]=fallback[bad];size=np.linalg.norm(normals,axis=-1)
    assert size.min()>0
    return normals/size[:,None]


def collapsed(v,idx):
    a=v[idx].astype('d')
    return ~np.any(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])!=0,axis=1)


def mechanism(k,d,b,w,mapping,ids,mats,zeros):
    g=w.g;bind=world(g)
    root=mapping[0];inv=np.linalg.inv(bind)
    assert abs(bind[root,:3,3]-d['nodes'][0]['translation']).max()<0.0000002
    # Keep each joint palette small. Every triangle has one rigid joint.
    batches=[];limited=128
    for offset in range(0,len(ids),limited):
        members=ids[offset:offset+limited]
        groups=defaultdict(list);bones=[mapping[j]for j in members]
        for joint,j in enumerate(members):
            m=bind[mapping[j]]
            for pos,idx,pr in mesh(d,b,d['nodes'][j]):
                final=(pos.astype('d')@m[:3,:3].T+m[:3,3]).astype('f')
                flat=collapsed(final,idx)
                if flat.any():
                    zero=collapsed(pos,idx);assert not (zero&~flat).any()
                    zeros[d['nodes'][j]['name']]=dict(original=int(zero.sum()),rounded=int((flat&~zero).sum()),total=int(flat.sum()))
                    idx=idx[~flat]
                if not len(idx):continue
                used=np.zeros(len(pos),bool);used[idx.ravel()]=True
                idx=(np.cumsum(used)-1)[idx]
                v=final[used].astype('d')
                n=normals(v,idx)
                uv=pr['attributes'].get('TEXCOORD_0')
                tex=np.zeros((len(v),2),'f') if uv is None else array(d,b,uv)[used]
                groups[mats[pr['material']]].append((v,n,tex,idx,joint,uv is not None))
        primitives=[]
        for ma,items in sorted(groups.items()):
            v,n,uv,ix,joints0,hasuv=zip(*items);counts=[len(x)for x in v]
            j=np.zeros((sum(counts),4),dtype='H');j[:,0]=np.repeat(joints0,counts)
            weight=np.zeros(j.shape,dtype='f');weight[:,0]=1
            attrs=dict(POSITION=np.vstack(v),NORMAL=np.vstack(n),JOINTS_0=j,WEIGHTS_0=weight)
            if any(hasuv):attrs['TEXCOORD_0']=np.vstack(uv)
            f=np.vstack([y.astype(np.int64)+p for y,p in zip(ix,np.cumsum([0]+counts))])
            primitives.append(w.primitive(ma,attrs,f))
        name='TS350_'+k+'_Skin_'+str(len(batches)+1)
        g['scenes'][0]['nodes'].append(len(g['nodes']))
        g['nodes'].append(dict(name=name,mesh=len(g['meshes']),skin=len(g['skins'])))
        g['skins'].append(dict(joints=bones,skeleton=root,inverseBindMatrices=w.acc(inv[bones].transpose(0,2,1).reshape(-1,16))))
        g['meshes'].append(dict(name=name,primitives=primitives))
        batches.append(len(bones))
    return batches
