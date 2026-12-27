"""Run GPU screening as one bounded queue, independent of the confirmation step."""
import sys,os,ctypes
if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
from search import explore
for n in sys.argv[1:]:explore(n,64)
