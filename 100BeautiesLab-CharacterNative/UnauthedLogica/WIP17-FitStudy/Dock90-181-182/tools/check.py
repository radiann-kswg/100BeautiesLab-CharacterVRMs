"""Run the repository triangle test on 1/4-frame SLERP samples including simultaneous accessories."""
import sys
from pathlib import Path
folder=Path(__file__).resolve().parent.parent
ref=folder.parent.parent/'Tools/region_pairs.py'
sys.argv=['blender','--',str(folder/'7274IS181-182-Docked-WIP.vrm'),str(folder/'quarter.json')]
code=ref.read_text(encoding='utf8')
s="""from mathutils import Quaternion
def subdivide(path,a):
    if path=='translation':
        return np.stack([np.interp(np.arange(4*len(a)-3)/4,np.arange(len(a)),c) for c in a.T],axis=1)
    q=[Quaternion((w,x,y,z)).normalized() for x,y,z,w in a]
    r=[l.slerp(h,t/4) for l,h in zip(q,q[1:]) for t in range(4)]+[q[-1]]
    return np.array([(v.x,v.y,v.z,v.w) for v in r])
parallel={}
"""
assert 'for an in d[\'animations\']:' in code
code=code.replace("for an in d['animations']:",s+"for an in d['animations']:")
code=code.replace('    N=max(map(len,tr.values()));W={}',"""    if an['name']=='GunCycle':
        parallel=tr
        continue
    if an['name']=='BladeCycle':
        assert not set(tr).intersection(parallel)
        tr.update(parallel)
        an['name']='BladeCycle+GunCycle'
    tr={k:subdivide(k[1],a) for k,a in tr.items()}
    N=max(map(len,tr.values()));W={}""")
exec(compile(code,str(ref),'exec'))
