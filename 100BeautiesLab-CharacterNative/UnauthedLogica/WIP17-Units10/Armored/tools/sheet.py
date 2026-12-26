"""Join the three GPU renders, without recolouring or compositing effects."""
from pathlib import Path
from PIL import Image
import sys
unit=sys.argv[-1]
tools=Path(__file__).resolve().parent
cache=tools.parents[4]/'.cache/units10/armed181'/unit
frames=[Image.open(cache/(k+'.png')).convert('RGB') for k in ['stand','back','tray']]
canvas=Image.new('RGB',(sum(f.width for f in frames)+16,1180),'#dae5ed')
x=0
for img in frames:
    assert img.height==1180
    canvas.paste(img,(x,0))
    x+=img.width+8
canvas.save(tools.parent/('7274IS'+unit)/'preview.png')
canvas.thumbnail((1580,580))
canvas.save(cache/'small.png')
