"""Capsule spacing for support tracks. All lengths mm."""
import numpy as np
def dot(a,b):
    return (a*b).sum(-1)
def norm(a):
    return np.sqrt(dot(a,a))
def unit(a):
    return a/np.maximum(norm(a),1e-20)[...,None]
def gap(a,b,p,q):
    d,e,c=b-a,q-p,p-a
    A,B,E=dot(d,d),dot(d,e),dot(e,e)
    C,F=dot(c,d),dot(c,e)
    s=np.clip((C*E-B*F)/np.maximum(A*E-B*B,1.e-12),0.,1.)
    t=np.clip((B*s-F)/E,0.,1.)
    s=np.clip((C+B*t)/A,0.,1.)
    return norm(d*s[...,None]-e*t[...,None]-c)
def against(paths,frames,a,b,r):
    yes=np.ones(len(a),bool)
    for row in paths:
        e=np.asarray(row["points"])[frames]
        rad=r+row["radius"]+.18
        for t in range(e.shape[1]-1):
            p,q=e[:,t],e[:,t+1]
            lo=np.maximum(np.minimum(a,b),np.minimum(p,q))
            hi=np.minimum(np.maximum(a,b),np.maximum(p,q))
            ix=np.where(yes&((lo-hi).max(-1)<rad))[0]
            if len(ix):
                yes[ix]=gap(a[ix],b[ix],p[ix],q[ix])>=rad
    return yes
def count(d,r):
    l=d.min()-6*r-.5
    return 1+int(np.ceil((d.max()-d.min()+.5)/(.83*l))) if l>2 else 1000


def wheel_free(a,b,r):
    # Minkowski bound in wheel coordinates (r11 swept envelope).
    ok=np.ones(len(a),bool)
    x,y=a.copy(),b.copy()
    for j in range(4):
        c=x[:,1]+5
        d=y-x
        for span,radius in [(21.001,69.001),(43.25,26.7)]:
            lim=span+r+.05
            speed=np.where(abs(d[:,1])>1e-9,d[:,1],1.e-9)
            lo=(-lim-c)/speed
            hi=(lim-c)/speed
            l=np.maximum(0.,np.minimum(lo,hi))
            h=np.minimum(1.,np.maximum(lo,hi))
            offset=x[:,[0,2]]-[212,69]
            v=d[:,[0,2]]
            t=np.clip(-dot(offset,v)/np.maximum(dot(v,v),1.e-12),l,h)
            clearance=norm(offset+v*t[:,None])-radius-r
            ok&=(l>h)|(clearance>.05)
        x=x[:,[1,0,2]]*[1,-1,1]
        y=y[:,[1,0,2]]*[1,-1,1]
    return ok
