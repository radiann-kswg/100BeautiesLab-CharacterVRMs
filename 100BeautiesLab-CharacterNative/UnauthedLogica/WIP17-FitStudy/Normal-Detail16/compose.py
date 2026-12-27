"""Rebuild Detail16 from the local Roll16 review bundle and verified trajectory inputs.
Usage: python compose.py path/to/Study35H 89 124 ... [--output DIR]
Python 3.12, NumPy, SciPy and Pillow. No network or Unity project writes.
"""
from pathlib import Path
import io, re, json, hashlib, struct, argparse
import numpy as np
from PIL import Image
from scipy.spatial.transform import Rotation
IDS='89 124 189 05 06 82 93 181 381 182 382 ID1 LD1 LE2 LR1 LR3'.split()
LEAF={'LD1','LE2','LR1','ID1'}
BANK=LEAF|{'182','382','LR3'}
def read(p):return json.loads(p.read_bytes())
def save(p,d):p.write_text(json.dumps(d,ensure_ascii=False,separators=(',',':')),encoding='utf8')
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
class VRM:
    def __init__(self,p):
        b=p.read_bytes()
        assert b[:4]==b'glTF'
        n=struct.unpack_from('<I',b,12)[0]
        self.doc=json.loads(b[20:20+n])
        self.bin=bytearray(b[28+n:])
    def blob(self,b):
        self.bin.extend(bytes(-len(self.bin)%4))
        v=self.doc['bufferViews']
        v.append(dict(buffer=0,byteOffset=len(self.bin),byteLength=len(b)))
        self.bin.extend(b)
        return len(v)-1
    def put(self,a,clock=False):
        v=np.ascontiguousarray(a,dtype='<f4').reshape(len(a),-1)
        o=dict(bufferView=self.blob(v.tobytes()),componentType=5126,count=len(v),type=['','SCALAR','VEC2','VEC3','VEC4'][v.shape[1]])
        if clock:o.update(min=v.min(0).tolist(),max=v.max(0).tolist())
        self.doc['accessors'].append(o)
        return len(self.doc['accessors'])-1
    def get(self,i):
        a=self.doc['accessors'][i];b=self.doc['bufferViews'][a['bufferView']]
        assert a['componentType']==5126 and 'byteStride' not in b
        w={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4}[a['type']]
        return np.frombuffer(self.bin,'<f4',a['count']*w,b.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,w).astype(float)
    def write(self,p):
        self.bin.extend(bytes(-len(self.bin)%4))
        self.doc['buffers'][0]['byteLength']=len(self.bin)
        t=json.dumps(self.doc,separators=(',',':'),ensure_ascii=False).encode()
        t+=b' '*(-len(t)%4)
        p.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(t)+len(self.bin),len(t),b'JSON')+t+struct.pack('<I4s',len(self.bin),b'BIN\0')+self.bin)

# Tile coordinates are local to an existing rigid part. RGB in linear space.
class Tile:
    def __init__(self,coat):
        y,x=np.mgrid[0:512,0:512]
        self.u=(x-255.5)/4.8
        self.v=(255.5-y)/2.56
        self.a=np.empty((512,512,5),dtype=np.float32)
        self.a[:]=coat
    def fill(self,d,c):
        a=np.clip(.5-d*2.5,0.,1.)[:,:,None]
        self.a+=a*(np.asarray(c)-self.a)
    def rect(self,u,v,w,h,c,cut=0,skew=0):
        x=np.abs(self.u-u-skew*(self.v-v))-w/2
        y=np.abs(self.v-v)-h/2
        self.fill(np.maximum(np.maximum(x,y),(x+y+cut)*.7071),c)
    def rivet(self,u,v):
        x=self.u-u;y=(self.v-v)*.73
        r=np.maximum(np.abs(x),np.abs(x)*.5+np.abs(y)*.866)
        for size,col in [(2.2,seal),(1.7,edge),(.94,rubber)]:self.fill(r-size,col)
    def finish(self):
        a=self.a
        base=a[:,:,:3];srgb=np.where(base<.0031308,12.92*base,1.055*base**(1/2.4)-.055)
        return (np.clip(np.dstack([srgb,np.ones_like(self.u),a[:,:,3:]]),0,1)*255+.5).astype('uint8')
