"""Compare normalized outlines using Claude's routine, and render the rigid meshes."""
from pathlib import Path
import sys,json
from PIL import Image,ImageDraw,ImageFont
import numpy as np
here=Path(__file__).resolve().parent
r3=here.parents[1]
u=r3.parents[1]
tmp=u.parents[1]/'.cache/wip17/detail27/ports'
sys.path.insert(0,str(u/'DesignSystem/tools'))
sys.path.insert(0,str(r3/'Axis'))
from silhouette import tris,sil,selfcheck,S,H
selfcheck()
def iou(a,b):
    return float((a&b).sum()/(a|b).sum())
result={}
for label,base in [('before',r3/'Axis'),('candidate',tmp)]:
    p=[tris(next((base/('7274IS'+n)).glob('*.vrm'))) for n in ('89','189')]
    front,side=[iou(*[sil(v,a) for v in p]) for a in (0,2)]
    result[label]=dict(front=front,side=side,mean=.5*(front+side))
    masks=[sil(v,0) for v in p]
    for lo,hi in [(.4,.6),(.6,.8)]:
        band=slice(int(S*.95-H*hi),int(S*.95-H*lo))
        result[label][f'front{round(lo*100)}to{round(hi*100)}']=iou(*(m[band] for m in masks))
print(result)
(tmp/'iou.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
if '--no-image' not in sys.argv:
    import compare as photo
    photo.here=tmp
    photo.packet=lambda n:next((r3/'Axis'/('7274IS'+n)).glob('*.vrm'))
    tile=photo.size
    page=Image.new('RGB',(4*tile+60,2*tile+160),'white')
    dr=ImageDraw.Draw(page)
    dr.text((26,12),'7274    /    武装姿の輪郭',font=photo.font(33),fill='#183347')
    for j,heading in enumerate(['従来の形','開放端と戸の受け','正面','側面']):
        dr.text((22+(tile+6)*j,72),heading,font=photo.font(23),fill='#36716f')
    for k,n in enumerate(['89','189']):
        for j,eye in enumerate([(.56,.31,1),(.56,.31,1),(0,0,1),(1,0,0)]):
            photo.VIEWS[n]=[(0,760,0),eye,1900,n]
            p=photo.photo(n,j!=0)
            x=20+(tile+6)*j; y=120+(tile+8)*k
            page.paste(p,(x,y))
            if not j:dr.text((x+8,y+7),n,font=photo.font(27),fill='#183347')
    page.save(tmp/'ports.png')
