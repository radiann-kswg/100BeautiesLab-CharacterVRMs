"""WIP / rigid 284 and 285. Build VRM 1.0 and Unity motion data. Python 3 + NumPy."""
import hashlib, json, os, struct
from pathlib import Path

import numpy as np

here=Path(__file__).resolve().parent
source=Path(os.environ.get('FOLD28_ROOT',r'C:\Claude Coworks ProjectFile\100BeautiesLab\UnauthedLogica-GeneratorsAI\docs\7274-rough28\core\r3'))
geo=source/'geometry.js'
payload=json.loads(geo.read_text('utf8').split('=',1)[1].strip()[:-1])
template=here.parent/'Normal-Detail5/Models/7274IS11/7274IS11-WIP.vrm'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def glb(p):
    raw=p.read_bytes()
    magic,version,n,l,tag=struct.unpack_from('<4s4I',raw)
    assert magic==b'glTF' and version==2 and len(raw)==n and tag==0x4E4F534A
    return json.loads(raw[20:20+l]),raw[28+l:]

def animation(m):
    f=np.arange(1,206)
    F=np.maximum(np.maximum(f,206-f),118)
    keys=np.array(payload['frames'])
    j=np.minimum(np.searchsorted(keys,F,side='right')-1,len(keys)-2)
    t=(F-keys[j])/(keys[j+1]-keys[j])
    u=(t*t*(3-2*t))[:,None]
    for g,r in m['groups'].items():
        v=np.array(r['poses'])
        poses=v[j]*(1-u)+v[j+1]*u
        yield g,poses[:,:3]+np.array(r['pivot']),poses[:,3]
def rotate(a):
    c,s=np.cos(np.deg2rad(a)), np.sin(np.deg2rad(a))
    return np.array([[1,0,0],[0,c,-s],[0,s,c]])
def xyz(points):
    return points[..., [0,2,1]]*[1,1,-1]*.001