seal=(.048,.057,.073,.64,.14)
rubber=(.024,.031,.042,.78,.02)
metal=(.22,.262,.315,.36,.54)
edge=(.505,.54,.57,.35,.52)
brass=(.54,.295,.075,.39,.5)
def atlas(n,coats):
    # Matching inspection covers on the moving shins, petal returns and catches.
    out=np.empty((1024,1024,6),dtype='u1')
    covers,cast,shoe,lip=coats
    q=Tile(covers)
    narrow=n[0] in 'IL'
    w=30 if narrow else 42
    for width,h,c in [(w,92,edge),(w-2,90,seal),(w-4.1,87,covers)]:
        q.rect(0,-8,width,h,c,5)
    for x in [-1,1]:
        q.rivet(x*(w/2-5.4),29)
        q.rivet(x*(w/2-5.4),-45)
    for height,c in [(27,metal),(24.5,rubber)]:
        q.rect(0,-24,w-14,height,c,2.2,.095)
    for i in [-1,0,1]:
        y=-24+6.8*i
        q.rect(.095*(y+24),y,w-17,2.5,metal,1)
        q.rect(.095*(y+24),y+1,w-18,.75,edge)
    q.rect(0,10,w-15,3.6,seal,.9)
    q.rect(0,10,w-17,1.9,brass,.6)
    out[:512,:512]=q.finish()
    q=Tile(cast)
    for x in [-14,14]:
        q.rect(x,0,7,115,seal,3);q.rect(x,0,3.6,109,metal,1.6)
        q.rect(x-1.15,0,.65,101,edge)
    for y in [-50,50]:
        q.rect(0,y,24,10,metal,3)
        for x in [-7,7]:q.rivet(x,y)
    for y in [-16,-8,0,8,16]:q.rect(0,y,13,3,rubber,1,.12)
    out[:512,512:]=q.finish()
    q=Tile(shoe)
    for x in [-1,1]:
        q.rect(x*30,0,2.6,170,edge)
        q.rect(x*26,0,1.6,170,rubber)
    q.rect(0,0,45,159,seal,6)
    for i in range(-4,5):
        for x in [-1,1]:
            q.rect(x*10,i*16,18,3.9,rubber,1.5,x*.15)
    out[512:,:512]=q.finish()
    q=Tile(lip)
    for y in [-33,33]:
        q.rect(0,y,50,4,seal,1)
        q.rect(0,y,44,1.7,metal)
    q.rect(0,0,43,46,seal,7)
    q.rect(0,0,40,40,metal,6)
    q.rect(0,1,18,17,rubber,3)
    q.rect(0,2,13,7,brass,2)
    for x in [-15,15]:q.rivet(x,0)
    out[512:,512:]=q.finish()
    return out
def tile(n,k,mat,size):
    if re.fullmatch(r'Tread\.\d+|Hinge\.(Front|Rear)',k) and mat=='v2_steel':return 2
    if re.fullmatch(r'Armour (?:[LR][FH]?|gate[1-4]|group[0-3]) shin armour G\d+',k) and max(size)>75 and mat=='v2_ivory':return 0
    if re.fullmatch(r'Armour (?:[LR][FH]?|gate[1-4]|group[0-3]) calf G\d+',k) and max(size)>58 and mat=='v2_dark':return 1
    if re.fullmatch(r'Armour back shell(?: A)? Door A [LR]',k) and mat=='v2_ivory':return 3
    if re.fullmatch(r'V2_group[0-3] cuff',k) and mat=='v2_ivory':return 3
    if re.fullmatch(r'Leaf (back|breast) [LR]',k) and mat=='v2_ivory':return 0
    if re.fullmatch(r'V2_[LR] hip drive',k) and mat=='v2_navy':return 1
    if re.fullmatch(r'(?:left|right)(?:Rear|Front)?Leaf\d+ petal',k) and mat=='Ivory':return 0
    if re.fullmatch(r'(?:left|right)(?:Rear|Front)?LowerLeg carrier',k) and mat=='Graphite':return 1
    if re.fullmatch(r'neck ear cover(?:\.001)?',k) and mat=='Ivory':return 3
