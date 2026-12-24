"""Three isolated mechanisms, direct VRM geometry. Each inset is fitted independently."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import board as b
from capture import Capture
b.studio()
b.caption(-1.70,1.18,'7274    /    MECHANICAL JOINTS',.07,b.ink,'LEFT')
b.caption(1.70,1.18,'WIP 14    /    VRM 1.0    /    24 FPS',.037,b.accent,'RIGHT')
def mask(k):
    if n=='181':return k.startswith(('V2_stay','Stay181.'))
    if n=='182':return k.startswith(('V2_L forearm','V2_L connector','V2_L pin','V2_L elbow','Seat L pin','Ram.wrist.L'))
    return k.startswith(('V2_visor','Ram.visor.','V2_eye','Seat eye','V2_helmet','V2_no 06','Seat no 06','LTI_V2_helmet'))
for j,(n,label,frames,view) in enumerate([
    ('181','REAR ROCKER',[28,34,40],(60,12)),
    ('182','WRIST',[47,59,74],(61,7)),
    ('06','VISOR',[20,32,45],(62,14))]):
    b.capture=Capture(Path('series14/7274IS'+n))
    z=.742-.77*j
    b.caption(-1.70,z+.053,'IS '+n,.061,b.ink,'LEFT')
    b.caption(-1.70,z-.023,label,.035,b.accent,'LEFT')
    for i,f in enumerate(frames):
        x=(i-1)*.97+.256
        b.pose(f,x,z+.006,.598,*view,mask)
        b.caption(x,z-.337,'F%03d'%f,.036,b.ink)
b.shot(Path('joints.png'),1920,1370,3.6)
