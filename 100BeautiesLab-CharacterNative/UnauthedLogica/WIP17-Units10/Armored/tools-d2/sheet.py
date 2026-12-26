"""Join the sequential GPU renders. No processing of the source artwork."""
from pathlib import Path
from PIL import Image
import sys
unit=sys.argv[-1]
tools=Path(__file__).resolve().parent
cache=tools.parents[4]/'.cache/units10/armed-d2'/unit
folder=cache/'trial' if 'trial' in sys.argv else tools.parents[1]/'755IU/Armored'/unit
for filename,keys in [('preview',['stand','back','tray']),(unit+'-with-LD1',['frontLD1','backLD1'])]:
    frames=[Image.open(cache/(k+'.png')).convert('RGB') for k in keys]
    canvas=Image.new('RGB',(sum(f.width for f in frames)+8*(len(frames)-1),1180),'#dae5ed')
    x=0
    for img in frames:
        assert img.height==1180
        canvas.paste(img,(x,0))
        x+=img.width+8
    with (folder/(filename+'.png')).open('wb' if 'trial' in sys.argv else 'xb') as out:canvas.save(out,format='PNG')
    canvas.thumbnail((1340,475))
    canvas.save(cache/(filename+'-small.png'))