def decorate(m,n):
    doc=m.doc;parts={};coats=[(.815686,.77647,.670588,.55,.03),seal,metal,(.815686,.77647,.670588,.55,.03)]
    mi=len(doc['materials'])
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        k=node['name'];pr,=doc['meshes'][node['mesh']]['primitives'];a=pr['attributes']
        if 'TEXCOORD_0'in a:continue
        mat=doc['materials'][pr['material']]
        v=m.get(a['POSITION'])*1000
        which=tile(n,k,mat['name'],np.ptp(v,0))
        if which is None:continue
        orig=mat['pbrMetallicRoughness'];rgb=orig['baseColorFactor'][:3]
        assert not any(mat.get('emissiveFactor',[])) and orig['baseColorFactor'][3]==1.
        coat=(*rgb,orig.get('roughnessFactor',.55),orig.get('metallicFactor',.03))
        if any(t['tile']==which for t in parts.values()):assert np.allclose(coats[which],coat)
        coats[which]=coat
        # Use the long and secondary axes of the authored mesh, stable under translation.
        center=(v.min(0)+v.max(0))/2
        u,w=np.linalg.eigh(np.cov((v-center).T))[1].T[-2:]
        if abs(w[1])>.6 and w[1]<0:w=-w
        if u[np.argmax(abs(u))]<0:u=-u
        coords=(v-center)@np.c_[u,w]
        uv=(coords-coords.min(0))/np.maximum(np.ptp(coords,0),1.e-8)
        uv=(uv*[.84,-.87]+[.08,.935]+[which%2,which//2])*.5
        a['TEXCOORD_0']=m.put(uv)
        parts[k]=dict(tile=which,material=mat['name'],count=len(v))
        pr['material']=mi
    if not parts:raise ValueError(n)
    atlasRGB=atlas(n,coats);textures=[]
    for spec,buf in [('Base',atlasRGB[:,:,:3]),('ORM',atlasRGB[:,:,3:])]:
        b=io.BytesIO();Image.fromarray(buf).save(b,format='PNG')
        doc['images'].append(dict(name='Moving plates '+spec,mimeType='image/png',bufferView=m.blob(b.getvalue())))
        doc['textures'].append(dict(sampler=doc['textures'][0]['sampler'],source=len(doc['images'])-1))
        textures.append(dict(index=len(doc['textures'])-1))
    doc['materials'].append(dict(name='Motion inlays '+n,doubleSided=True,pbrMetallicRoughness=dict(baseColorTexture=textures[0],metallicRoughnessTexture=textures[1],roughnessFactor=1.,metallicFactor=1.)))
    return parts
def align_landing(m,clip):
    # Closed mesh in world space at the start of CoreDeploy, including the inverse bind.
    doc=m.doc;skin=doc['skins'][0];joints=skin['joints']
    a=doc['accessors'][skin['inverseBindMatrices']];v=doc['bufferViews'][a['bufferView']]
    ib=np.frombuffer(m.bin,'<f4',len(joints)*16,v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,4,4).transpose(0,2,1).copy()
    parents={c:i for i,o in enumerate(doc['nodes'])for c in o.get('children',[])}
    deploy=doc['animations'][0];cache={}
    def world(j):
        if j in cache:return cache[j]
        def value(k,default):
            s=sample(m,deploy,j,k)
            return m.get(s['output'])[0]if s else doc['nodes'][j].get(k,default)
        w=np.eye(4);w[:3,:3]=Rotation.from_quat(value('rotation',[0,0,0,1])).as_matrix()
        w[:3,3]=value('translation',[0,0,0])
        cache[j]=world(parents[j])@w if j in parents else w
        return cache[j]
    pts=[]
    for node in doc['nodes']:
        if 'mesh' not in node:continue
        at=doc['meshes'][node['mesh']]['primitives'][0]['attributes']
        a=doc['accessors'][at['JOINTS_0']];v=doc['bufferViews'][a['bufferView']]
        fmt={5121:'<u1',5123:'<u2'}[a['componentType']]
        js=np.frombuffer(m.bin,fmt,4*a['count'],v.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,4)
        j,=np.unique(js[:,0]);assert np.allclose(m.get(at['WEIGHTS_0']),[1,0,0,0])
        T=world(joints[j])@ib[j]
        pts.append(m.get(at['POSITION'])@T[:3,:3].T+T[:3,3])
    p=np.vstack(pts)
    q=np.array(clip['rotation']).reshape(-1,4)*[1,-1,-1,1]
    x=np.array(clip['position']).reshape(-1,3)
    # One-sided correction with a few micrometres of clearance. Enforce
    # the matching first/last pose and preserve every one of the 577 roll keys.
    for i in range(1,24):
        for key in [i,624-i]:
            down=-Rotation.from_quat(q[key]).as_matrix()[1]
            x[key,1]=(p@down).max()+.000003
    clip['position']=x.round(10).ravel().tolist()
def sample(m,cl,j,field):
    return next((cl['samplers'][c['sampler']]for c in cl['channels']if c['target']==dict(node=j,path=field)),None)
def combine(m,ro):
    deploy,roll=m.doc['animations']
    assert deploy['name']=='CoreDeploy' and roll['name']=='CoreRoll'
    hip=m.doc['skins'][0]['joints'][0];obj=m.doc['nodes'][hip];assert obj['name']=='hips'
    def first(k,default):
        s=sample(m,deploy,hip,k)
        return m.get(s['output'])[0] if s else obj.get(k,default)
    p=np.array(ro['position']).reshape(-1,3)*[-1,1,1]
    r=Rotation.from_quat(np.array(ro['rotation']).reshape(-1,4)*[1,-1,-1,1])
    x=r.apply(first('translation',[0,0,0]))+p
    q=(r*Rotation.from_quat(first('rotation',[0,0,0,1]))).as_quat()
    q[1:]*=np.cumprod(np.where((q[1:]*q[:-1]).sum(1)<0,-1.,1.))[:,None]
    assert ro['frames']==len(q)==625 and ro['fps']==24
    assert np.max(abs((r[0]*r[-1].inv()).as_rotvec()))<1e-7
    clock=m.put(np.arange(len(q))/24,True)
    for k,v in [('translation',x),('rotation',q)]:
        s=sample(m,roll,hip,k);s.update(input=clock,output=m.put(v))
def build(n,work,dest):
    home=work/'Roll16';source=home/n
    if n=='189':source=home/'Shutter'/n
    if n in LEAF:source=home/'Leaf'/n
    if n in ['82','93']:source=work/'Update82'/'Raised'/n
    vrm=next(source.glob('*.vrm'));motion=next(source.glob('*-motion.json'))
    m=VRM(vrm);disp=read(motion)
    landing=home/'Landing'/(n+'.json');ro=read(landing)
    name=disp['model'].rsplit('-',1)[0]+'-Detail16'
    mo0=disp['model'];disp['model']=ro['model']=name
    bank=None
    if n in BANK:
        bank=work/'Drive16'/'SlowBank'/(n+'.json')
        if (bank.parent/'dense'/bank.name).exists():bank=bank.parent/'dense'/bank.name
        b=read(bank)
        for key,w in [('position',3),('rotation',4)]:
            segment=np.asarray(b[key]).reshape(577,w)
            orig=np.array(ro[key]).reshape(625,w)[24:-24]
            assert np.allclose(segment[[0,-1]],orig[[0,-1]],atol=1e-7)
            ro[key][24*w:-24*w]=b[key]
    if n[0] in "IL":align_landing(m,ro)
    combine(m,ro);parts=decorate(m,n)
    m.doc['extensions']['VRMC_vrm']['meta'].update(name=name,version='WIP17-Detail16')
    p=dest/n;p.mkdir(exist_ok=True,parents=True)
    path=p/(name+'-WIP.vrm');dpath=p/(name+'-motion.json');rpath=p/(name+'-roll.json')
    m.write(path);save(dpath,disp);save(rpath,ro)
    info=dict(id=n,model=name,source=vrm.relative_to(work).as_posix(),sourceHash=digest(vrm),sourceMotion=digest(motion),landing=digest(landing),bank=bank.relative_to(work).as_posix() if bank else None,bankSHA=digest(bank)if bank else None,parts=parts,sha256=digest(path),motion=digest(dpath),roll=digest(rpath))
    save(p/'model.json',info);print(n,name,len(parts),info['sha256'][:12],flush=True)
if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('study',type=Path)
    ap.add_argument('units',nargs='*')
    ap.add_argument('--output',type=Path,default=Path(__file__).resolve().parent)
    a=ap.parse_args()
    for n in a.units or IDS:
        assert n in IDS
        build(n,a.study,a.output)

