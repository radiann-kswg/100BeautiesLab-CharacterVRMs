"""Cross-check transfer reduction with the same GPU, geometry and paths in alternating order."""
import os,ctypes
from search import explore,save,folder
if __name__=='__main__':
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
    records=[]
    for n in '06 189 89 124 05 82 93 181 381 182 382'.split():
        data=dict(original=dict(seconds=0,bytes=0),compact=dict(seconds=0,bytes=0),counts=0)
        explore(n,64,verification=data)
        print('matched',data,flush=True)
        records.append(data)
    save(folder/'compact.json',records)
