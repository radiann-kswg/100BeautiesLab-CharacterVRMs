"""blender -b --factory-startup -P thumb.py -- <UnauthedLogica folder> <folder> <unit>...: 1080 px picture of the standing pose, same set-up as WIP14/board.py; plus a study sheet of six frames"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
a=sys.argv[sys.argv.index('--')+1:];sys.path.insert(0,str(Path(a[0])/'WIP14'));import board as b
for n in a[2:]:
    r=Path(a[1]).resolve()/('7274IS'+n);b.take(r);b.studio();b.pose(88,0,0,.88,26,10);b.shot(r/(r.name+'-WIP.png'),1080,1080,1)
    b.studio();b.pose(1,0,0,.86,26,14);b.shot(r/(r.name+'-core.png'),1050,1050,1)
    b.studio()
    for i,f in enumerate((1,13,25,37,46,55,64,88)): b.pose(f,-1.05+(i%4)*.7,.35-.7*(i//4),.62,27,12)
    b.shot(r/(r.name+'-steps.png'),2000,1000,2.8)
