from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'WIP13'))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import board as b
for n in sys.argv[sys.argv.index('--')+1:]:
    q=Path('series14/7274IS'+n)
    a=q.parent/'Armored'/(q.name+'-Armored')
    b.studio()
    b.take(q)
    b.caption(-1.41,.48,q.name,.096,b.ink,'LEFT')
    b.caption(1.41,.48,'RIGID FOLD    /    REAR     +     WIP 14',.042,b.accent,'RIGHT')
    for i,f in enumerate((88,145,172,205)):
        b.pose(f,(i-1.5)*.72,.008,.645,165,12)
        b.caption((i-1.5)*.72,-.398,f'F{f:03d}',.043,b.ink)
    b.shot(q/'vrm-rear-deployment-20261224.png',1830,712,3)
    b.studio()
    b.caption(-1.41,.48,q.name,.096,b.ink,'LEFT')
    b.caption(1.41,.48,'IDENTIFICATION    /    VRM     +     WIP 14',.042,b.accent,'RIGHT')
    b.pose(1,-.99,0,.71,0,90)
    b.pose(88,0,0,.71,0,90)
    b.take(a)
    b.pose(1,.99,0,.71,0,90)
    for x,l in [(-.99,'CORE'),(0,'STANDARD'),(.99,'ARMORED')]:b.caption(x,-.419,l,.043,b.ink)
    b.shot(q/'vrm-top-20261224.png',1740,677,3)
    b.studio()
    b.pose(1,0,0,.90,33,11)
    b.shot(a/'vrm-armored-pose-20261224.png',1080,1080,1)
