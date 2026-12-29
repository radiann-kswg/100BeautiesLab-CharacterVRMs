"""Conditional static load cases. No measured mass distribution or material allowables."""
import sys,json,math,hashlib
from pathlib import Path
import numpy as np
home=Path(__file__).resolve().parent
source=Path(sys.argv[1])
db=json.loads(source.read_text('utf-8-sig'))
a=json.loads((home/'audit.json').read_text('utf8'))
names=[p[0] for p in a['parts']]
data=np.array([p[1:] for p in a['parts']])
units=['284','285']
mass={}
for unit in units:
    row,=[r for r in db if r.get('ModelNumber')=='AM-LG 7274IS'+unit]
    mass[unit]={v['about_EN']:v['value'] for v in row['Weight_kg']}
    assert mass[unit]=={'main unit':18,'armament unit':275}
# Equipment proxy: place each part at its surface centroid. Volume used only as a sensitivity weight.
def weights(col,case):
    w=np.zeros(len(data))
    for u in units:
        core=names.index(u+' Core #1')
        w[core]=mass[u]['main unit']
        mask=np.array([k.startswith(u+' ') and not k.startswith(u+' Core') for k in names])
        b=data[:,col]*mask
        if case=='pack':
            for i,k in enumerate(names):
                if k.startswith('285 ') and any(s in k for s in ('Pack','Head','Visor','Ear','Blade','Spine','Arm leaf','Forearm','Elbow')):b[i]*=1.5
        elif case=='arm':
            b[(data[:,0]<-490)]*=1.5
        elif case=='front':b[data[:,1]<-185]*=1.5
        w+=b/b.sum()*mass[u]['armament unit']
    assert abs(w.sum()-586)<1e-6
    return w
soles=data[[i for i,k in enumerate(names) if k.startswith('285 Sole #')]]
assert np.allclose(soles[:,7],0,atol=.01)
# Use a rectangle inset 20 mm on each side of the two-foot convex hull.
xmin,ymin=soles[:,5:7].min(axis=0)+20
xmax,ymax=soles[:,8:10].max(axis=0)-20
g=9.80665
def estimate(col,case):
    w=weights(col,case)
    c=np.average(data[:,:3],axis=0,weights=w)
    x,y,z=c
    gaps=[x-xmin,xmax-x,y-ymin,ymax-y]
    margins=np.array(gaps)/z
    return dict(method=('surface' if col==3 else 'volume'),bias=case,comMm=c.tolist(),
       marginL_R_front_back=gaps,angleDeg=np.degrees(np.arctan(margins)).tolist(),
       threshold_g=margins.tolist(),remainingAtPoint1gMm=min(gaps)-.1*z,
       leftRightN=(w.sum()*g*np.array([.5-x/744,.5+x/744])).tolist())
stability=[estimate(col,case) for col in (3,4) for case in ('base','pack','arm','front')]
# Load path envelopes. 1) all upper mass on two knee platforms / on one; 2) all on retainers by mistake.
# 3) offset arm, 4) no load sharing through braces: a notional 160x180 mm tube in each lower leg.
assert len([n for n in names if 'Cell #' in n])==16
W=293*g
d=36
def stress(mult,supports):
    F=W*mult/supports
    ax=160*180-154*174
    Z=(180*160**3-174*154**3)/(6*160)
    tau=4*F/(math.pi*d*d)
    sigma=32*F*80/(math.pi*d**3)
    tray=6*F*85/(150*12**2)
    return dict(multiplier=mult,supports=supports,upperN=F,shelfRootMPa=tray,
        waistSingleShearMPa=tau,waistBearingMPa=F/(9*d),pinBendingMPa=sigma,
        pinEquivalentEnvelopeMPa=math.hypot(sigma,math.sqrt(3)*tau),
        legAxialPlusBendingMPa=2*F/ax+2*F*207/Z,
        shelfThicknessMmAt100MPaN2=math.sqrt(6*F*85/(150*50)))
def shoulder(col):
    w=weights(col,'base')
    # Limit to right 284 parts supported by the shoulder beyond 490 mm.
    mask=np.array([k.startswith('284 ') for k in names])&(data[:,0]>490)
    val=w[mask]*g
    arm=data[mask,:3]-[330,20,1841]
    return dict(method=col,kg=val.sum()/g,momentNm=np.linalg.norm(val@arm[:,:2])*.001)
result=dict(dbSha256=hashlib.sha256(source.read_bytes()).hexdigest(),massKg=mass,weightN=2*W,
    hull=[xmin,xmax,ymin,ymax],stability=stability,stress=[stress(k,n) for n in [2,1] for k in [1,2,3]],
    shoulder=[shoulder(c) for c in [3,4]])
(home/'loads.json').write_text(json.dumps(result,indent=2)+'\n','utf8')
print(stability[0],stability[4],min(v['remainingAtPoint1gMm'] for v in stability),result['stress'][1])
