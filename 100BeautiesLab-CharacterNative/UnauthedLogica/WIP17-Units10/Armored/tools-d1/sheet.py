"""Join the four GPU renders, without recolouring or compositing effects."""
from pathlib import Path
from PIL import Image
import sys
unit=sys.argv[-1]
tools=Path(__file__).resolve().parent
cache=tools.parents[4]/'.cache/units10/armed-d1'
frames=[Image.open(cache/(k+'.png')).convert('RGB') for k in ['stand','back','gatling','twin']]
canvas=Image.new('RGB',(sum(f.width for f in frames)+24,1180),'#dae5ed')
x=0
for img in frames:
    assert img.height==1180
    canvas.paste(img,(x,0))
    x+=img.width+8
if 'trial' not in sys.argv:
    with (tools.parents[1]/'755IU/Armored/LD1/preview.png').open('xb') as out:canvas.save(out,format='PNG')
canvas.thumbnail((1580,580))
canvas.save(cache/'small.png')

