"""Rigid GLB hierarchy and all saved clip transforms. +Z up, millimetres."""
import sys
from pathlib import Path
import numpy as np

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
W=HERE.parent
sys.path[:0]=[str(HERE),str(W/'72TS-Transfer-Check-r07'),str(W/'72TS-ArmoredVRM-r07')]
import h_rig as h

CORE='Transfer__Core'


class Dock:
    def __init__(self,src):
        self.sha=h.sha(src)
        g,b=h.unpack(src)
        paths=h.paths(g,b)
        self.source=src
        self.tracks=len(paths)
        self.time=np.arange(601)/24.
        assert g['animations'][0]['name']=='CoreDeploy'
        self.tri={}
        self.p={}
        self.R={}
        self.local={}
        self.parents={}
        assert g['nodes'][0]['name']=='H'
        self.H=g['nodes'][0]['translation'][1]*1000
        for (n,prop),(times,x,mode) in paths.items():
            assert prop in ('translation','rotation') and mode in ('LINEAR','STEP')
            assert x.shape[0]==601 and np.max(abs(times-self.time))<1.e-6
            assert np.max(abs(x.astype(float)-x[::-1]))<1.e-6,(n,prop)
        def walk(i,parent=None):
            item=g['nodes'][i]
            n=h.clean(item['name'])
            assert n not in self.p and not {'matrix','scale','skin'}.intersection(item)
            def local(key,default):
                return np.array(paths[n,key][1] if (n,key) in paths else [item.get(key,default)],dtype=float)
            p=local('translation',[0,0,0])*1000
            r=h.mat(local('rotation',[0,0,0,1]))
            if parent is None:
                assert np.max(abs(r[0]-h.C.T))<1.e-6
                p,r=np.array([[0.,0.,self.H]]),np.eye(3)[None,:,:]
            self.local[n]=(p,r)
            self.parents[n]=parent
            if parent:
                p=self.p[parent]+np.einsum('tij,tj->ti',self.R[parent],p)
                r=self.R[parent]@r
            self.p[n]=np.broadcast_to(p,(601,3))
            self.R[n]=np.broadcast_to(r,(601,3,3))
            if 'mesh' in item:
                self.tri[n]=np.vstack([v[f] for v,f,prim in h.mesh(g,b,item)]).astype(float)*1000.
            for j in item.get('children',[]):walk(j,n)
        walk(0)
        assert len(self.p)==len(g['nodes'])
        assert CORE in self.tri
        self.xyz=self.p[CORE]
        self.radius=np.linalg.norm(self.tri[CORE],axis=2).max()
        assert self.radius<175.001

    def relative(self,n):
        return np.einsum('tji,tj->ti',self.R[n],self.xyz-self.p[n])

    def world(self,n,i):
        return self.tri[n]@self.R[n][i].T+self.p[n][i]

    def stats(self):
        return dict(sha=self.sha,keys=len(self.time),tracks=self.tracks,triangles=sum(map(len,self.tri.values())),
                    radius=self.radius,centre_start=self.xyz[0].tolist(),centre_out=self.xyz[300].tolist(),
                    centre_return_error=float(abs(self.xyz-self.xyz[::-1]).max()))


if __name__=='__main__':
    for src in sys.argv[1:]:
        d=Dock(Path(src))
        print(d.stats())
        for n,t in d.tri.items():
            if not n.startswith(('XLink','Belly__')):
                print(n,len(t),d.p[n][0].round(3),d.p[n][300].round(3))

