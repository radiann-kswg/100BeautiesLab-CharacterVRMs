"""Normalize glTF rest axes and inverse binds in float64 before embedding.
Drop only verified exporter unit-scale noise. No changes to vertex buffers.
"""
from extract_motion import *
import numpy as np
from scipy.spatial.transform import Rotation
def rigid(path):
    d,f=read(path)
    raw=path.read_bytes()
    data=bytearray(raw[28+struct.unpack_from('<I',raw,12)[0]:])
    nodes=d['nodes']
    def unit(a):
        assert np.max(abs(np.array(a)-1))<5e-5
    for n in nodes:
        assert 'matrix' not in n
        unit(n.pop('scale',[1]))
        if 'rotation' in n:
            n['rotation']=Rotation.from_quat(n['rotation']).as_quat().tolist()
    for a in d.get('animations',[]):
        sam=[];chan=[]
        for c in a['channels']:
            s=a['samplers'][c['sampler']]
            if c['target']['path']=='scale':unit(f(s['output']));continue
            c['sampler']=len(sam)
            chan.append(c);sam.append(s)
        a['channels']=chan;a['samplers']=sam
    parent={j:i for i,n in enumerate(nodes) for j in n.get('children',[])}
    def mat(i):
        n=nodes[i]; m=np.eye(4)
        m[:3,3]=n.get('translation',[0,0,0])
        m[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()
        return mat(parent[i])@m if i in parent else m
    for i,n in enumerate(nodes):
        if 'mesh' in n:assert np.allclose(mat(i),np.eye(4))
    for skin in d['skins']:
        idx=skin['inverseBindMatrices'];a=d['accessors'][idx];v=d['bufferViews'][a['bufferView']]
        pos=a.get('byteOffset',0)+v.get('byteOffset',0)
        values=np.array([np.linalg.inv(mat(i)).T for i in skin["joints"]],dtype='<f4').ravel()
        err=np.max(abs(values-f(idx)))
        assert err<.0001,(path,err)
        data[pos:pos+values.nbytes]=values.tobytes()
    meta=json.dumps(d,separators=(',',':'),ensure_ascii=False).encode()
    meta+=b' '*(-len(meta)%4)
    path.write_bytes(struct.pack("<4sIII4s",b"glTF",2,28+len(meta)+len(data),len(meta),b"JSON")+meta+struct.pack("<I4s",len(data),b"BIN\0")+data)
if __name__=='__main__':
    base=Path(sys.argv[1])
    for root in ([base/k for k in sys.argv[2:]] if len(sys.argv)>2 else sorted(base.glob('7274IS*'))):
        rigid(root/(root.name+"-WIP.vrm"))
        rigid(root/(root.name+"-motion.glb"))
        write_tracks(root)

