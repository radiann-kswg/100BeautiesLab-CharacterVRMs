"""Isolate the real belt and hinge meshes. Draw their measured 1/64-frame contacts."""
import sys,json
from pathlib import Path
import numpy as np
from trial import src,target,digest,here
sys.path.insert(0,str(here.parents[1]/'Armed-27-r3/Stance/PairReview'))
from pairs import basis,Capture,Image,ImageDraw,ImageFont,poses,ctx
paper='#fafcfd';ink='#18384b';teal='#006b68';warning='#ba4c23'
page=Image.new('RGB',(1840,1330),paper)
d=ImageDraw.Draw(page)
record=json.loads((here/'subframes.json').read_bytes())

def text(x,y,t,size,color=ink,a='lt'):
    d.text((x,y),t,color,ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',size),anchor=a)

def parts(cap,allowed):
    base=0;idx=[]
    m=cap.m
    for mesh in m.doc['meshes']:
        for p in mesh['primitives']:
            j=m.get(p['attributes']['JOINTS_0'])[:,0]
            if m.nodes[m.joints[j[0]]]['name'] in allowed:
                idx.append(m.get(p['indices']).ravel()+base)
            base+=len(j)
    cap.ib.release()
    cap.ib=ctx.buffer(np.concatenate(idx).astype('u4'))
    cap.trans=None

def shot(cap,matrix,angle,size,center,span):
    buf,v=cap.project(matrix,angle)
    return cap.draw(1,buf,v,size,basis(*angle)@np.array(center)*.001,
                    np.array(size)/size[0]*span*.001)[0]

text(32,26,'755IU.LD1　／　左の蝶番と腰帯',38)
text(1806,41,'二丁への変形　　腕と帯だけを表示　　VRM 読み戻し',24,teal,'rt')
for col,(p,title) in enumerate([(src,'基準　直線の腕'),(target,'試作　中ほどを 10 mm 逃がす')]):
    c=Capture(p,False);m=c.m
    assert digest(p)==record[['before','trial'][col]]['sha256']
    origin=30+col*900
    text(origin,101,title,28,teal)
    parts(c,{'FoldL0_0'})
    page.paste(shot(c,np.tile(np.eye(4),(len(m.joints),1,1)),(-90,0),(880,144),
                    (0,4,129.3),289),(origin,149))
    parts(c,{'BeltL','FoldL0_0'})
    mat=poses(m,next(t for t in m.doc['animations'] if t['name']=='ToTwin'))
    local=np.linalg.inv(mat[:,m.joints.index(m.lut['BeltL'])])[:,None]@mat
    for k,f in enumerate([88,89,90]):
        text(origin+145+295*k,326,'F'+str(f),23,ink,'mm')
        image=shot(c,local[f-1],(17,6),(289,402),(62,596,87),228)
        page.paste(image,(origin+295*k,350))
    for b in (c.ib,c.skin,c.raw):b.release()
text(32,795,'面が交差した時刻　／　1 コマを 64 分割して計測',29)
text(1806,803,'橙は交差を検出した標本',22,warning,'rt')
for row,(clip,label,lo,hi) in enumerate([('ToTwin','二丁',88,90),('ToGatling','単砲',78,79)]):
    y=875+195*row
    text(33,y+53,label,26)
    for i,stage in enumerate(['before','trial']):
        a=record[stage][clip]['hits']
        assert all(lo<=v<=hi for v in a)
        text(133,y+32+i*52,['基準','試作'][i],21)
        for j in range((hi-lo)*64+1):
            x=222+1500*j/((hi-lo)*64+1)
            right=222+1500*(j+1)/((hi-lo)*64+1)
            d.rectangle((x,y+28+i*52,right,y+65+i*52),fill=warning if (lo+j/64) in a else '#e0e9ee')
        text(1804,y+49+52*i,str(len(a)),24,warning if a else teal,'rm')
    for t in range(lo,hi+1):
        text(229+1486*(t-lo)/(hi-lo),y+2,'F'+str(t),19,ink,'mm')
text(32,1273,'左の蝶番 1 節と腰帯の比較。ほかの部位では二丁 1 組、単砲 9 組の交差が保存コマに残る。',23)
page.save(here/'left-guide.png')
print(ctx.info['GL_RENDERER'])
