"""Test the opening throughout both transitions at 32 samples per frame."""
from build30 import *
ROOT=Path(__file__).resolve().parent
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
        if level=='490':
            for name in ('Lid lid '+s+'0','Lid lid '+s+'1','Armour side shell1 G009' if s=='L' else 'Armour side shell-1 G007'):
                target='Shoe rod sleeve ' if name.startswith('Armour') else 'Rail door rod '
                pairs[N.index(name),N.index(target+s+' '+level)]=[float('inf'),0]
            cheek='Cheek L | V2_octagon helmet B' if s=='L' else 'Cheek R | V2_octagon helmet A'
            pairs[N.index(cheek),N.index('Shoe rod sleeve '+s+' 490')]=[float('inf'),0]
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
    old=expand(ROOT.parent/'Bridge30/After/30.json',digest(V.path('30',ROOT.parent/'Bridge30/Models')))
    cur=expand(ROOT/'After/30.json',r.sha)
    keys=sorted(old.keys()|cur.keys())
    extra=sum(len(cur.get(k,set())-old.get(k,set())) for k in keys)
    delta={N[a]+' / '+N[b]:[len(old.get((a,b),())),len(cur.get((a,b),()))] for a,b in keys if old.get((a,b))!=cur.get((a,b))}
    print('Extra',extra,'changed',len(delta))
    save(ROOT/'gaps.json',dict(sha=r.sha,times=len(grid),gapMmFrame={N[a]+' / '+N[b]:v for (a,b),v in pairs.items()},
         fullQuarterFrameDelta=delta,addedPairTimes=extra))
if __name__=='__main__':run()
