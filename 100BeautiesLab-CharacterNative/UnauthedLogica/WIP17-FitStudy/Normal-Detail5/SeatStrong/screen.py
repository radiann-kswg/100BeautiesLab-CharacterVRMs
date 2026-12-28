"""Preflight changed geometry against every other bone at 817 poses."""
from seat import *
import contacts_lite as check
import fcl
from form import LIDS
def trial(folder):
    a=unit()
    b=unit(folder)
    keys=read(folder/'30-fit.json')['changes']
    prev=read(BASE/'After/30.json')
    raw=read(BASE/'Receivers/30-raw.json')
    assert raw['sha']==a.r.sha
    old=check.full(prev,a.r)
    new=check.partial(b.r,keys,old)
    result=dict(source=HASH,sha=b.r.sha,parts=keys,whole=check.delta(old,new,prev['names']))
    print('whole',result['whole'],flush=True)
    result['distances']={}
    for k in keys:
        side='L' if ' L' in k or '_L ' in k or k.endswith(' B') else 'R'
        key=rod(side,400 if 'window' in k else 490)
        x,y=[fcl.CollisionObject(tm.collision.mesh_to_BVH(b.mesh(z))) for z in [key,k]]
        d=[]
        for M in b.relative(key,k):
            x.setTransform(fcl.Transform(M[:3,:3],M[:3,3]))
            d.append(fcl.distance(x,y,fcl.DistanceRequest(),fcl.DistanceResult()))
        result['distances'][k]=[min(d),T[np.argmin(d)]]
    print('rod',result['distances'],flush=True)
    log(OUT/f'{folder.name}-preflight.json',result)
if __name__=='__main__':
    for folder in sys.argv[1:]:trial(WORK/folder)
