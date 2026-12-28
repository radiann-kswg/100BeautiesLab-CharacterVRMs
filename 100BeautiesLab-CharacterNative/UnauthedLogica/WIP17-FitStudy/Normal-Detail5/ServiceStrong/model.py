"""Read the exact ServiceDrive / ServiceFit GLBs in the repository's F1 frame (mm)."""
import os, sys, json, hashlib, csv
from pathlib import Path
for k in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','NUMEXPR_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[k]='1'
if os.name=='nt':
    import ctypes
    dll=ctypes.WinDLL('kernel32')
    dll.GetCurrentProcess.restype=ctypes.c_void_p
    proc=ctypes.c_void_p(dll.GetCurrentProcess())
    mask,system=ctypes.c_size_t(),ctypes.c_size_t()
    assert dll.GetProcessAffinityMask(proc,ctypes.byref(mask),ctypes.byref(system))
    cpus=[i for i in range(64) if mask.value>>i&1][-4:]
    assert dll.SetProcessAffinityMask(proc,ctypes.c_size_t(sum(1<<i for i in cpus)))
    assert dll.SetPriorityClass(proc,0x4000)
import numpy as np
import trimesh as tm
HERE=Path(__file__).resolve().parent
D=HERE.parent
CACHE=D.parents[3]/'.cache/7274-strength-1228'
sys.path.insert(0,str(D.parent/'Ground-5'))
from rig import Rig, path, C, points
UNITS={'11':18,'27':18,'30':19,'280':17}
G=9.80665
T=np.unique(np.r_[np.arange(1,6.01,1/32),np.arange(6,200.01,.25),np.arange(200,205.01,1/32)])
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def save(p,obj):
    p.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False,default=lambda x:x.tolist())+'\n',encoding='utf8')
def table(p,rows):
    with p.open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,list(dict.fromkeys(k for r in rows for k in r)))
        w.writeheader()
        w.writerows(rows)

class Unit:
    def __init__(self,n,edition):
        self.n=n
        self.ed=edition
        self.r=r=Rig(path(n,D/edition/'Models'))
        fit=read(D/'ServiceFit'/f'{n}-fit.json')
        assert r.sha==fit['sha' if edition=='ServiceFit' else 'source']
        self.changed=fit['changes']
        self.sections=read(D/'ServiceFit'/f'{n}-sections.json')['parts']
        self.p={p['name']:p for p in r.parts}
        assert len(self.p)==len(r.parts)
        self.sk=r.skin(r.interpolate(T))
        self.meshes={}
        self.levels=['400','490'] if n=='30' else ['383','473']
        self.label=dict(unit=n,edition=edition)
    def bone(self,k):return self.p[k]['bone']
    def mesh(self,k):
        if k not in self.meshes:
            p=self.p[k]
            v,ix=np.unique(p['v'],axis=0,return_inverse=True)
            v=points(v*1000,self.sk[p['bone']][0])-C
            self.meshes[k]=tm.Trimesh(v,ix.ravel()[p['f']],process=False)
        return self.meshes[k]
    def matrices(self,k):
        b=self.sk[self.bone(k)]
        a=b@np.linalg.inv(b[0])
        a[:,:3,3]+=a[:,:3,:3]@C-C
        return a
    def relative(self,k,ref):
        return np.linalg.inv(self.matrices(ref))@self.matrices(k)
    def same(self,k):return [t for t in self.p if self.bone(t)==self.bone(k)]
    def frame(self,s):
        return next(k for k in self.sections if self.sections[k]['mate']=='Rail door post '+s and 'frame' in k)
    def shell(self,s):
        return next(k for k in self.sections if self.sections[k]['mate']=='Rail door post '+s and 'shell' in k)
    def tag(self):return self.n+'-'+self.ed
