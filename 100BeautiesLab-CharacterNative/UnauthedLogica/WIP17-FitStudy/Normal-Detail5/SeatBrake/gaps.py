"""Test the opening throughout both transitions at 32 samples per frame."""
from build30 import *
from itertools import product
import collections

def run():
    r=V.Rig(V.path('30', ROOT/'Models'))
    N=[p['name'] for p in r.parts]
    verts,obs=bounds(r,r.skin({k:v[:1] for k,v in r.raw.items()}))
    req=fcl.DistanceRequest()
    pairs={}
    for s,level in product(['L','R'],['400','490']):
        door='Armour back shell A Door A '+s
        for part in ['Rail door rod '+s+' '+level,'EdgeRod'+s+level+' plate']:
            pairs[N.index(door),N.index(part)]=[float('inf'),0]
        surfaceName='V2_'+s+' window' if level=='400' else 'V2_rail top '+('B' if s=='L' else 'A')
        pairs[N.index(surfaceName),N.index('Rail door rod '+s+' '+level)]=[float('inf'),0]
    grid=np.arange(1,205.01,1/32)
    indices=set(sum(pairs,()))
    for tt in np.array_split(grid,64):
        mats=r.skin(r.interpolate(tt))
        for j,t in enumerate(tt):
            for k in indices:
                z=mats[r.parts[k]['bone']][j]
                obs[k].setTransform(fcl.Transform(z[:3,:3].copy(),z[:3,3].copy()))
            for (a,b),best in pairs.items():
                v=fcl.distance(obs[a],obs[b],req,fcl.DistanceResult())
                if v<best[0]:best[:]=[float(v),float(t)]
    print('Minimum gaps',pairs)
    assert min(x[0] for x in pairs.values())>0
    def expand(path,sha):
        data=read(path)
        assert sha==data['sha']
        return {(a,b):set(k for i,j in spans for k in range(round(4*i),round(4*j)+1)) for a,b,spans in data['hits']}
    old=expand(FB/'After/30.json',digest(edited('30')))
    cur=expand(ROOT/'After/30.json',r.sha)
    keys=sorted(old.keys()|cur.keys())
    extra=sum(len(cur.get(k,set())-old.get(k,set())) for k in keys)
    delta={N[a]+' / '+N[b]:[len(old.get((a,b),())),len(cur.get((a,b),()))] for a,b in keys if old.get((a,b))!=cur.get((a,b))}
    print('Extra',extra,'changed',len(delta))
    save(ROOT/'gaps.json',dict(sha=r.sha,times=len(grid),gapMmFrame={N[a]+' / '+N[b]:v for (a,b),v in pairs.items()},
         fullQuarterFrameDelta=delta,addedPairTimes=extra))
    # Keep flush seam hits in the raw counts. Only accept them after full seating.
    seats={}
    for a,b in keys:
        diff=cur.get((a,b),set())-old.get((a,b),set())
        if not diff:continue
        assert (a,b) in [(335,372),(336,373),(279,370),(333,371)],(a,b)
        j=r.parts[b]['bone']
        e=r.interpolate(np.array(sorted(diff))*.25)[j,'translation']
        assert np.max(abs(e))<1e-9, (N[a],N[b],np.max(abs(e)))
        seats[N[b]]=len(diff)
    save(ROOT/'seams.json',dict(sha=r.sha,flushSamples=seats,otherAddedTimes=extra-sum(seats.values())))
if __name__=='__main__':run()
