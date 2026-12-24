"""Before and after. The two poses in each column use identical camera and scale."""
from pathlib import Path
from mathutils import Matrix
import sys, math
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
import board as b
from capture import Capture
b.studio()
b.caption(-1.65,1.03,'7274    /    DEPLOYMENT',.065,b.ink,'LEFT')
b.caption(1.65,1.03,'VRM 1.0     /     24 FPS',.04,b.accent,'RIGHT')
for i,(n,frame,az,el,label,focus) in enumerate([
    ('181',38,153,6,'REAR AXLE','all'),
    ('182',55,53,13,'WRIST','arm'),
    ('182',74,9,12,'ARM SWING','all'),
    ('06',24,56,9,'VISOR','head')]):
    def visible(k):
        if focus=='arm':return k.startswith(('V2_L ','Seat L ','Ram.wrist.L','LTI_V2_L'))
        if focus=='head':return k.startswith(('V2_visor','Ram.visor.','V2_eye','Seat eye','V2_helmet','V2_no 06','Seat no 06','LTI_V2_helmet','V2_brow','V2_number'))
        return True
    x=(i-1.5)*.77+.11
    b.caption(x,.878,'IS '+n+'     /     F%03d'%frame,.041,b.accent)
    b.caption(x,-.954,label,.035,b.ink)
    poses=[]
    for root in ('../WIP13/series13','series14'):
        c=Capture(Path(root)/('7274IS'+n))
        rot=np.array(Matrix.Rotation(math.radians(el),3,'X')@Matrix.Rotation(math.radians(-az),3,'Z'))
        pts=np.vstack([np.array(value[0]) for k,value in c.at(frame).items() if visible(k)])@rot.T
        poses.append((c,pts.min(0),pts.max(0)))
    low=np.minimum(poses[0][1],poses[1][1])
    high=np.maximum(poses[0][2],poses[1][2])
    mag=.704/(high-low)[[0,2]].max()
    for r,(c,lo,hi) in enumerate(poses):
        b.capture=c
        z=.426-.831*r
        offset=((lo+hi)-(low+high))*.5*mag
        b.pose(frame,x+offset[0],z+offset[2],(hi-lo)[[0,2]].max()*mag,az,el,visible)
        if not i:b.caption(-1.65,z,'WIP '+str(13+r),.042,b.ink,'LEFT')
b.shot(Path('before-after.png'),2064,1356,3.46)
