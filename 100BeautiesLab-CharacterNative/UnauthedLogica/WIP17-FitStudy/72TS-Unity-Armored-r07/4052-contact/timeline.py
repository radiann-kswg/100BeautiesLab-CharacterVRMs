"""Plot the measured support handover on the 25 s clock, magnifying the middle second."""
from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
from io import BytesIO
import json

def chart(results):
    old,new=[r['contact'] for r in results]
    canvas=Image.new('RGB',(1700,760),'#f3f6f9')
    pen=ImageDraw.Draw(canvas)
    ink='#11263b'
    def text(x,y,s,size=26,color=ink,anchor='lm',bold=False):
        font=ImageFont.truetype('C:/Windows/Fonts/meiryo'+('b' if bold else '')+'.ttc',size)
        pen.text((x,y),s,font=font,fill=color,anchor=anchor)
    text(58,60,'72TS4052   武装 H   /   展開時の接地',40,bold=True)
    text(1640,60,'Unity Play Mode     24 fps ＋ キー時刻',24,anchor='rm')
    text(58,128,'色の帯は各部が台面に接する期間。中央の接地板は表示区間を通して接触。',27)
    def px(t):return round(310+1300*(t-12))
    def bar(y,spans,color):
        pen.rounded_rectangle((310,y-17,1610,y+17),4,fill='#d9e1e8')
        for a,b in spans:
            if a>=13 or b<=12:continue
            pen.rectangle((px(max(12,a)),y-17,px(min(13,b)),y+17),fill=color)
    for j in range(11):
        x=px(12+j/10)
        pen.line((x,218,x,527),fill='#abbac6',width=1)
        text(x,192,f'{12+j/10:.1f}',22,anchor='mm')
    text(60,192,'再生時刻（秒）',22)
    for i,(label,spans,col) in enumerate([('補助足 4本',new['feet'],'#355891'),
                   ('旧版 r07  4輪',old['wheels'],'#16806a'),('修正版 r08  4輪',new['wheels'],'#16806a'),
                   ('4輪と補助足',new['overlap'],'#bc691f')]):
        y=251+82*i
        text(58,y,label,25,bold=True)
        bar(y,spans,col)
    mid=old['central_mm'][:4]
    text(960,333,f'旧版は4輪とも浮きあり    12.5秒で約 {sum(mid)/4:.3f} mm',23,anchor='mm')
    a,b=new['wheels'][0]
    text(960,415,f'{a:.5f} 〜 {b:.5f} 秒   /   約 {(b-a)*1000:.1f} ms',23,'white','mm',True)
    for a,b in new['overlap']:
        x=px((a+b)/2)
        pen.line((x,520,x,548),fill='#94501b',width=2)
        text(x,575,f'{(b-a)*1000:.2f} ms',24,'#94501b','mm',True)
    pen.line((58,621,1642,621),fill='#bcc6d2',width=2)
    text(58,663,'接触の判定幅は台面から ±0.001 mm。帯の右端は接触を終える最初のキー時刻。',24)
    text(58,709,'測定対象は頂点と台面の位置関係。荷重や車輪への力の分配は未検証。',23)
    out=BytesIO()
    canvas.save(out,format='PNG')
    return out.getvalue()

if __name__=='__main__':
    root=Path(__file__).resolve().parent
    png=chart(json.loads((root/'results.json').read_bytes()))
    with (root/'contact.png').open('xb') as stream:stream.write(png)

