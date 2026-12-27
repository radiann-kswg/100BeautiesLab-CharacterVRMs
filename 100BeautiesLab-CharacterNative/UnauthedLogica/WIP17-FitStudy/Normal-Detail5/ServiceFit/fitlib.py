"""ServiceFit. Run from the repository root, Python 3.12 -B."""
from pathlib import Path
import sys, os
FIT=Path(__file__).resolve().parent
SD=FIT.parent/'ServiceDrive'
SCR=Path('.cache/service-fit-7274').resolve()
sys.path[:0]=[str(FIT.parent/k) for k in ('ServiceDrive','EdgeDrive','GuardDrive','PadDrive','Contact5','.','../Normal-Surface','../Ground-5','Mechanics')]
from bore import *
from measure import Parts, digest
import contacts, pair_check, fleet
import json, hashlib
UNITS=['11','27','30','280']
def original(n):return V.path(n,SD/'Models')
def edited(n):return V.path(n,FIT/'Models')
T=np.unique(np.r_[np.arange(1,6.01,1/32),np.arange(6,200.01,.25),np.arange(200,205.01,1/32)])
assert len(T)==1097
def full(n,group):
    fleet.HERE=FIT
    fleet.source=lambda n: SD/'Models'
    return fleet.run(n,group)
def local(n,prior):
    root=FIT/'Receivers'
    contacts.risk=pair_check.scope
    g=contacts.measure(n,(SD if prior else FIT)/'Models',prior,directory=root)
    save(root/(n+('-prior' if prior else '')+'-times.json'),{k:sorted(v) for k,v in g.items()})
    return g
def compare(n):
    root=FIT/'Receivers'
    g,h=[read(root/(n+suffix+'-times.json')) for suffix in ['-prior','']]
    val={k:[len(g.get(k,[])),len(h.get(k,[])),len(set(h.get(k,[]))-set(g.get(k,[])))] for k in sorted(g.keys()|h.keys())}
    save(root/(n+'-summary.json'),val)
    print(n,len(g),len(h),sum(t[2] for t in val.values()),flush=True)
if __name__=='__main__':
    group=sys.argv[1]
    assert group in ['Before','After']
    for n in sys.argv[2:] or UNITS:
        assert n in UNITS
        full(n,group)
        local(n,group=='Before')
        if group=='After':compare(n)
