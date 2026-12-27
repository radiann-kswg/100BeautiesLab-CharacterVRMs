"""Rigid VRM access, evaluated in glTF mm. Usage via sibling tools."""
import sys, os
from pathlib import Path
base=Path(os.environ.get("NORMAL16",Path(__file__).resolve().parent.parent))
sys.path.insert(0,str(base))
sys.path.append(str(base.parents[3]/'.cache/7274-design11/.deps'))
from compose import VRM, IDS, save, read, digest, Rotation, np, sample
from scipy.spatial.transform import Slerp

class Model(VRM):
    def get(self,i):
        a=self.doc['accessors'][i]
        b=self.doc['bufferViews'][a['bufferView']]
        assert 'byteStride' not in b and not a.get('normalized')
        w={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
        ty={5126:'<f4',5121:'u1',5123:'<u2',5125:'<u4'}[a['componentType']]
        return np.frombuffer(self.bin,ty,a['count']*w,b.get('byteOffset',0)+a.get('byteOffset',0)).reshape(-1,w).astype(float if ty=='<f4' else int)
    def __init__(self,n,folder=base):
        self.n=n
        self.path=next((folder/n).glob("*.vrm"))
        super().__init__(self.path)
        self.nodes=self.doc['nodes']
        skin,=self.doc['skins']
        self.j=skin['joints']
        self.ib=self.get(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
        self.geom={}
        self.parent={c:i for i,x in enumerate(self.nodes) for c in x.get('children',[])}
        self.tracks={}
        a=self.doc['animations'][0]
        for ch in a['channels']:
            sp=a['samplers'][ch['sampler']]
            k=ch['target']['path']
            assert sp.get('interpolation','LINEAR')=='LINEAR'
            x=self.get(sp['output'])
            assert len(x) in (1,205)
            self.tracks[ch['target']['node'],k]=x if k!='rotation' or len(x)==1 else Slerp(np.arange(1,206),Rotation.from_quat(x))
        for node in self.nodes:
            if 'mesh' not in node:continue
            p,=self.doc['meshes'][node['mesh']]['primitives']
            a=p['attributes']
            j,=np.unique(self.get(a['JOINTS_0'])[:,0])
            assert np.allclose(self.get(a['WEIGHTS_0']),[1,0,0,0])
            name=node['name']
            assert name not in self.geom
            self.geom[name]=(j,self.get(a['POSITION'])*1000,self.get(p['indices']).reshape(-1,3).astype(np.int32))
    def fk(self,F,world=False):
        F=np.atleast_1d(F)
        cache={}
        def at(i):
            if i in cache:return cache[i]
            node=self.nodes[i]
            assert 'matrix' not in node and np.allclose(node.get('scale',[1,1,1]),1)
            def get(k,d):return self.tracks.get((i,k),np.array([node.get(k,d)]))
            r=get('rotation',[0,0,0,1])
            r=r(F) if isinstance(r,Slerp) else Rotation.from_quat(r)
            t=get('translation',[0,0,0])
            if len(t)>1:t=np.array([np.interp(F,np.arange(1,206),x)for x in t.T]).T
            a=np.tile(np.eye(4),(len(F),1,1))
            a[:,:3,:3]=r.as_matrix()
            a[:,:3,3]=t
            if i in self.parent:a=at(self.parent[i])@a
            cache[i]=a
            return a
        T=np.stack([at(i) for i in self.j],1)
        if not world:T=T@self.ib
        T[:,:,:3,3]*=1000
        return T
    def points(self,f):
        T=self.fk(f)[0]
        return np.vstack([x@T[j,:3,:3].T+T[j,:3,3] for j,x,_ in self.geom.values()])
