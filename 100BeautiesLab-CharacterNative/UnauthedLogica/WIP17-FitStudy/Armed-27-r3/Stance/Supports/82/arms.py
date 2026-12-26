"""Both hands at the same scale and camera. No export, no edits to the selected A."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from studio import *

def render():
    cfg,arr=setup('82')
    hybrid=Study('82')
    cfg['build'](hybrid,'mix')
    hybrid.rebuild()
    arr.append(hybrid)
    frames=[(1,'待機'),(33,'右の継手が上昇'),(69,'左の一体刃を振り下ろす')]
    titles=['基準　採用済みの A','案 1　短い上下の受けと小さな鍔','案 2　上下に分かれる後ろの支えと大きな鍔','折衷　案 1 に右の後方の二股だけを足す']
    s=arr[0]
    motion=poses(s.m,next(c for c in s.m.doc['animations'] if c['name']==s.action))
    angle=(-45,20)
    bb=[]
    for obj in arr:
        for f,_ in frames:
            buf,p=obj.project(motion[f-1],angle)
            bb.extend([p.min(0),p.max(0)])
            buf.release()
    lo,hi=np.min(bb,0),np.max(bb,0)
    size=(730,596)
    center=(hi+lo)*.5
    scale=np.max((hi-lo)[:2]/size)*1.07
    spans=np.array(size)*scale
    report=dict(angle=angle,frames=frames,source=s.info['sha256'],gpu=ctx.info['GL_RENDERER'],
        mmPerPixel=scale*1000,rows=[dict(title=t,triangles=o.info['triangles'],added=len(o.extras)) for t,o in zip(titles,arr)])
    for silhouette in [False,True]:
        width,height=2240,2734
        page=Image.new('RGB',(width,height),'#f9fbfc')
        d=ImageDraw.Draw(page)
        d.text((25,16),'7274IS82    ／    右の継手と左の一体刃','#16344a',font(35))
        d.text((width-25,38),'横 −45°    上 20°    ／    同じ位置と縮尺','#036c70',font(24),anchor='rm')
        for i,(f,label) in enumerate(frames):
            d.text((385+i*740,92),'F%d    %s'%(f,label),'#16344a',font(25),anchor='mm')
        for row,obj in enumerate(arr):
            y=121+row*651
            d.text((25,y),titles[row],'#036c70',font(25))
            for col,(f,_) in enumerate(frames):
                buf,p=obj.project(motion[f-1],angle)
                if silhouette:pic=mask(obj,buf,size,center,spans)
                else:pic,_=obj.draw(f,buf,p,size,center,spans)
                page.paste(pic,(15+col*740,y+42))
        page.save(root/'82'/('82-arms-mask.png' if silhouette else '82-arms.png'))
    (root/'82/arms.json').write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    for obj in arr:
        for buf in (obj.skin,obj.raw,obj.ib):buf.release()
if __name__=='__main__':render()
