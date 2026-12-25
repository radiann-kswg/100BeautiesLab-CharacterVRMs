"""Join the three GPU renders, without recolouring or compositing effects."""
from pathlib import Path
from PIL import Image
import sys,hashlib
unit=sys.argv[-1]
tools=Path(__file__).resolve().parent
cache=tools.parents[4]/'.cache/units10/armed-a2'/unit
folder=(cache/'candidate' if 'trial' in sys.argv else tools.parent)/('7274IS'+unit)
vrm=folder/('7274IS'+unit+'-Armored-WIP.vrm')
cache=cache/hashlib.sha256(vrm.read_bytes()).hexdigest()[:16]
frames=[Image.open(cache/(k+'.png')).convert('RGB') for k in ['stand','back','tray']]
canvas=Image.new('RGB',(sum(f.width for f in frames)+16,1180),'#dae5ed')
x=0
for img in frames:
    assert img.height==1180
    canvas.paste(img,(x,0))
    x+=img.width+8
with (folder/'preview.png').open('wb' if 'trial' in sys.argv else 'xb') as stream:canvas.save(stream,format='PNG')
canvas.thumbnail((1580,580))
canvas.save(cache/'small.png')
