"""Rigid packing study. Only machine parts, no spherical cover meshes."""
from geom import *
import sys
from pathlib import Path
from scipy.spatial import ConvexHull
def directions(res=31):
    i=np.arange(res**2)
    a=i*(np.pi*(3-5**.5));z=1-(2*i+1)/len(i)
    r=np.sqrt(1-z*z)
    return np.r_[np.c_[r*np.cos(a),r*np.sin(a),z],np.eye(3),-np.eye(3)]
def cut(k,n):
    return re.search(r'^(LTI_)?[LR](belt|guard|mantle)\d',k) or (n!='181' and k.startswith('Carrier'))
def params(k,b,n,p):
    # Select the extension direction of the supported module in the folded pose
    x,y,z=(p.min(0)+p.max(0))*.5
    s=lambda x:1 if x>0 else -1
    k=k.removeprefix('V2_')
    if b=='Guide001':return 'crown',(0,0,1)
    if n=='181':
        if k.startswith('no '):return 'serial',(0,1,0)
        if 'back plate' in k or k.startswith('Carrier'):return 'rail',(0,1,0)
        if 'stay' in k:return 'stay',(0,.9,-.8)
        if k.startswith('pelvis'):return 'belly',(0,-.23,-1)
        if k.startswith('dock port under'):return 'dock',(0,0,-1)
        if k.startswith('dock port rear'):return 'rail',(0,1,0)
        if 'tyre' in k and 'stay' not in k:return b,(s(x),0,0)
        return
    if 'pin' in k and re.match('^[LR] pin',k):return b,(0,1,0)
    if re.match('eye|no ',k):return b,(0,1,0)
    if k=='front block':return b,(0,-.62,-1)
    if k=='hip beam':return b,(0,0,-1)
    if 'rail bottom' in k:return b,(0,0,-1)
    if 'back shell' in k or 'back pack' in k:return 'rear',(0,1,0)
    if k.startswith('pelvis') or k=='belly ring':return 'belly',(0,0,-1)
    if re.match('^[LR] (petal|pod|facet|wing|cap|fin|shoulder cover)',k):return b,(s(x),.1,.94)
    if re.match('^[LR] (forearm|elbow)',k):return b,(s(x),0,-.25)
    if 'side shell' in k:return b,(s(x),0,.08)
    if 'door' in k:return b,(0,-1,0)
    if k.startswith('breast '):return b,(0,-1,0)
    if k.startswith('spine rail'):return b,(0,.45,-1)
    if 'shin armour' in k and n=='182':return b,(.18*s(x),.15*s(y),-1)
    if re.search('heel|sole|toe|shoe| tyre|drive\\d|bit\\d|omni|fork|hover ring|landing pin|lift lamp|output disc|cuff|rim|stator',k) and z<-24:
        return b,(0,0,-1)
    if re.search('shin armour|calf|window|blade',k) and z<-20:return b,(x,y,z)
def stats(P):
    d=directions()
    v=np.vstack(list(P.values()))
    hull=ConvexHull(v)
    a=(v[hull.vertices]@d.T).max(0)
    return np.round(np.r_[np.ptp(v,0),np.linalg.norm(v,axis=1).max(),-hull.equations[:,3].max(),a.mean(),np.percentile(a,5)],2).tolist()
def arrange(n,mode='test'):
    B,V,F,A,P=load(n)
    P={k:v for k,v in P.items() if not cut(k,n)}
    groups={}
    for k,p in P.items():
        r=params(k,B[k],n,p)
        if r:groups[B[k]]=r
    sets={}
    for k in P:
        if B[k] in groups:
            name,axis=groups[B[k]]
            if name not in sets:sets[name]=([],axis)
            sets[name][0].append(k)
    trans={b:np.zeros(3) for b in set(B[k] for k in P)}
    for name,(keys,axis) in sets.items():
        v=np.vstack([P[k] for k in keys])
        u=np.array(axis)/np.linalg.norm(axis)
        d=v@u
        s=np.min(np.sqrt(np.maximum(0,174.52**2-(v*v).sum(1)+d*d))-d)
        if n!='181':
            if any(' pin' in k for k in keys):s=13.
            if any('V2_eye' in k or 'V2_no ' in k for k in keys):s=14.
            if name=='belly' and n=='182':s=106.
            
            if n=='182' and any('calf' in k or 'shin armour' in k for k in keys):u=np.array([0.,0.,-1.]);s=36.
            if n=='182' and any('blade' in k or 'cuff' in k or 'group' in k and 'window' in k for k in keys):u=np.array([0.,0.,-1.]);s=45.
            if any('spine rail' in k for k in keys):s=26.
            if any('group' in k and 'shoe' in k for k in keys):u=np.array([-np.sign(v.mean(0)[0])*.33,-np.sign(v.mean(0)[1])*.33,-.88]);s=67.
            if any('elbow cap' in k for k in keys):s-=13.
            if any('V2_breast' in k or 'door' in k for k in keys):s=min(s,17.)
            if any('no ' in k or 'eye' in k for k in keys):s=4.
            if name=='crown':s=73. if n=='182' else s+7.
            if name=='rear':s-=6.
            if name=='belly' and n!='182':s=min(s,91.)
        if name=='dock' and n=='181':s=95.
        if name=='serial' and n=='181':s=16.
        if name=='rail' and n=='181':s=47.
        if name=='crown' and n=='181':s=37.
        if s<=.1:continue
        for k in keys:trans[B[k]]=u*s
    Q={k:v+trans[B[k]] for k,v in P.items()}
    print(n,stats(P),stats(Q))
    Path('pack'+n+'.json').write_text(json.dumps({b:t.tolist() for b,t in trans.items() if np.max(abs(t))>0},indent=2))
if __name__=='__main__':
    for n in sys.argv[1:]:arrange(n)
