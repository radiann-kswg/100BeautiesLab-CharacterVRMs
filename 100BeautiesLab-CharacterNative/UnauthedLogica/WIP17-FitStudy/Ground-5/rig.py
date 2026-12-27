"""Right-handed glTF pose evaluation. Lengths in mm except animation tracks (m)."""
import sys, json, hashlib
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation as R, Slerp

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE.parent/p) for p in ['Armed-27/Tools','CoreCheck-Claude']]
from packet import File
from core import Vrm, C

IDS = '11 273 30 27 280'.split()
SOURCE = ROOT/'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica/7274Automatons/Normal'
def path(n, folder=SOURCE):
    return folder/f'7274IS{n}/7274IS{n}-WIP.vrm'

def points(p,m):
    return p @ m[..., :3,:3].swapaxes(-1,-2) + m[..., None,:3,3]

class Rig(Vrm):
    def __init__(self,p):
        super().__init__(p)
        self.src = p
        self.joints = self.d['skins'][0]['joints']
        self.ids = {self.nodes[j]['name']:j for j in self.joints}
        self.root = self.ids['hips']
        assert set(self.joints)-set(self.parent)=={self.root}
        assert all(len(y)==205 and np.max(abs(t*24-np.arange(205)))<.0001 for t,y in self.anim.values())
        self.raw = {k:y.astype(float) for k,(t,y) in self.anim.items()}
        self.ibm = {}
        self.v = {}
        for part in self.parts:
            j = part['bone']
            self.v.setdefault(j,[]).append(part['v'])
            self.ibm[j] = part['ibm'].astype(float)
            self.ibm[j][:3,3] *= 1000
        for j,arrays in self.v.items():
            v = np.unique(np.vstack(arrays),axis=0)*1000
            self.v[j] = v[ConvexHull(v).vertices] if np.linalg.matrix_rank(v-v[0])==3 else v

    def interpolate(self,f,tracks=None):
        t = np.asarray(f)-1
        i = np.clip(t.astype(int),0,len(next(iter((self.raw if tracks is None else tracks).values())))-2)
        w = (t-i)[:,None]
        out = {}
        for k,x in (self.raw if tracks is None else tracks).items():
            if k[1]=='rotation':
                out[k]=Slerp(np.arange(len(x)),R.from_quat(x))(t).as_quat()
            else:
                out[k]=x[i]+w*(x[i+1]-x[i])
            exact=w[:,0]==0
            out[k][exact]=x[i[exact]]
        return out

    def world(self,tr):
        N=len(next(iter(tr.values())))
        out={}
        def fk(j):
            if j not in out:
                n=self.nodes[j]
                assert 'matrix' not in n and np.allclose(n.get('scale',1),1)
                m=np.tile(np.eye(4),(N,1,1))
                m[:,:3,:3]=R.from_quat(tr.get((j,'rotation'),n.get('rotation',[0,0,0,1]))).as_matrix()
                m[:,:3,3]=1000*np.asarray(tr.get((j,'translation'),n.get('translation',[0,0,0])))
                out[j]=fk(self.parent[j]) @ m if j in self.parent else m
            return out[j]
        for j in self.joints: fk(j)
        return out

    def skin(self,tr):
        w=self.world(tr)
        return {j:w[j]@m for j,m in self.ibm.items()}

    def floor(self,s):
        def ymin(j,v):
            m=s[j][:,1,:]
            return (v@m[:,:3].T).min(0)+m[:,3]
        return np.min([ymin(j,v) for j,v in self.v.items()],axis=0)

    def hull(self,s,i):
        return np.vstack([points(v,s[j][i]) for j,v in self.v.items()])

def curve(x):
    t=np.clip(x,0.,1.)
    return t**3*(10+t*(-15+6*t))