def build(m):
    name=m['model']
    folder=here/'Models'/name
    folder.mkdir(parents=True,exist_ok=True)
    vrm=folder/(name+'-WIP.vrm')
    motion=folder/(name+'-motion.json')
    raw=bytearray()
    # Match the author's licence and expression defaults; no other machine's mesh or motion is copied.
    e=glb(template)[0]['extensions']['VRMC_vrm']
    e['meta'].update(name=name+' / R3 folding study',version='WIP17-R3')
    e.pop('firstPerson',None)
    e.pop('lookAt',None)
    e['humanoid']=dict(humanBones={})
    d=dict(asset=dict(version='2.0',generator='7274 R3 / independent mechanism study'),
        extensionsUsed=['VRMC_vrm'], extensions=dict(VRMC_vrm=e),scene=0,
        scenes=[dict(nodes=[])],accessors=[],buffers=[],bufferViews=[],materials=[],meshes=[],nodes=[],
        skins=[dict(name='Rigid',joints=[])],animations=[dict(name='CoreDeploy',channels=[],samplers=[])])
    tracks=[]
    def push(x,typ,kind=5126,bounds=False):
        x=np.array(x,dtype={5126:'<f4',5123:'<u2',5121:'u1'}[kind])
        n=len(d['accessors'])
        while len(raw)%4:raw.extend(b'\0')
        d['bufferViews'].append(dict(buffer=0,byteOffset=len(raw),byteLength=x.nbytes))
        raw.extend(x.tobytes())
        a=dict(type=typ,componentType=kind,bufferView=n,count=len(x))
        if bounds:a.update(min=np.atleast_1d(x.min(0)).tolist(),max=np.atleast_1d(x.max(0)).tolist())
        d['accessors'].append(a)
        return n
    for k,c in payload['colors'].items():
        rgb=(np.array(list(bytes.fromhex(c[1:]))) /255)**2.2
        mat=dict(name='R3_'+k,doubleSided=True,pbrMetallicRoughness=dict(
            baseColorFactor=[*rgb,1],roughnessFactor=.55,metallicFactor=.07))
        if k=='teal':mat['emissiveFactor']=(.16*rgb).tolist()
        d['materials'].append(mat)
    nodes=d['nodes']
    boneByName={}
    def node(n,parent=None,**kw):
        i=len(nodes)
        nodes.append(dict(name=n,**kw))
        if parent is None:d['scenes'][0]['nodes'].append(i)
        else:nodes[parent].setdefault('children',[]).append(i)
        boneByName[n]=i
        return i
    def human(n,parent,offset):
        pos=(np.array(offset)*.001).tolist()
        i=node(n,boneByName.get(parent),translation=pos)
        e['humanoid']['humanBones'][n]=dict(node=i)
    human('hips',None,[0,240,0])
    human('spine','hips',[0,50,0])
    human('chest','spine',[0,110,0])
    human('neck','chest',[0,70,0])
    human('head','neck',[0,60,0])
    for s,side in [(1,'left'),(-1,'right')]:
        human(side+'UpperLeg','hips',[s*80,-10,0])
        human(side+'LowerLeg',side+'UpperLeg',[0,-90,0])
        human(side+'Foot',side+'LowerLeg',[0,-105,0])
        human(side+'Shoulder','chest',[s*75,0,0])
        human(side+'UpperArm',side+'Shoulder',[s*70,0,0])
        human(side+'LowerArm',side+'UpperArm',[s*82,0,0])
        human(side+'Hand',side+'LowerArm',[s*75,0,0])
    time=push(np.arange(205)/24,'SCALAR',bounds=True)
    skin=d['skins'][0]
    groups={}
    ibms=[]
    for i,(g,p,angle) in enumerate(animation(m)):
        key='R3_'+g
        pivot=xyz(p[87])
        groups[g]=(i,pivot,rotate(angle[87]))
        joint=node(key,boneByName['hips'],translation=(pivot-[0,.24,0]).tolist())
        skin['joints'].append(joint)
        ibm=np.eye(4)
        ibm[:3,3]=-pivot
        ibms.append(ibm.T.flatten())
        a=np.deg2rad(angle-angle[87])/2
        z=np.zeros(205)
        q=np.column_stack((np.sin(a),z,z,np.cos(a)))
        for prop,x in [('translation',xyz(p)-[0,.24,0]),('rotation',q)]:
            rot=prop=='rotation'
            x=np.asarray(x,dtype='<f4')
            unity=x*([1,-1,-1,1] if rot else [-1,1,1])
            tracks.append(dict(bone=key,rotation=rot,data=unity.round(10).flatten().tolist()))
            clip=d['animations'][0]
            clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=joint,path=prop)))
            clip['samplers'].append(dict(input=time,output=push(x,'VEC4' if rot else 'VEC3'),interpolation='LINEAR'))
    skin['inverseBindMatrices']=push(ibms,'MAT4')
    for i,p in enumerate(m['parts']):
        j,pivot,M=groups[p['g']]
        rest=xyz((np.array(p['v'])-m['groups'][p['g']]['pivot'])@M.T)+pivot
        triangles=rest[np.array(p['f'])]
        pos=triangles.reshape(-1,3)
        n=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
        assert np.min(np.linalg.norm(n,axis=1))>1e-12,(i,p['name'])
        n=np.repeat(n/np.linalg.norm(n,axis=1)[:,None],3,axis=0)
        attributes=dict(POSITION=push(pos,'VEC3',bounds=True),NORMAL=push(n,'VEC3'),
            JOINTS_0=push(np.tile([j,0,0,0],(len(pos),1)),'VEC4',5123),
            WEIGHTS_0=push(np.tile([1,0,0,0],(len(pos),1)),'VEC4'))
        prim=dict(attributes=attributes,indices=push(np.arange(len(pos)),'SCALAR',5123),
                  material=list(payload['colors']).index(p['paint']),mode=4)
        label=f"{i:03d} {p['name']}"
        d['meshes'].append(dict(name=label,primitives=[prim]))
        node(label,mesh=i,skin=0)
    while len(raw)%4:raw.extend(b'\0')
    d['buffers'].append(dict(byteLength=len(raw)))
    encoded=json.dumps(d,separators=(',',':')).encode()
    encoded+=b' '*(-len(encoded)%4)
    vrm.write_bytes(struct.pack('<4s4I',b'glTF',2,28+len(raw)+len(encoded),len(encoded),0x4E4F534A)
                    +encoded+struct.pack('<II',len(raw),0x004e4942)+raw)
    motion.write_text(json.dumps(dict(model=name,frames=205,fps=24,tracks=tracks),separators=(',',':'))+'\n',encoding='utf8')
    return verify(vrm,motion,m)

