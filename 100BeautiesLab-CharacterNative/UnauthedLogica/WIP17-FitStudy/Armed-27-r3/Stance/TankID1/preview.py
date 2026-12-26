"""Same VRM and camera as DeckID1, B deck retained on the tracked chassis."""
from tracks import *
import draw
sys.path.insert(0,str(out.parent/'DeckID1'))
import check
from draw import geometry,shot,Image,ImageDraw,font,ctx,json,sha,lights,clips
draw.model=check.model=model
draw.here=out
ink='#152f41';teal='#0c6667';paper='#f7fafc'
def views():
    for mode in ('color','mask'):
        page=Image.new('RGB',(2520,1440),paper)
        d=ImageDraw.Draw(page)
        d.text((25,18),'755IU.ID1　／　武装姿　　左右の独立履帯',ink,font(40))
        d.text((2480,40),('色と面' if mode=='color' else '輪郭')+'　 ／　F1　　全高 1,510 mm',teal,font(28),anchor='rm')
        for k,label in enumerate(['正面','側面','斜め前']):
            d.text((430+824*k,105),label,ink,font(26),anchor='mm')
        for row,pick in enumerate(('B','Track')):
            v,t=geometry(pick,1)
            y=119+row*637
            d.text((25,y+13),['B　　四脚の比較元','B　　甲板を維持し、片側の前後を一本の履帯で接続'][row],teal,font(31))
            for i,(az,el) in enumerate([(0,0),(90,0),(36,17)]):
                page.paste(shot(v,t,az,el,mode),(25+824*i,y+73))
        page.save(out/('ID1-'+mode+'.png'))
def diagram():
    v,t=geometry('Track',187)
    page=Image.new('RGB',(1760,1360),paper)
    d=ImageDraw.Draw(page)
    d.text((42,24),'755IU.ID1　　履帯と張り出し',ink,font(37))
    d.text((1706,46),'F187   ／   2 起立',teal,font(26),anchor='rm')
    image=shot(v,t,90,0,'color')
    page.paste(image.resize((1628,1064),Image.Resampling.LANCZOS),(66,0+82))
    hw=np.vstack([q[3] for q in hardware()])
    z=hw[hw[:,1]<.05,2]
    def x(z):return round(880+(120-z)*1628/3650)
    def dimension(a,b,y,s):
        l=x(a);r=x(b)
        d.line((l,y,r,y),teal,3)
        for k in [l,r]:d.line((k,y-16,k,y+16),teal,3)
        d.text(((l+r)//2,y+44),s,ink,font(23),anchor='mm')
    f,r=hw[:,2].max(),hw[:,2].min()
    # Use the belt, not fixed guards, to measure the two overhangs.
    band=np.vstack([q[3] for q in hardware() if q[0].endswith(('Band','Tread'))])
    f,r=band[:,2].max(),band[:,2].min()
    a,b=v[:,2].max(),v[:,2].min()
    dimension(a,b,151,'全長  %.0f mm'%(a-b))
    dimension(a,f,1033,'前 %.0f'%(a-f))
    dimension(r,b,1033,'後 %.0f'%(r-b))
    dimension(f,r,1033,'履帯外形  %.0f mm'%(f-r))
    dimension(z.max(),z.min(),1140,'接地端間  %.0f mm'%np.ptp(z))
    d.text((80,1255),'左右各 72 枚の踏板。前後の固定軸に橙の印を置き、四つの入力を示す。',ink,font(29))
    page.save(out/'ID1-side.png')
    return dict(bandMM=float(f-r),contactMM=float(np.ptp(z)),noseMM=float(a-f),rearMM=float(r-b))
if __name__=='__main__':
    views()
    info=diagram()
    station=Image.new('RGB',(2442,1290),paper)
    d=ImageDraw.Draw(station)
    d.text((22,22),'755IU.ID1　　起立と先行点灯',ink,font(37))
    for k,(frame,az,el,label) in enumerate([(8,15,20,'3 点灯'),(19,15,20,'3 起立'),(187,15,20,'2 起立'),(187,90,0,'2 側面'),(1,142,18,'背面扉'),(480,36,17,'9 起立・開始姿勢へ')]):
        x=k%3*814;y=86+k//3*600
        station.paste(shot(*geometry('Track',frame),az,el,'color'),(x,y+53))
        d.text((x+20,y+8),'F%d　　%s'%(frame,label),teal,font(25))
    station.save(out/'ID1-stations.png')
    v,t=geometry('Track',1)
    assert len(t)<=250000 and abs(v[:,1].min())<.05 and abs(v[:,1].max()-1510)<.05
    report=dict(source=sha,triangles=len(t),gpu=ctx.info['GL_RENDERER'],pitchMM=pitch,
                **info,clearance=check.motion('Track'),peaks=check.exposure('Track'),timing=check.timing())
    print(report['triangles'],info,report['clearance'],report['peaks']['15_20_opaque'])
    (out/'check.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
