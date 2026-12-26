"""Read the two installed VRMs and the CoreRoll trials. Write only overview.png."""
import os, sys, json
from pathlib import Path
from functools import lru_cache
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS'):
    os.environ[key]='1'
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'PairReview'))
from pairs import Capture, poses, basis, ctx, repo, digest, np, Image, ImageDraw, ImageFont

def read(name):
    return json.loads((here/name).read_bytes())

metrics=read('metrics.json')
units=('181','381')
variants=('base','A','B')
colors=('#435a70','#b65123','#00786f')
paper='#f9faf8'
ink='#122d3e'
dim='#445e6f'
rule='#c8d3d9'
photo='#e8eef2'
W,H=2400,1790
canvas=Image.new('RGB',(W,H),paper)
d=ImageDraw.Draw(canvas)
@lru_cache(None)
def font(size,style):
    file={'ja':'meiryo.ttc','bold':'meiryob.ttc','num':'segoeuib.ttf','code':'consolab.ttf'}[style]
    return ImageFont.truetype(str(Path('C:/Windows/Fonts')/file),size)
def label(x,y,value,size=25,col=ink,style='ja',align='lm'):
    ft=font(size,style)
    bbox=d.textbbox((x,y),value,font=ft,anchor=align)
    assert bbox[0]>=0 and bbox[2]<W and bbox[1]>=0 and bbox[3]<H, value
    d.text((x,y),value,font=ft,fill=col,anchor=align)
def line(x,y,u,v,col=rule,w=2):
    d.line((x,y,u,v),fill=col,width=w)
def dot(x,y,r,col):
    d.ellipse((x-r,y-r,x+r,y+r),fill=col)

def shot(capture,t,f,angles,size,span,center=None):
    buf,xyz=capture.project(t[f-1],angles)
    pivot=(xyz.min(0)+xyz.max(0))/2 if center is None else basis(*angles)@np.array(center)/1000
    extent=np.array(size)*span/size[0]/1000
    assert (np.abs(xyz[:,:2]-pivot[:2])<extent/2).all()
    return capture.draw(f,buf,xyz,size,pivot,extent)[0]

# The angle is that of the contact normal in the body frame, from -Y toward +X.
theta=np.deg2rad(np.arange(720)/2)
directions=np.stack((np.sin(theta),-np.cos(theta)))
def trace(doc,k):
    pts=doc['base']+([] if k=='base' else doc[k])
    a=np.array([v[3:5] for v in pts])
    h=a@directions
    return h.max(axis=0),[pts[j][0] for j in h.argmax(axis=0)]

def check(n):
    m=metrics[n]
    assert all(digest(here/k)==v for k,v in m['files'].items())
    doc=read(n+'.json')
    end=read(n+'-F88.json')
    assert digest(repo/m['source'])==doc['source']['sha256']==m['sha256']==end['sourceSHA256']
    assert end['frame']==88 and len(end['angles_deg'])==38
    for k in 'AB':
        assert end[k]['parked']['outside_silhouette']==0
        first,last=m[k]['F88_keel']
        assert first['keel_y_retract_mm']==10 and first['hits']
        assert last['keel_y_retract_mm']==34 and not last['hits'] and not last['outside']
    for k in variants:
        assert m[k]['variation_mm']==metrics['181'][k]['variation_mm']
        assert m[k]['sweep720']==metrics['181'][k]['sweep720']
    return doc

