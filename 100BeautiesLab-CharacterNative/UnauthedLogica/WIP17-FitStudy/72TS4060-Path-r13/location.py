"""Find separation at the real hold pose; all distances mm, +Y rear, +Z up."""
import sys,json
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
W=HERE.parent
sys.path[:0]=[str(W/'72TS-ArmoredVRM-r07'),str(W/'72TS-Path-r12/FeedR12')]
from shell import closed,h
CORE='Transfer__Core'
GLB='a7aff8ad4c3bbba44f6580d516616c26a22efb0ddbf666820f5477916c2698fc'
VRM='1b6301af1ce6fd657f32d63aa960c84493087d4dc7bff4cfca937abf701c8310'
def source():
    folder=Path(sys.argv[1]) if len(sys.argv)>1 else W/'72TS4060-Armor-r12'
    src=folder/'72TS4060-Armor-r12.glb'
    assert h.sha(src)==GLB and h.sha(folder/'72TS4060-Normal-r12-WIP.vrm')==VRM
    return src

def motion(path,frames):
    g,b=h.unpack(path)
    paths=h.paths(g,b)
    loc={}
    def walk(i,parent):
        n=g['nodes'][i]
        name=n['name']
        def channel(key,default):
            if (name,key) not in paths:return np.asarray([n.get(key,default)],float)
            t,x,m=paths[name,key]
            if m=='STEP':return x[np.searchsorted(t,frames,'right').clip(1)-1].astype(float)
            assert m=='LINEAR'
            ids=np.searchsorted(t,frames,side='left').clip(0,len(t)-1)
            assert abs(t[ids]-frames).max()<1e-5
            return x[ids].astype(float)
        r=h.mat(channel('rotation',[0,0,0,1]))
        p=1000*channel('translation',[0,0,0])
        if parent:
            R,P=loc[parent]
            p=P+np.einsum('tij,tj->ti',R,p)
            r=R@r
        else:r,p=h.C@r,p@h.C.T
        loc[name]=r,p
        for j in n.get('children',[]):walk(j,name)
    walk(0,None)
    return g,b,loc

def anchor(path):
    g,b,loc=motion(path,np.array([12.5]))
    r,p=loc[CORE]
    assert np.max(abs(r[0]-np.diag([-1,-1,1])))<1e-6
    origin=p[0]-[0,0,174.7]
    bodies={}
    for n in g['nodes']:
        name=n['name']
        if name==CORE or 'mesh' not in n:continue
        R,P=loc[name]
        bodies[name]=np.vstack([v[f] for v,f,pr in h.mesh(g,b,n)]).astype(float)@R[0].T*1000+P[0]-origin
    return origin,bodies

def envelopes(src):
    g,b=h.unpack(src)
    paths=h.paths(g,b)
    tm=np.unique(np.concatenate([t for t,x,m in paths.values()]))
    assert len(tm)==237
    bounds={}
    for n in g['nodes'][1:]:
        name=n['name']
        def fetch(key,default):
            if (name,key) not in paths:return np.asarray([n.get(key,default)],float)
            t,x,m=paths[name,key]
            assert m=='STEP'
            return x[np.searchsorted(t,tm,'right').clip(1)-1].astype(float)
        r=np.diag([-1,-1,1])@h.mat(fetch('rotation',[0,0,0,1]))
        p=fetch('translation',[0,0,0])*[-1000,-1000,1000]
        v=np.vstack([v for v,f,m in h.mesh(g,b,n)]).astype(float)*1000
        lo,hi=v.min(0),v.max(0)
        ctr=p+r@((hi+lo)/2)
        ext=abs(r)@((hi-lo)/2)
        bounds[name]=(np.broadcast_to(ctr-ext,(len(tm),3)),np.broadcast_to(ctr+ext,(len(tm),3)),r,p,v)
    return tm,bounds

def boxes(src,dock):
    origin,bodies=anchor(dock)
    times,bounds=envelopes(src)
    print('origin',origin,'normal Y min',min(v[0][:,1].min() for v in bounds.values()),flush=True)
    low=np.stack([x[0] for x in bounds.values()])
    high=np.stack([x[1] for x in bounds.values()])
    names=list(bounds)
    checks={}
    for key,t in bodies.items():
        a,b=t.min((0,1)),t.max((0,1))
        if b[1]<low[:,:,1].min()-100:continue
        limits=(high[:,:,0]>=a[0])&(low[:,:,0]<=b[0])&(high[:,:,2]>=a[2])&(low[:,:,2]<=b[2])
        if not limits.any():continue
        sep=np.where(limits,low[:,:,1]-b[1],np.inf)
        j,i=np.unravel_index(np.argmin(sep),sep.shape)
        checks[key]=[float(sep.min()),names[j],float(times[i]*24),int((sep<=0).sum())]
    print(sorted(checks.items(),key=lambda x:x[1][0])[:10])
    return origin,bodies,times,bounds,checks

if __name__=='__main__':
    boxes(source(),W/'72TS4060-BodyDock-r12/4060/dock.glb')
