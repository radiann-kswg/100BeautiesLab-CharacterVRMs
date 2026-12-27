"""コマと静止画を 1 枚の PNG に並べる。python sheets.py <.cache/dock755> <LE2|LR1|LR3>"""
import sys
from pathlib import Path
from PIL import Image
src,u=Path(sys.argv[1]),sys.argv[2];n={'LR3':396}.get(u,393);out=Path(__file__).resolve().parent.parent/f'755IU-{u}-LD1-Docked'
def grid(files,cols,w,h,to):
    s=Image.new('RGB',(cols*w,-(-len(files)//cols)*h))
    for i,p in enumerate(files):s.paste(Image.open(p).convert('RGB').resize((w,h),Image.LANCZOS),(i%cols*w,i//cols*h))
    s.save(out/to,optimize=True)
grid([src/f'still_{u}_{v}_{n}.png' for v in('front','side','rear','top')],2,1280,800,f'755IU-{u}-LD1-docked.png')
steps=[src/f'mv_{u}_film_{f:03d}.png' for f in(1,36,51,71,95,125,189,250,318,345,366,n)]
if all(p.exists() for p in steps):grid(steps,3,640,400,f'755IU-{u}-LD1-steps.png')
