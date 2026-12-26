"""VRM 1.0 rigid accessory writer. All source accessors and material IDs are retained."""
import json,struct,hashlib,sys
import numpy as np
from pathlib import Path
root=Path(__file__).resolve().parents[3]
units=root/'WIP17-Units10'
target=Path(__file__).resolve().parents[1]/'Models'
cache=root.parents[1]/'.cache/wip17/detail27'
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def origin(n):return units/('Armored/7274IS'+n if n.isdigit() else '755IU/Armored/'+n)
def tag(n):return '7274IS'+n if n.isdigit() else '755IU-'+n
def packet(n):
    folder=target/tag(n)
    if not folder.exists():folder=cache/'trial'/tag(n)
    if not folder.exists():folder=origin(n)
    return next(folder.glob('*-Armored-WIP.vrm'))
class File:
    def __init__(self,path):
        b=path.read_bytes()
        length=struct.unpack_from('<I',b,12)[0]
        self.doc=d=json.loads(b[20:20+length])
        self.bin=bytearray(b[28+length:])
        self.nodes=d['nodes']
        self.skin=d['skins'][0]
        self.joints=self.skin['joints']
        self.lut={self.nodes[x]['name']:x for x in self.joints}
    def get(self,k):
        a=self.doc['accessors'][k]
        v=self.doc['bufferViews'][a['bufferView']]
        ty={5126:'<f4',5123:'<u2',5125:'<u4',5121:'u1'}[a['componentType']]
        return np.frombuffer(self.bin,ty,offset=v.get('byteOffset',0)+a.get('byteOffset',0),count=v['byteLength']//np.dtype(ty).itemsize).reshape(a['count'],-1).copy()
    def put(self,x,ty=5126,bounds=False):
        x=np.asarray(x,dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[ty]).reshape(len(x),-1)
        self.bin.extend(bytes(-len(self.bin)%4))
        views=self.doc['bufferViews']
        views.append(dict(buffer=0,byteOffset=len(self.bin),byteLength=x.nbytes))
        self.bin.extend(x.tobytes())
        a=dict(bufferView=len(views)-1,componentType=ty,count=len(x),type={1:'SCALAR',3:'VEC3',4:'VEC4',16:'MAT4'}[x.shape[1]])
        if bounds:a.update(min=x.min(0).tolist(),max=x.max(0).tolist())
        self.doc['accessors'].append(a)
        return len(self.doc['accessors'])-1
    def add(self,key,mat,xyz,norm,idx):
        d=self.doc
        j=self.joints.index(self.lut[key])
        m=next(i for i,x in enumerate(d['materials']) if x['name']==mat)
        attrs=dict(POSITION=self.put(xyz,bounds=True),NORMAL=self.put(norm),JOINTS_0=self.put(np.tile([j,0,0,0],(len(xyz),1)),5123),WEIGHTS_0=self.put(np.tile([1,0,0,0],(len(xyz),1))))
        d['scenes'][0]['nodes'].append(len(self.nodes))
        name='Service '+key+' '+str(len(self.nodes))
        self.nodes.append(dict(name=name,skin=0,mesh=len(d['meshes'])))
        d['meshes'].append(dict(name=name,primitives=[dict(attributes=attrs,indices=self.put(idx,5125),material=m)]))
    def write(self,p):
        self.bin.extend(bytes(-len(self.bin)%4))
        self.doc['buffers'][0]['byteLength']=len(self.bin)
        b=json.dumps(self.doc,ensure_ascii=False,separators=(',',':')).encode()
        b+=b' '*(-len(b)%4)
        p.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(b)+len(self.bin),len(b),b'JSON')+b+struct.pack('<I4s',len(self.bin),b'BIN\0')+self.bin)
def publish(n):
    base=origin(n)
    src=next(base.glob('*-WIP.vrm'))
    p=File(src)
    rows=json.loads((cache/(n+'-fittings.json')).read_bytes())
    for row in rows:p.add(*row)
    dst=target/tag(n)
    dst.mkdir(exist_ok=True,parents=True)
    for a in base.glob('*-Armored-*.json'):(dst/a.name).write_bytes(a.read_bytes())
    fit=root/'WIP17-FitStudy/Armed-Detail/Fit'/n
    desc=json.loads((fit/'fit.json').read_bytes())
    assert desc['hash']==digest(next(base.glob('*-jointed.blend')))
    links={}
    if n=='LD1':
        from linkage import attach
        links=attach(p,dst)
    p.write(dst/src.name)
    q=File(dst/src.name)
    tris=sum(q.doc['accessors'][pr['indices']]['count']//3 for m in q.doc['meshes'] for pr in m['primitives'])
    assert tris<=250000 and q.doc['materials']==p.doc['materials']
    data=dict(source=digest(src),output=digest(dst/src.name),triangles=tris,parts=len(rows),study=desc,linkage=links)
    (dst/'service.json').write_text(json.dumps(data,indent=2)+'\n')
    print(n,tris,len(rows),flush=True)
if __name__=='__main__':
    for n in sys.argv[1:]:publish(n)
