"""Join the three GPU renders, without recolouring or compositing effects."""
from pathlib import Path
from PIL import Image
tools=Path(__file__).resolve().parent
cache=tools.parents[5]/'.cache/units10/id1armed'
frames=[Image.open(cache/(k+'.png')).convert('RGB') for k in ['stand','tray','five']]
canvas=Image.new('RGB',(sum(f.width for f in frames)+16,1100),'#dae5ed')
x=0
for img in frames:
    assert img.height==1100
    canvas.paste(img,(x,0))
    x+=img.width+8
canvas.save(tools.parent/'ID1/preview.png')
canvas.thumbnail((1580,580))
canvas.save(cache/'small.png')
