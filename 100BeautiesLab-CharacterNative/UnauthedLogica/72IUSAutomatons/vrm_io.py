"""72IUS Normal r02/r03 / Armed r02. Blender mm -> glTF metres, Unity sidecars mirror X."""
import bpy, json, struct, hashlib, sys
import numpy as np
from pathlib import Path
from mathutils import Matrix, Quaternion

ROOT=Path(__file__).resolve().parent
REPO=ROOT.parents[2]
TN=ROOT/'Normal/r02/humanoid.json'
def version(armed,num=None):
    return 'WIP-IUS350-r03' if not armed and num in ('8214','8216') else 'WIP-IUS350-r02'
AX=np.array([[1.,0,0],[0,0,1],[0,-1,0]])
HEIGHT={'8214':(610,2060),'8216':(560,1390),'6264':(590,1400),'62256':(590,1440)}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def js(p):return json.loads(p.read_text(encoding='utf-8'))
def dump(p,x,pretty=False):p.write_text(json.dumps(x,ensure_ascii=False,allow_nan=False,indent=2 if pretty else None,separators=None if pretty else (',',':'))+'\n',encoding='utf8')
def info(num,armed):
    unit='72IUS'+num
    folder=ROOT/('Armed/r02' if armed else 'Normal')/unit
    model=unit+('-Armored' if armed else '-Normal')
    return folder,model,folder/(model+'-WIP.vrm'),(folder if armed else ROOT/'Normal'/version(False,num)[-3:]/unit)/(unit+'.blend')
def load(path):
    b=path.read_bytes()
    magic,v,size,n,tag=struct.unpack_from('<4sIII4s',b)
    assert (magic,v,size,tag)==(b'glTF',2,len(b),b'JSON')
    g=json.loads(b[20:20+n])
    assert struct.unpack_from('<I4s',b,20+n)==(len(b)-28-n,b'BIN\0')
    buf=memoryview(b)[28+n:]
    assert len(buf)==g['buffers'][0]['byteLength']
    def get(i):
        x=g['accessors'][i]; w=g['bufferViews'][x['bufferView']]
        k={'MAT4':16,'VEC3':3,'VEC4':4,'SCALAR':1}[x['type']]
        a=np.frombuffer(buf,dtype={5123:'<u2',5125:'<u4',5126:'<f4'}[x['componentType']],count=k*x['count'],offset=w.get('byteOffset',0))
        assert a.nbytes==w['byteLength'] and np.isfinite(a).all()
        return a.reshape(-1,k)
    return g,get
def vec(data,attr,n,dtype='f'):
    a=np.empty(len(data)*n,dtype);data.foreach_get(attr,a);return a.reshape(-1,n)
def mat_data(m):
    p=m.node_tree.nodes.get('Principled BSDF').inputs
    c=list(p['Base Color'].default_value)
    em=list(p['Emission Color'].default_value)[:3]; strength=p['Emission Strength'].default_value
    return dict(name=m.name,pbrMetallicRoughness=dict(baseColorFactor=c,roughnessFactor=p['Roughness'].default_value,metallicFactor=p['Metallic'].default_value),
        emissiveFactor=[x*min(1,strength) for x in em],**(dict(extensions={'KHR_materials_emissive_strength':dict(emissiveStrength=strength)}) if strength>1 else {}))
def unpack_pose(pos,q):
    m=np.eye(4);m[:3,3]=pos;m[:3,:3]=Quaternion((q[3],*q[:3])).normalized().to_matrix();return m
def world(nodes,pose):
    mats=[]
    for i,n in enumerate(nodes):
        m=unpack_pose(pose.get((i,'translation'),n.get('translation',[0]*3)),pose.get((i,'rotation'),n.get('rotation',[0,0,0,1])))
        mats.append(m)
    for i,n in enumerate(nodes):
        for child in n.get('children',[]):
            assert child>i
            mats[child]=mats[i]@mats[child]
    return np.array(mats)
def samples(num,armed):
    if armed:
        if num.startswith('6'):return {'tray':list(range(1,206)),'cycle':list(range(206,302))}
        return {'tray':list(range(97,302)),'cycle':list(range(1,97))}
    if num.startswith('6'):
        return {'motion':list(range(1,89))+[88]*29+list(range(184,272)), 'steer-motion':list(range(88,185))+[184]*108}
    return {'motion':list(range(1,206))}
