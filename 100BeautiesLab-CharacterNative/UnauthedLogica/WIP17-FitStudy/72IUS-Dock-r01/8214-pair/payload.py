"""Append a review-only, rigid Normal F1 to the verified export. Same clip and socket."""
import struct,json,copy
import numpy as np
from vrm_io import AX,sha,dump
from inspect_dock import Read,apply

def combine(d,r,pose,skin,n,normal):
    data=d.vrm.read_bytes()
    buf=bytearray(data[28+struct.unpack_from('<I',data,12)[0]:])
    doc=copy.deepcopy(r.g)
    ext=doc['extensions']['VRMC_vrm']['meta']
    ext['version']=d.version+'-F1'
    doc['asset']['generator']='72IUS Dock F1 readback'
    socket=r.names.index('DockSocket')
    parts=doc['meshes'][0]['primitives']
    def put(a,kind):
        a=np.ascontiguousarray(a)
        index=len(doc['accessors'])
        desc=dict(bufferView=len(doc['bufferViews']),componentType={'f':5126,'H':5123,'I':5125}[a.dtype.char],
                  type=kind,count=len(a))
        if kind=='VEC3':desc.update(min=a.min(0).tolist(),max=a.max(0).tolist())
        doc['accessors'].append(desc)
        doc['bufferViews'].append(dict(buffer=0,byteOffset=len(buf),byteLength=a.nbytes,target=34963 if kind=='SCALAR' else 34962))
        buf.extend(a.tobytes());buf.extend(bytes(-len(buf)%4))
        return index
    for pr in n.g['meshes'][0]['primitives']:
        material=copy.deepcopy(n.g['materials'][pr['material']])
        material['name']='Core / '+material['name']
        mi=len(doc['materials']);doc['materials'].append(material)
        attrs=pr['attributes'];v=n.get(attrs['POSITION']).astype(float)@AX*1000
        normals=n.get(attrs['NORMAL'])@AX
        ranges=[]
        for label,i,size,nt,slot in pr['extras']['parts']:
            transform=pose[0,socket]@normal[n.bones[label]]
            v[i:i+size]=apply(v[i:i+size],transform)
            normals[i:i+size]=normals[i:i+size]@transform[:3,:3].T
            ranges.append(['F1 / '+label,i,size,nt,slot])
        j=np.zeros((len(v),4),'H');j[:,0]=socket
        w=np.zeros((len(v),4),'f');w[:,0]=1
        a=dict(POSITION=put((v@AX.T/1000).astype('f'),'VEC3'),
               NORMAL=put((normals@AX.T).astype('f'),'VEC3'),JOINTS_0=put(j,'VEC4'),WEIGHTS_0=put(w,'VEC4'))
        parts.append(dict(attributes=a,indices=put(n.get(pr['indices']).ravel().astype('I'),'SCALAR'),material=mi,extras=dict(parts=ranges)))
    doc['buffers'][0]['byteLength']=len(buf)
    h=json.dumps(doc,allow_nan=False,separators=(',',':')).encode();h+=b' '*(-len(h)%4)
    folder=d.out/'WithCore';folder.mkdir(exist_ok=True)
    target=folder/(d.model+'-F1-WIP.vrm')
    target.write_bytes(struct.pack('<4sIII4s',b'glTF',2,28+len(h)+len(buf),len(h),b'JSON')+h+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
    check=Read(target)
    for name,count in [('tray',205),('cycle',96)]:
        p,s=check.clip(d.out/(d.model+'-'+name+'.json'),name,count)
        if name=='tray':assert np.array_equal(s,skin)
    delta=0.
    for i,label in enumerate(n.labels):
        k=check.labels.index('F1 / '+label)
        assert check.keys[k]==socket and np.array_equal(n.tri[i],check.tri[k])
        dv=apply(check.xyz[k],skin[0,socket])-apply(n.xyz[i],pose[0,socket]@normal[n.keys[i]])
        delta=max(delta,float(np.linalg.norm(dv,axis=1).max()))
    assert delta<.001
    assert np.max(abs(skin[:,socket,:3,:3]-np.eye(3)))<1e-6
    report=dict(file=target.name,sha256=sha(target),maxCoreDeviationMm=delta,rigidJoint='DockSocket',
                triangles=sum(map(len,check.tri)),coreMeshes=len(n.labels),coreSource=sha(d.closed),armed=sha(d.vrm))
    dump(folder/'check.json',report,True)
    print('Loaded review',report,flush=True)
    return check
