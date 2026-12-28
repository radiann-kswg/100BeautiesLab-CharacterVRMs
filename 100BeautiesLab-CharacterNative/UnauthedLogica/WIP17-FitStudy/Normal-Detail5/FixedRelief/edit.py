"""Run the SeatStrong headless Blender workflow on the selected model only."""
import sys
from pathlib import Path
root=Path(__file__).resolve().parent
n=sys.argv[-1]
assert n in ('30','11','27','280')
if 'bpy' in sys.modules or '--' in sys.argv:
    p=root.parent/'SeatStrong/blender30.py'
    code=p.read_text(encoding='utf8').replace("==['30']","==['"+n+"']").replace('7274-seatstrong-1228','7274-fixed-1228').replace('-SeatStrong.blend','-FixedRelief.blend')
    exec(compile(code,str(p),'exec'),{'__name__':'__main__','__file__':__file__})
else:
    from fixed import *
    p=SS/'bounds_gpu.py'
    code=p.read_text(encoding='utf8').replace('7274IS30','7274IS'+n).replace("path('30',","path('"+n+"',").replace('edit/30.json','edit/'+n+'.json').replace('-SeatStrong.blend','-FixedRelief.blend')
    scope={'__name__':'fixed_bounds'}
    exec(compile(code,str(p),'exec'),scope)
    scope.update(OUT=HERE,WORK=CACHE)
    scope['run']()
