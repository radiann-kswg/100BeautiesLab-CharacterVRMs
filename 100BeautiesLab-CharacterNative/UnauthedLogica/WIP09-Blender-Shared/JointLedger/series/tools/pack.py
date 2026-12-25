"""python pack.py <WIP13 folder> <folder> <unit>...: WIP13/rigid.py + track extraction, without needing scipy"""
import sys,types,numpy as np
from pathlib import Path
try: from scipy.spatial.transform import Rotation
except ImportError:
    class Rotation:
        def __init__(s,q): s.q=np.asarray(q,float)/np.linalg.norm(q)
        from_quat=classmethod(lambda c,q:c(q))
        def as_quat(s): return s.q
        def as_matrix(s):
            x,y,z,w=s.q;return np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],[2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],[2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    m=types.ModuleType('scipy.spatial.transform');m.Rotation=Rotation
    for k in('scipy','scipy.spatial'): sys.modules[k]=types.ModuleType(k)
    sys.modules['scipy.spatial.transform']=m
sys.path.insert(0,sys.argv[1]);from rigid import rigid;from extract_motion import write_tracks
for n in sys.argv[3:]:
    r=Path(sys.argv[2])/('7274IS'+n);rigid(r/(r.name+'-WIP.vrm'));rigid(r/(r.name+'-motion.glb'));write_tracks(r)