def render():
    docs={n:check(n) for n in units}
    base=docs['181']
    curves,parts=zip(*(trace(base,k) for k in variants))
    for k,v in zip(variants,curves):
        assert np.allclose(v,trace(docs['381'],k)[0],atol=.0001,rtol=0)
    for k in 'AB':
        assert np.allclose(np.array([v[2:] for v in docs['381'][k]]),
                           np.array([v[2:] for v in base[k]]))
    origins=[64,830,1596]
    panel=740
    stamps=['現行の通常機','A　片側に一列','B　前後に二列']
    caption=['','中央から前へ張り出し、車輪の灯を避ける','中央を空け、前後に対称の縁を置く']
    line(64,38,169,38,colors[2],8)
    label(192,38,'7274IS181   /   7274IS381     +     CORE MODE',26,colors[2],'code')
    label(64,111,'コアが転がるとき、床を受ける縁',54,ink,'bold')
    label(2336,60,'横転がりの比較　｜　通常機 2 体',30,ink,'bold','rm')
    label(2336,119,'仮の頂点を重ねた未採用案。原本は未変更。',25,dim,'ja','rm')
    for i,(x,k,col) in enumerate(zip(origins,variants,colors)):
        line(x,180,x+panel,180,col,6)
        label(x,224,stamps[i],34,col,'bold')
        label(x,275,caption[i],24,dim)
        d.rectangle((x,310,x+panel-1,870),fill=photo)
    label(310,275,'F88　通常姿',24,dim,'ja','mm')
    label(634,275,'F1　収納姿',24,dim,'ja','mm')
    # Base photos and explanatory overlays. A and B use the same F1 pose and scale.
    angle=(40,15)
    size=(740,560)
    span=495
    for j,n in enumerate(units):
        c=Capture(repo/metrics[n]['source'],False)
        t=poses(c.m,c.m.doc['animations'][0])
        dx=origins[0]
        y=310+j*280
        canvas.paste(shot(c,t,88,(26,12),(303,278),715),(dx+95,y))
        canvas.paste(shot(c,t,1,(28,29),(295,278),432),(dx+423,y))
        label(dx+19,y+138,n,34,ink,'num')
        if j==0:
            core=shot(c,t,1,angle,size,span,base['center_mm'])
        for b in [c.raw,c.ib,c.skin]:
            b.release()
    line(78,590,790,590,'#c6d4db')
    for x,k,col in zip(origins[1:],'AB',colors[1:]):
        canvas.paste(core,(x,310))
        v=np.array([r[3:] for r in base[k]])@basis(*angle).T
        for u,w,z in sorted(v,key=lambda p:p[2]):
            sx=x+size[0]/2+u*size[0]/span
            sy=310+size[1]/2-w*size[0]/span
            dot(sx,sy,4.8,paper)
            dot(sx,sy,3.3,col)
        label(x+17,336,'181   /   F1',21,dim,'code')
        label(x+panel-18,844,'仮の頂点  '+str(len(v)),21,col,'bold','rm')
    for x,k,col in zip(origins,variants,colors):
        m=metrics['181'][k]
        label(x+3,928,'支持高の変動幅',26,dim,'bold')
        label(x+panel-72,927,f"{m['variation_mm']:.3f}",58,col,'num','rm')
        label(x+panel-3,939,'mm',25,col,'num','rm')
        low,high=m['range_mm']
        label(x+3,994,f'最小 {low:.2f}　／　最大 {high:.2f} mm',24,ink)
        s=m['sweep720'][0]
        label(x+3,1040,f"灯の接地  {s['lamp_leads']} 方向　　前後の支持  {s['paired_within_0.1mm']} 方向",23,dim)
    line(64,1090,2336,1090)
    label(64,1142,'一周の支持高と接地する部位',34,ink,'bold')
    for x,col,title in zip((654,815,962),colors,('現行','A 案','B 案')):
        line(x,1142,x+48,1142,col,6)
        label(x+63,1142,title,24,col,'bold')
    label(2336,1142,'傾き 0°　／　床から設計中心までの高さ　／　0.5° 刻みで 720 方向',24,dim,'ja','rm')
    x0,x1=242,2336
    charttop=1215
    def px(i):return x0+(x1-x0)*i/720
    def py(v):return charttop+20*(175-v)
    for h in [165,170,175]:
        label(x0-24,py(h),f'{h} mm',22,dim,'num','rm')
        line(x0,py(h),x1,py(h))
    for i,name in [(0,'0°'),(180,'90°'),(360,'180°'),(540,'270°'),(720,'360°')]:
        line(px(i),charttop,px(i),1420,rule,1)
        label(px(i),1451,name,22,dim,'num','mm')
    for col,series in zip(colors,curves):
        d.line([(px(i),py(v)) for i,v in enumerate(np.r_[series,series[0]])],fill=col,width=5,joint='curve')
    # Group the sampled contact owners according to the actual vertex names.
    def group(name):
        return next(title for key,title in [('pelvis','腰'),('tyre','輪'),('wheel cap','車輪カバー'),
            ('hub rim','軸縁'),('helmet','兜')] if key in name)
    label(x0-24,1513,'A・B 共通',24,ink,'bold','rm')
    runs=[group(name) for name in parts[2]]
    def sequence(names):
        return [s for i,s in enumerate(names) if not i or s!=names[i-1]]
    assert sequence([group(name) for name in parts[1]])==sequence(runs)
    palette={'腰':'#d3e4eb','輪':'#e8dbbf','車輪カバー':'#c6e3dd','軸縁':'#a2cfc9','兜':'#c6d9e9'}
    lo=0
    for i in range(1,721):
        if i<720 and runs[i]==runs[lo]:continue
        word=runs[lo]
        l,r=px(lo),px(i)
        d.rectangle((l+1,1487,r-1,1540),fill=palette[word])
        label((l+r)/2,1513,word,21,ink,'bold','mm')
        lo=i
    label(64,1584,'輪はタイヤ、軸縁は車輪中央の縁。境界は B 案の位置。前後の支持は、前後両方の点が床から 0.1 mm 以内にある方向の数。',23,dim)
    line(64,1628,2336,1628)
    label(64,1679,'展開時の課題',27,colors[1],'bold')
    label(300,1679,'腰の縁を 10 mm 引くと F88 でも接続口と交差。B 案で 34 mm 引くと F88 は通るが、途中の F6〜14 で接触。',25,ink)
    label(64,1737,'検討の範囲',27,colors[2],'bold')
    label(300,1737,'退避点は 38 方向で輪郭内。B 案も 1° 傾くと前後同時の支持は 0 方向。板厚、途中の干渉、重心移動と自走は未確認。',25,ink)
    canvas.save(here/'overview.png')
    print(ctx.info['GL_RENDERER'],canvas.size)
if __name__=='__main__':
    render()
