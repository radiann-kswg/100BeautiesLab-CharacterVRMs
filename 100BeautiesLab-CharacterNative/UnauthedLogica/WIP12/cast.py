"""Pre-machine body components. No separate shells or changes to shape at runtime."""
import numpy as np, re, json
from pathlib import Path
from geom import load
def exclude(k,n):
    return re.search(r'^(LTI_)?[LR](belt|guard|mantle)\d',k) or (n!='181' and k.startswith('Carrier'))
def machine(n):
    B,V,F,A,P=load(n)
    offsets=json.loads(Path('pack'+n+'.json').read_text())
    data={}
    for k,v in P.items():
        if exclude(k,n):continue
        t=np.array(offsets.get(B[k],[0.,0.,0.]))
        q=v+t
        data[k]=(q,F[k],B[k],t)
    return data
def roundstock(v,n):
    # Smooth outward profiles with a radial falloff towards machined reaction points
    r=np.linalg.norm(v,axis=1)
    a=122 if n=='181' else 100
    h=np.maximum(r-a,0)
    y=np.where(r<=a,r,a+(174.54-a)*np.tanh(h/((174.54-a)*.48)))
    return v*(y/np.maximum(1e-8,r))[:,None]
def tess(v,f,step):
    t=v[f]
    keep=[]
    for j in range(6):
        e=((t-np.roll(t,1,axis=1))**2).sum(2)
        wide=e.max(1)>step**2
        keep.append(t[~wide])
        if not wide.any():break
        a,b,c=np.take_along_axis(t[wide],((e[wide].argmax(1)[:,None]+np.arange(3))%3)[:,:,None],axis=1).transpose(1,0,2)
        mid=(a+c)*.5
        t=np.concatenate([np.stack([a,b,mid],1),np.stack([mid,b,c],1)])
    else:keep.append(t)
    t=np.vstack(keep)
    return t.reshape(-1,3),np.arange(t.size//3).reshape(-1,3)
