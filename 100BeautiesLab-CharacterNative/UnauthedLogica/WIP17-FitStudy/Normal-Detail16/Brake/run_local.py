"""Run one character at a time, limiting CPU usage."""
import sys,os,time
if os.name=='nt':
    import ctypes
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
from search import explore
from refine import candidates
from build import build
from source import folder
(folder/'Select').mkdir(exist_ok=True)
for n in sys.argv[1:]:
    try:
        explore(n,60)
        candidates(n)
        build(n,True)
    except Exception:
        import traceback
        traceback.print_exc()
