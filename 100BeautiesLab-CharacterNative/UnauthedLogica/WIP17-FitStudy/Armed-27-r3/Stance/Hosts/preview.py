"""In-memory static pose and silhouette renderer."""
from render import *


def font(px):
    return ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',px)


def sheet(n,w=642):
    h=round(w*.80)
    margin=24
    gap=10
    pad=69
    ink='#14283d'
    accent='#8a2e32'
    W=w*3+margin*2+gap*2
    H=135+3*(h+pad)
    pages=[]
    for mono in range(2):
        page=Image.new('RGB',(W,H),'#fbfcfd')
        d=ImageDraw.Draw(page)
        d.text((margin,17),tag(n)+'    /    武装姿の構え',ink,font(34))
        d.text((W-margin,36),'形の比較　／　初期姿勢' if mono else '色と装甲　／　初期姿勢',accent,font(22),anchor='rm')
        for j,s in enumerate(('正面','側面','斜め前')):
            d.text((margin+j*(w+gap)+w//2,101),s,ink,font(21),anchor='mm')
        pages.append(page)
    records=[]
    for i,k in enumerate(('R3','A','B')):
        m=Studies(n,k)
        v=np.concatenate(m.tri)
        bounds=np.array([v[:,:3].min(0),v[:,:3].max(0)])
        row=dict(variant=k,source=digest(m.path),triangles=len(v)//3,materials=len(m.rgb),boundsMM=bounds.round(2).tolist())
        print(n,k,len(v)//3,row['boundsMM'],flush=True)
        records.append(row)
        assert len(v)//3<=250000
        assert abs(bounds[1,1]-1510)<.1 and abs(bounds[0,1])<.1
        images=render(v,[(0,0,1),(1,0,0),(.64,.40,1)],w,h,2550)
        for mono,page in enumerate(pages):
            d=ImageDraw.Draw(page)
            phr=('配置版','体躯を維持','体躯も変える案')[i]
            labels=('既存の門と刃','角を落とした肩と重ね膝','前へ張り出す門柱と広い足幅') if n=='LE2' else ('既存の分岐と逆膝','二股の肩から逆膝へ','後ろに開く肩と引いた逆膝')
            yy=114+i*(h+pad)
            d.text((margin,yy+9),k,accent,font(30))
            d.text((margin+78,yy+13),phr+'　／　'+labels[i],ink,font(22))
            for j in range(3):
                page.paste(images[j*2+mono],(margin+j*(w+gap),yy+54))
    for page,key in zip(pages,('color','silhouette')):
        page.save(here/(n+'-'+key+'.png'))
        page.resize((1000,round(1000*H/W)),Image.Resampling.LANCZOS).save(scratch/(n+'-'+key+'.png'))
    return records


if __name__=='__main__':
    table={unit:sheet(unit) for unit in ('LE2','LR1')}
    (here/'dimensions.json').write_text(json.dumps(table,indent=2)+'\n',encoding='utf8',newline='\n')
