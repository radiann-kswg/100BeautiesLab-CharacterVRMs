"""Reopen results; CPU verification is authoritative for each selected part."""
import sys,os,ctypes,time
if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
from source import folder,original
from refine import candidates
from build import build
from scan16 import recalc
(folder/'Select').mkdir(exist_ok=True)
failures=[]
for n in sys.argv[1:]:
    try:
        assert (folder/'Search'/(n+'-gpu.json')).exists()
        candidates(n)
        build(n,True)
        d=recalc(n)
        print('success',n,d['hits'],d['transient'],flush=True)
    except Exception:
        import traceback
        traceback.print_exc()
        failures.append(n)
if failures:raise SystemExit('Failed models: '+', '.join(failures))