def reflect(k):return np.array([1,-1,-1,1] if k=='rotation' else [-1,1,1],dtype='f')
def export(num,armed):
    d,model,path,src=info(num,armed)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    sc=bpy.context.scene
    sc.frame_set(1 if armed else 88)
    ref=ROOT/'Armed'/('72IUS'+num)/(model+'-WIP.vrm') if armed else TN
    base=load(ref)[0] if armed else js(ref)
    ext=base['extensions']['VRMC_vrm']
    meta=dict(ext['meta'],name=model,version=version(armed,num))
    vr=dict(specVersion=ext['specVersion'],meta=meta,humanoid=ext['humanoid'],expressions={'preset':{},'custom':{}})
    nodes=base['nodes'][:19]
    scale=1 if armed else HEIGHT[num][armed]/610
    for n in nodes:
        n['translation']=(np.array(n['translation'])*scale).tolist()
        if 'children' in n:
            n['children']=[i for i in n['children'] if i<19]
            if not n['children']:del n['children']
    g=dict(asset=dict(version='2.0',generator='72IUS rigid export '+version(armed,num)[-3:]),extensionsUsed=['VRMC_vrm','KHR_materials_emissive_strength'],extensions={'VRMC_vrm':vr},
        nodes=nodes,bufferViews=[],accessors=[],materials=[],animations=[],scene=0)
    buf=bytearray()
    def add(a,typ,component=5126,bounds=False,target=None):
        a=np.ascontiguousarray(a,dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[component])
        idx=len(g['accessors']);view=dict(buffer=0,byteOffset=len(buf),byteLength=a.nbytes)
        if target:view['target']=target
        g['bufferViews'].append(view)
        x=dict(bufferView=idx,componentType=component,type=typ,count=len(a))
        if bounds:x.update(min=a.reshape(len(a),-1).min(0).tolist(),max=a.reshape(len(a),-1).max(0).tolist())
        g['accessors'].append(x);buf.extend(a.tobytes());buf.extend(bytes(-len(buf)%4));return idx
    obs=sorted((o for o in sc.objects if o.type=='MESH'),key=lambda o:o.name)
    empties=[o for o in sc.objects if o.type=='EMPTY']
    def depth(o):return 1+depth(o.parent) if o.parent else 0
    parts=sorted(empties,key=lambda o:(depth(o),o.name))
    index={o.name:i+19 for i,o in enumerate(parts)}
    assert len(set(index)|{n['name'] for n in nodes})==19+len(parts)
    hips=np.array(nodes[0]['translation'])
    def local(o):
        m=o.matrix_local
        p=AX@np.array(m.translation)/1000-(0 if o.parent else hips)
        q=m.to_quaternion().normalized()
        return p,np.r_[AX@np.array(q[1:]),q.w]
    for o in parts:
        par=index[o.parent.name] if o.parent else 0
        nodes[par].setdefault('children',[]).append(len(nodes))
        p,q=local(o)
        nodes.append(dict(name=o.name,translation=p.tolist(),rotation=q.tolist()))
    rest=world(nodes,{})
    ibm=np.linalg.inv(rest).transpose(0,2,1).reshape(-1,16)
    g['skins']=[dict(joints=list(range(len(nodes))),inverseBindMatrices=add(ibm,'MAT4'),skeleton=0)]
    grouped={}
    for o in obs:
        assert not o.modifiers and not o.data.shape_keys
        for slot in np.unique(vec(o.data.loop_triangles,'material_index',1,'i')):
            grouped.setdefault(o.data.materials[int(slot)].name,[]).append((o,int(slot)))
    prim=[]
    for name,objects in sorted(grouped.items()):
        g['materials'].append(mat_data(bpy.data.materials[name]))
        pos=[];norm=[];joint=[];faces=[];ranges=[];start=0
        for o,slot in objects:
            me=o.data;m=np.array(o.matrix_world)
            co=vec(me.vertices,'co',3).astype(float)
            loops=vec(me.loops,'vertex_index',1,'i').ravel()
            ns=vec(me.corner_normals,'vector',3)
            f=vec(me.loop_triangles,'loops',3,'i')
            f=f[vec(me.loop_triangles,'material_index',1,'i').ravel()==slot]
            used,f=np.unique(f,return_inverse=True)
            f=f.reshape(-1,3)
            loops=loops[used];ns=ns[used]
            # Some suspension bevel corners have no split normal in the source.
            # Use another valid normal at that vertex, or the closest valid corner.
            bad=np.linalg.norm(ns,axis=1)<1e-8
            if bad.any():
                print('NORMAL REPAIR',o.name,int(bad.sum()),flush=True)
                valid=np.flatnonzero(~bad)
                for j in np.flatnonzero(bad):
                    delta=co[loops[valid]]-co[loops[j]]
                    ns[j]=ns[valid[np.einsum('ij,ij->i',delta,delta).argmin()]]
            # Keep split normals and a map back to the original mesh via triangle order.
            key=np.column_stack((loops,ns.view('i'))).astype('i')
            _,sel,inv=np.unique(key.view('V16').ravel(),return_index=True,return_inverse=True)
            v=(co[loops[sel]]@m[:3,:3].T+m[:3,3])@AX.T/1000
            normal=ns[sel]@m[:3,:3].T@AX.T
            normal/=np.maximum(np.linalg.norm(normal,axis=1,keepdims=True),1e-15)
            pos.append(v);norm.append(normal);joint.append(np.full(len(v),index[o.parent.name]))
            faces.append(inv[f]+start)
            ranges.append([o.name,start,len(v),len(f),slot])
            start+=len(v)
        j=np.zeros((start,4),'H');j[:,0]=np.concatenate(joint)
        wt=np.zeros((start,4),'f');wt[:,0]=1
        attrs=dict(POSITION=add(np.vstack(pos),'VEC3',bounds=True,target=34962),NORMAL=add(np.vstack(norm),'VEC3',target=34962),
            JOINTS_0=add(j,'VEC4',5123,target=34962),WEIGHTS_0=add(wt,'VEC4',target=34962))
        prim.append(dict(attributes=attrs,indices=add(np.vstack(faces).ravel(),'SCALAR',5125,target=34963),material=len(prim),extras=dict(parts=ranges)))
    g['meshes']=[dict(name=model,primitives=prim)]
    g['scenes']=[dict(nodes=[0,len(nodes)])];nodes.append(dict(name=model,skin=0,mesh=0))
    keys={}
    for frame in range(1,sc.frame_end+1):
        sc.frame_set(frame)
        keys[frame]=[local(o) for o in parts]
    for label,frames in samples(num,armed).items():
        clip=dict(model=model+('-steer' if label=='steer-motion' else ''),frames=len(frames),fps=24,tracks=[])
        anim=dict(name={'motion':'CoreDeploy','steer-motion':'Steering'}.get(label,label),channels=[],samplers=[])
        time=add(np.arange(len(frames))/24,'SCALAR',bounds=True)
        for i,o in enumerate(parts):
            for r,k in enumerate(('translation','rotation')):
                a=np.array([keys[f][i][r] for f in frames],dtype='f')
                if r:
                    for l in range(1,len(a)):
                        if a[l]@a[l-1]<0:a[l]*=-1
                anim['channels'].append(dict(sampler=len(anim['samplers']),target=dict(node=i+19,path=k)))
                anim['samplers'].append(dict(input=time,output=add(a,'VEC4' if r else 'VEC3'),interpolation='LINEAR' if armed else 'STEP'))
                clip['tracks'].append(dict(bone=o.name,rotation=bool(r),data=(a*reflect(k)).ravel().tolist()))
        g['animations'].append(anim)
        sidecar=d/(model+'-'+label+'.json')
        if not armed and sidecar.exists():assert js(sidecar)==clip, sidecar
        else:dump(sidecar,clip)
    if armed:dump(d/(model+'-lights.json'),dict(model=model,frames=96,fps=24,expressions=[],weights=[[] for _ in range(96)]))
    g['buffers']=[dict(byteLength=len(buf))]
    h=json.dumps(g,separators=(',',':'),allow_nan=False).encode();h+=b' '*(-len(h)%4)
    path.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(h)+len(buf),len(h),b'JSON')+h+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
    print('EXPORTED',model,len(nodes)-1,sha(path),flush=True)