def verify(vrm,motion,m):
    d,raw=glb(vrm)
    q=json.loads(motion.read_text('utf8'))
    def get(i):
        a=d['accessors'][i]; view=d['bufferViews'][a['bufferView']]
        return np.frombuffer(raw[view['byteOffset']:view['byteOffset']+view['byteLength']],
                dtype={5126:'<f4',5123:'<u2'}[a['componentType']]).reshape(a['count'],-1)
    clip=d['animations'][0]; skin=d['skins'][0]
    ibm=get(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    assert len(clip['channels'])==len(q['tracks'])==2*len(m['groups'])
    lookup={}
    for ch,t in zip(clip['channels'],q['tracks']):
        target=ch['target']
        assert d['nodes'][target['node']]['name']==t['bone'] and (target['path']=='rotation')==t['rotation']
        arr=get(clip['samplers'][ch['sampler']]['output'])
        val=np.array(t['data']).reshape(205,-1)*([1,-1,-1,1] if t['rotation'] else [-1,1,1])
        assert np.max(np.abs(arr-val))<1e-8
        assert np.array_equal(arr,arr[::-1])
        lookup[target['node'],target['path']]=val
    pivots={g:(v,a) for g,v,a in animation(m)}
    err=0.; radii=np.zeros(205); count=0
    for i,mesh in enumerate(d['meshes']):
        attrs=mesh['primitives'][0]['attributes']
        j=int(get(attrs['JOINTS_0'])[0,0]);n=skin['joints'][j]
        assert np.all(get(attrs['JOINTS_0'])[:,0]==j) and np.all(get(attrs['WEIGHTS_0'])==[1,0,0,0])
        p=m['parts'][i]
        assert d['nodes'][n]['name']=='R3_'+p['g']
        indices=np.array(p['f']).ravel()
        pts=get(attrs['POSITION'])[np.unique(indices,return_index=True)[1]]+ibm[j,:3,3]
        q=lookup[n,'rotation']
        shift=lookup[n,'translation']+[0,.24,0]
        pivot,angle=pivots[p['g']]
        vec=np.array(p['v'])-m['groups'][p['g']]['pivot']
        count+=len(pts)
        for f in range(205):
            M=rotate(np.rad2deg(2*np.arctan2(q[f,0],q[f,3])))
            xyz_m=pts@M.T+shift[f]
            ref=xyz(vec@rotate(angle[f]).T+pivot[f])
            err=max(err,float(np.linalg.norm(xyz_m-ref,axis=1).max()*1e3))
            radii[f]=max(radii[f],np.linalg.norm(xyz_m*1e3-[0,174.7,0],axis=1).max())
    assert err<.001 and radii[0]<175
    return dict(source=sha(geo),metaTemplate=sha(template),vrm=sha(vrm),motion=sha(motion),
                meshes=len(m['parts']),groups=len(m['groups']),frames=205,uniqueVertices=count,
                maxErrorMm=round(err,7),closedRadiusMm=round(radii[0],6))
if __name__=='__main__':
    report={k:build(m) for k,m in payload['units'].items()}
    print(report)
    (here/'readback.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
