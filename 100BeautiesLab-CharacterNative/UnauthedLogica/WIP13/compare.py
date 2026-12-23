"""Common orthographic lighting for direct VRM and native samples. No image overlays."""
import sys
from pathlib import Path
import numpy as np,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import board as b
from capture import Capture
src=Path(sys.argv[sys.argv.index('--')+1])
class Sample:
    def __init__(self,name):
        d=np.load(name+'.npz')
        self.bind=json.loads(str(d['links']))
        self.V={k:d['v'+k][:,[0,2,1]]*[1,1,-1] for k in self.bind}
        self.F={k:d['f'+k].tolist() for k in self.bind}
        self.color={k:tuple(c) for k,c in json.loads(str(d['colors'])).items()}
        self.bones=list(d['bones']); self.pose=d['motion']
    def mats(self,f):
        order=[0,2,1,3]
        basis=np.eye(4)[order]*np.array([1,1,-1,1])[:,None]
        return {k:basis@m@basis.T for k,m in zip(self.bones,self.pose[f])}
def link(n,old=False):
    p=(src if old else Path('series13'))/('7274IS'+n)
    b.capture=Capture(p)
def compare():
    b.studio()
    b.caption(-1.46,.903,'7274    /    FOLD STUDY',.079,b.ink,'LEFT')
    b.caption(1.46,.901,'FRAME   042      /      24 FPS      +      VRM  1.0',.037,b.accent,'RIGHT')
    for i,n in enumerate(('181','182','06')):
        x=(i-1)*.907+.106
        b.caption(x,.763,'IS  '+n,.044,b.accent)
        for j in range(2):
            z=.345-j*.804
            link(n,j==0)
            b.pose(42,x,z,.712,27,9)
            if i==0:b.caption(-1.46,z,'WIP  '+str(12+j),.046,b.ink,'LEFT')
    b.caption(-1.46,-.925,'UNAUTHED LOGICA    /    100BeautiesLab.',.031,b.accent,'LEFT')
    b.caption(1.46,-.925,'OPTICS    +    CONNECTORS',.032,b.accent,'RIGHT')
    b.shot(Path('optics.png'),1890,1220,3.1)
def study():
    b.studio()
    b.caption(-1.45,1.02,'7274IS181    /    ALICE',.072,b.ink,'LEFT')
    b.caption(1.45,1.02,'CORE       /       TRANSITION       /       STANDARD',.032,b.accent,'RIGHT')
    for i,(tag,mode) in enumerate([('CLAUDE     /     V1','v1'),('UNITY     /     WIP 12',12),('REVISION     /     WIP 13',13)]):
        x=(i-1)*.98
        b.caption(x,.884,tag,.041,b.accent)
        if mode=='v1':b.capture=Sample(mode)
        else:link('181',mode==12)
        for pos,f,el,sz in [(.55,1,11,.516),(-.114,42,9,.694),(-.814,88,9,.623)]:
            b.pose(f,x,pos,sz,28,el)
    b.shot(Path('alice.png'),1710,1350,3.12)
def contact():
    b.studio()
    b.caption(-1.63,1.244,'7274    /    ASSEMBLIES',.065,b.ink,'LEFT')
    b.caption(1.63,1.244,'F088   /   WIP 13',.042,b.accent,'RIGHT')
    for i,n in enumerate('00 05 06 07 11 14 20 27 30 112 181 182 273'.split()):
        x=(i%5-2)*.66+(.66 if i>=10 else 0)
        z=.832-(i//5)*.816
        link(n)
        b.pose(88,x,z,.637,10,7)
        b.caption(x,z-.37,'IS  '+n,.034,b.accent)
    b.shot(Path('standing.png'),2040,1570,3.46)
for mode in sys.argv[sys.argv.index('--')+2:]:globals()[mode]()
