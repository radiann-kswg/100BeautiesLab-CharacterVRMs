"""Inspect the two opposite F20 displacements directly against the fixed reference."""
from pathlib import Path
import sys
import json
import numpy as np
sys.dont_write_bytecode=True
dest=Path(__file__).resolve().parent
sys.path.insert(0,str(dest.parent))
from studio import ctx,setup,poses,Image,ImageDraw,font


def run():
    cfg,studies=setup('124')
    m=studies[0].m
    anim=poses(m,next(a for a in m.doc['animations'] if a['name']=='ArmsCycle'))
    panel=(920,304)
    scale=2.
    center=np.array([0,.730,0])
    page=Image.new('RGB',(1904,1214),'#FAFCFD')
    title='#102D40'
    accent='#11686F'
    draw=ImageDraw.Draw(page)
    draw.text((28,18),'7274IS124     ／     振り幅と固定側の開口',title,font(30))
    draw.text((1875,24),'正面の拡大　　2 mm/px　　短い線は F1 の刃先の高さ',accent,font(22),anchor='rt')
    for x,label in [(484,'F1　　開始位置'),(1420,'F20　　左右の振りが逆になる位置')]:
        draw.text((x,78),label,title,font(23),anchor='mt')
    records={}
    for row,(key,s) in enumerate(zip(('base','A','B'),studies)):
        travel={}
        for bone in ('rightKnife','leftKnife'):
            v=np.vstack([q[t.ravel()] for _,b,_,q,_,t in s.groups() if b==bone])
            tip=np.unique(v[np.isclose(v[:,2],v[:,2].max())],axis=0).mean(0)
            matrices=anim[:,s.bones.index(bone)]
            path=matrices[:,:3,:3]@tip+matrices[:,:3,3]*1000
            dy=path[:,1]-path[0,1]
            travel[bone]=dict(tipMm=tip.round(3).tolist(),deltaY20mm=round(float(dy[19]),3),
                              strokeMm=round(float(np.ptp(dy)),3))
        records[key]=travel
        d1,d2=[v['deltaY20mm'] for v in travel.values()]
        assert d1<0<d2
        y=118+row*362
        label=('配置版','A　固定受け','B　後退肩')[row]
        draw.text((25,y),label,accent,font(23))
        draw.text((960,y),f'画面左  {d1:+.1f} mm　　画面右  {d2:+.1f} mm',accent,font(23))
        for col,frame in enumerate((1,20)):
            buf,v=s.project(anim[frame-1],(0,0))
            pic,_=s.draw(frame,buf,v,panel,center,np.array(panel)*scale/1000)
            x=24+col*936
            page.paste(pic,(x,y+39))
            for sign,b in ((-1,'rightKnife'),(1,'leftKnife')):
                tip=travel[b]['tipMm']
                h=round(y+39+panel[1]*.5+(730-tip[1])/scale)
                start=round(x+panel[0]*.5+sign*max(354,abs(tip[0])/scale+16))
                draw.line((start,h,start+sign*18,h),accent,3)
        for buf in (s.skin,s.raw,s.ib):
            buf.release()
    page.save(dest/'124-tips.png')
    (dest/'tips.json').write_text(json.dumps(dict(gpu=ctx.info['GL_RENDERER'],clip='ArmsCycle',
        description='Mean of unique vertices at maximum rest Z of each knife. Millimetres.',
        variants=records),indent=2)+'\n',encoding='utf8')
    print(records)


if __name__=='__main__':
    run()
