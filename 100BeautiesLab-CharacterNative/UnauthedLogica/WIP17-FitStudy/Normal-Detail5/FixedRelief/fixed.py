"""Common resource policy, source identity and collision records. Run from repository root."""
from pathlib import Path
import sys,types,os
HERE=Path(__file__).resolve().parent
D=HERE.parent
SS=D/'SeatStrong'
CACHE=D.parents[3]/'.cache/7274-fixed-1228'
CACHE.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(SS))
# Reuse the Idle-only SeatStrong import path. Redirect temporary files before loading.
module=sys.modules['seat']=types.ModuleType('seat')
loader=SS/'seat.py'
module.__file__=str(loader)
exec(compile(loader.read_text(encoding='utf8').replace('7274-seatstrong-1228','7274-fixed-1228'),str(loader),'exec'),vars(module))
from seat import Source,read,save,sha,log,table,tm,np,path,Rig,File,T,C,gpu,fitlib,moderngl,idle
from adjust import replace
import contacts_lite as cl
import fcl
from lite import force
import model
from travel import inertia
from collections import defaultdict
# The legacy modules prepend Control5, which also has a verify.py.
sys.path.insert(0,str(HERE))
BASE={'30':SS,'11':D/'ServiceLite','27':D/'ServiceDrive','280':D/'ServiceLite'}
PREFIX=dict(zip(BASE,['744fe74e1244','47234910574f','751adc4acff7','22dcc0401e54']))
def src(n):return path(n,BASE[n]/'Models')
def source(n):
    assert sha(src(n)).startswith(PREFIX[n])
    return Source(n,BASE[n])
def rod(s,level):return 'Rail door rod '+s+' '+str(level)
def reference(a):
    n=a.n
    root=D/'ServiceFit' if n=='27' else BASE[n]
    data=read(root/('Before' if n=='27' else 'After')/(n+'.json'))
    local=read(root/'Receivers'/(n+'-raw.json'))
    assert local['prior' if n=='27' else 'sha']==a.r.sha
    return local['before' if n=='27' else 'times'],cl.full(data,a.r)
def build(a,mods,folder):
    f=File(src(a.n))
    for k,m in mods.items():replace(f,a,k,m)
    dest=path(a.n,folder/'Models')
    dest.parent.mkdir(parents=True,exist_ok=True)
    f.write(dest)
    digest=sha(dest)
    for p in src(a.n).parent.glob('*.json'):
        d=read(p)
        if 'trial' in d:
            assert d['trial']==a.r.sha
            d['trial']=digest
            save(dest.parent/p.name,d)
        else:(dest.parent/p.name).write_bytes(p.read_bytes())
    log(folder/(a.n+'-fit.json'),dict(source=a.r.sha,sha=digest,changes=list(mods)))
    return Source(a.n,folder)
def gap(a,k,h,m=None,q=None):
    x,y=[fcl.CollisionObject(tm.collision.mesh_to_BVH(j)) for j in [a.mesh(k) if m is None else m,a.mesh(h) if q is None else q]]
    d=[]
    for M in a.relative(k,h):
        x.setTransform(fcl.Transform(M[:3,:3],M[:3,3]))
        d.append(fcl.distance(x,y,fcl.DistanceRequest(),fcl.DistanceResult()))
    return np.array(d)
def overlap(a,s,lv):
    k=rod(s,lv);tag=s+' '+lv
    sleeve='Shoe rod sleeve '+tag
    d='Shoe door sleeve '+tag
    R=a.relative(k,sleeve)
    assert np.max(abs(R[:,:3,:3]-np.eye(3)))<1.e-6 and np.max(abs(R[:,:2,3]))<.0001
    z=a.mesh(d).bounds[:,2].mean()
    lo,hi=a.mesh(k).bounds[:,2,None]+R[:,2,3]
    values=[]
    for l,h in [(z-7,z+7),a.mesh(sleeve).bounds[:,2]]:
        lengths=np.maximum(0,np.minimum(h,hi)-np.maximum(l,lo))
        values.append(dict(F1=lengths[0],minimum=lengths.min(),at=T[np.argmin(lengths)]))
    return dict(length=a.mesh(k).extents[2],bore=values[0],actual=values[1],travel_mm=np.ptp(lo))
def engagement(a):return {s+' '+lv:overlap(a,s,lv) for s in 'LR' for lv in a.levels}
