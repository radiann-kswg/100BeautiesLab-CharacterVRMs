"""Screen internal backing plates for the two open GuideBrake passages on the full-length rod base.
Reject failures during layout. These temporary screens are never exported to Models."""
from seat import *
from form import build
from views import compare
import fcl

def box(lo,hi,sign):
    a,b=np.array(lo),np.array(hi)
    return tm.creation.box(extents=b-a).apply_translation((a+b)/2).apply_scale([sign,1,1])

def run():
    a=unit();g=unit(D/'GuideBrake')
    trials={};spec={}
    for s,sign in zip('LR',[1,-1]):
        x=sign*a.mesh(rod(s)).bounds[:,0].mean()
        y=a.mesh(rod(s)).bounds[:,1].mean()
        window=win(s)
        rail='V2_rail top '+('B' if s=='L' else 'A')
        # 1.2 mm back and two lips clear a 6.6 mm straight passage open in +|X|.
        block=box([x-4.5,y-4.5,-88],[x+.5,y+4.5,-67.4],sign)
        tool=box([x-3.3,y-3.3,-90],[x+3.,y+3.3,-65.],sign)
        u=tm.boolean.difference([block,tool])
        # Close the rail opening beyond the rod tip instead of bridging its sweep.
        cap=box([x-4,38,-60],[x+19,51.5,-58.8],sign)
        for k,b in [(window,u),(rail,cap)]:
            assert b.is_volume
            trials[k]=tm.util.concatenate([g.mesh(k),b])
            spec[k]=dict(bounds=b.bounds.tolist(),closed_insert=b.is_volume,wall_mm=1.2)
    folder=WORK/'baffles'
    digest=build(folder,trials)
    new=unit(folder)
    for k in trials:
        s='L' if '_L ' in k or k.endswith(' B') else 'R'
        r=rod(s,400 if 'window' in k else 490)
        x,y=[fcl.CollisionObject(tm.collision.mesh_to_BVH(new.mesh(j))) for j in [r,k]]
        hits=[]
        for t,M in zip(T,new.relative(r,k)):
            x.setTransform(fcl.Transform(M[:3,:3],M[:3,3]))
            if fcl.collide(x,y,fcl.CollisionRequest(),fcl.CollisionResult()):hits.append(t)
        spec[k]['rod_hits']=len(hits)
    log(OUT/'baffles.json',dict(prior=HASH,trial=digest,parts=spec))
    print(spec,flush=True)
    variants={'window':(new,[win(s) for s in 'LR']),'top':(new,['V2_rail top B','V2_rail top A'])}
    compare(a,variants,[88,1],OUT/'baffle-views.json')
if __name__=='__main__':run()
