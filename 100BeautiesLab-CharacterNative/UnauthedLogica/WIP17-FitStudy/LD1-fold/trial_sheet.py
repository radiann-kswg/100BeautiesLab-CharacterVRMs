"""Studio camera. Render only the actual exported trial VRM in OpenGL."""
import measure as test
from sequence import ctx,program,fb,flat,ink,teal,cool,coral,unit,mat4,camera,ImageDraw,ImageFont,Image,font,np,json,here
s=test.s
canvas=640
def load():
    items=[]
    for name,v,n,idx,mat in s.parts():
        col=np.array(s.m.doc['materials'][mat]['pbrMetallicRoughness']['baseColorFactor'][:3])**.455
        buf=ctx.buffer(np.c_[v,n].astype('f'))
        vao=ctx.vertex_array(program,[(buf,'3f 3f','p','n')],ctx.buffer(idx.astype('u4')))
        items.append((name,vao,col))
    return items
def sheet(mode,items):
    twin=mode=='ToTwin'
    p=s.pose(mode)
    compact='BridgeL5' not in p
    frames=[1,36,52,67,83,111,120,145] if compact else [1,36,51,69,89,111,120,145]
    W,H=2740,1840
    page=Image.new('RGB',(W,H),'white')
    g=ImageDraw.Draw(page)
    view=mat4(camera([-.63,.42,.83]),np.array([0,.69,.04]),2.03)
    program['view'].write(view.T.astype('f').tobytes())
    def label(x,y,string,size,c=ink,b=True):
        g.text((x,y),string,font=font(size,b),fill=c,anchor='lt')
    label(54,37,'755IU    /    ЛД1     •     VRM   1.0       /      '+('TWIN     2 × 800 mm' if twin else 'SINGLE     1100 mm'),28,teal)
    label(52,95,('両腕を寄せ、橋を畳んでから開く' if compact else '両手の位置で分ける') if twin else '中央をつないだまま持ち上げる',47)
    label(1340,48,'腰帯の橋',29,'#b7590f')
    label(1610,48,'折り畳みリンク',29,teal)
    label(1960,48,'コアと受け台',29,cool)
    label(2350,48,'24 fps    /    WIP',28)
    label(1340,110,'実機VRMの関節を色分け。緑の短線は蝶番の軸、橙の丸は中央の継手。',25,ink,False)
    stages=['装甲を保持','コアを受け渡す','コアを125 mm上げる','接地したまま寄せる','腰帯の橋を開く','握りを左右にそろえる' if twin else '握りを中央にそろえる','両手の保持を待つ' if twin else '右手の保持を待つ','左右へ畳み戻す' if twin else '中央の固定を保つ']
    if compact:
        stages[2]='受け台が125 mm上昇'
        stages[5]='左右290 mmで受け取る' if twin else '右の握りと位置を合わせる'
        stages[7]='橋を畳み、両腕を開く' if twin else '中央を固定して持ち上げる'
    for i,F in enumerate(frames):
        x=52+665*(i%4);y=195+750*(i//4);f=F-1
        fb.use();fb.clear(239/255,243/255,247/255,1.)
        for key,vao,col in items:
            color=col*.90+[.048,.063,.081]
            if key.startswith('Bridge'):color=[1,.48,.09]
            if key.startswith('Fold'):color=[.05,.82,.66]
            if key in ('Core','BaseRail','SlideA','SlideB','Tray'):color=col*.41+[.155,.25,.49]
            program['model'].write(p[key][f].T.astype('f').tobytes())
            program['rgb'].value=tuple(color)
            vao.render()
        ctx.copy_framebuffer(flat,fb)
        panel=Image.frombytes('RGB',flat.size,flat.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        dr=ImageDraw.Draw(panel)
        def pt(v):
            a,b=(view@np.r_[v,1])[:2]
            return round(canvas*(1+a)),round(canvas*(1-b))
        def segment(a,b,color,w):
            points=[pt(a),pt(b)]
            dr.line(points,fill='white',width=w+4);dr.line(points,fill=color,width=w)
        for k in p:
            if k.startswith('Fold') and k.endswith('_1'):
                t=p[k][f];v=t[:3,3];n=t[:3,0]*.031
                segment(v-n,v+n,teal,5)
            if k.startswith('Bridge'):
                v=p[k][f,:3,3];w=v+.129*p[k][f,:3,2]
                segment(v,w,'#c86718',6)
                if k[-1]==str(sum(n.startswith(k[:-1]) for n in p)-1):
                    a,b=pt(w)
                    dr.ellipse((a-13,b-13,a+13,b+13),fill='#b9540d',outline='white',width=4)
        page.paste(panel.resize((canvas,canvas),Image.Resampling.LANCZOS),(x,y))
        label(x+16,y+16,'%02d'%(i+1),30)
        label(x+505,y+19,'F%03d'%F,26,teal)
        label(x+8,y+665,stages[i],29)
    g.line((54,1690,2687,1690),fill='#cad6e2',width=2)
    label(54,1726,'立体試作',27,coral)
    label(252,1726,'受け側は省略。固定成功を仮定して再生。握りは床上462 mmから860 mmへ。リンクと外装の干渉は調整中。',26,ink,False)
    label(54,1783,'WIP17    /    LD1     ·     '+mode+'     /    145 FRAMES     ·     ORTHOGRAPHIC     /     2.03 m',19,teal)
    page.save(here/(mode+('-Four.png' if 'BridgeL5' not in p else '-Trial.png')),compress_level=4)
if __name__=='__main__':
    items=load()
    for name in ['ToGatling','ToTwin']:sheet(name,items)
