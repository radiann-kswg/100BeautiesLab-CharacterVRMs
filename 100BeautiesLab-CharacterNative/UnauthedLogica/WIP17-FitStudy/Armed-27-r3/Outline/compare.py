"""Reproject actual bind-space triangles to a wide frame. Read-only with respect to VRMs."""
from pathlib import Path
import sys,hashlib,itertools,json
import numpy as np,moderngl
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
native=here.parents[2]
root=native.parents[1]
assets=root/'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica'
sys.path.insert(0,str(here.parents[1]/'Armed-27/Tools'))
from packet import File
from Normal import a,b
ctx=moderngl.create_standalone_context()
w,h,H=1024,512,430
fb=ctx.simple_framebuffer((w,h),components=1);fb.use()
prog=ctx.program(vertex_shader='#version 330\nin vec2 p;void main(){gl_Position=vec4(p,0,1);}',fragment_shader='#version 330\nout vec4 c;void main(){c=vec4(1);}')
def triangles(m):
    return np.vstack([m.get(q['attributes']['POSITION'])[m.get(q['indices']).ravel()] for k in m.doc['meshes'] for q in k['primitives']])
def project(v,camera):
    y=v[:,1];s=H/(camera[:,1].max()-camera[:,1].min())
    masks=[]
    for ax in (0,2):
        c=(camera[:,ax].min()+camera[:,ax].max())*.5
        q=np.column_stack([(v[:,ax]-c)*(s*2/w),(y-camera[:,1].min())*(s*2/h)-.9]).astype('f')
        assert np.max(np.abs(q))<.998
        fb.clear()
        vbo=ctx.buffer(q);vao=ctx.vertex_array(prog,[(vbo,'2f','p')]);vao.render()
        masks.append(np.frombuffer(fb.read(components=1),'u1').reshape(h,w)[::-1]>0)
        vao.release();vbo.release()
    return masks
def score(m,n):
    def iou(a,b):return float((a&b).sum()/(a|b).sum())
    f,d=[iou(u,v) for u,v in zip(m,n)]
    return dict(mean=round((f+d)*.5,4),front=round(f,4),side=round(d,4))
normal=[('11','93'),('112','89'),('189','273'),('27','280'),('07','82'),('225','30'),('124','14'),('LE2','LR1')]
armed=[('189','89'),('LE2','LR1')]
def drawview(canvas,mask,left,top,scale=0.45,extra=None):
    pix=np.full((h,w,3),[245,248,249],np.uint8)
    pix[mask]=[28,44,58]
    if extra is not None:
        pix[extra&~mask]=[194,82,37]
        pix[mask&~extra]=[0,142,135]
    pic=Image.fromarray(pix).resize((round(w*scale),round(h*scale)),Image.Resampling.LANCZOS)
    canvas.paste(pic,(left,top))
def sheet(form,pairs,masks,new,proof,out):
    font=lambda n:ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',n)
    ink='#1c2c3a';teal='#007d77';grey='#505d6d'
    W=2100;bh=642
    im=Image.new('RGB',(W,150+len(pairs)*bh),'#f5f8f9');d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,130),fill=ink)
    d.text((32,13),'7274  /  755IU      '+('通常姿　形状検討用の静止図' if form=='Normal' else '武装姿　VRM 輪郭の試作'),font=font(34),fill='white')
    d.text((32,73),'正面・側面を同じ視点で比較　｜　濃紺は共通部分、青緑は案で増える部分、橙は減る部分　｜　IoU は上と下の機体同士の重なり',font=font(22),fill='#cfdee3')
    for j,(p,q) in enumerate(pairs):
        y=150+j*bh
        d.line((30,y,W-30,y),fill='#9cabb3',width=2)
        for ix,name in enumerate(['現状　 /　 正面','現状　 /　 側面','案　 /　 正面','案　 /　 側面']):
            d.text((310+ix*448,y+14),name,font=font(22),fill=grey if ix<2 else teal)
        for i,n in enumerate((p,q)):
            row=y+52+i*257
            for ax in (0,1):
                drawview(im,masks[n][ax],260+ax*448,row,.434)
                drawview(im,new[n][ax],260+(ax+2)*448,row,.434,masks[n][ax])
            d.text((35,row+45),n,font=font(44),fill=ink)
            d.text((35,row+116),'7274IS' if n.isdigit() else '755IU',font=font(23),fill=grey)
            d.text((270,row+216),proof[n]['idea'],font=font(22),fill=ink)
            d.text((1167,row+216),proof[n]['why'],font=font(21),fill=teal)
        m0=score(masks[p],masks[q]);m1=score(new[p],new[q])
        caption='     /     '.join(t+'   %.3f → %.3f'%(m0[k],m1[k]) for t,k in [('正面','front'),('側面','side'),('平均','mean')])
        d.text((270,y+578),caption,font=font(24),fill=grey)
    im.save(out)
def main(form):
    old={};new={};proof={};pairs=normal if form=='Normal' else armed
    targets={k for p in pairs for k in p}
    oldtable=json.loads((native/'DesignSystem/silhouette/silhouette.json').read_bytes())[form]
    oldvals={tuple(sorted((x['a'],x['b']))):x['mean'] for x in oldtable}
    for path in sorted(assets.glob('*/'+form+'/*/*.vrm')):
        n=path.parent.name[6:];m=File(path)
        v=triangles(m);old[n]=project(v,v)
        entry=dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),clipped512=[int(q[:,:256].sum()+q[:,768:].sum()) for q in old[n]])
        proof[n]=entry
        if n not in targets:continue
        if form=='Normal':
            variant,idea,why=(a if n in {k for p in normal[:4] for k in p} else b).candidate(n,m)
        else:
            trial,=[f for f in (here/('Ports' if n.isdigit() else 'Hosts')).rglob('*.vrm') if path.stem.split('-Armored')[0] in f.name]
            variant=triangles(File(trial));entry['trialHash']=hashlib.sha256(trial.read_bytes()).hexdigest()
            idea,why={'189':('4段のよろい戸','段の端を外縁から読む'),'89':('16口の開放端','縦につながる側枠を見る'),'LE2':('門の角枠','肩まわりに四角い抜けを残す'),'LR1':('分岐の支え','合流点の上の空間を開く')}[n]
        assert len(variant)%3==0 and np.isfinite(variant).all()
        dy=np.array([variant[:,1].min()-v[:,1].min(),variant[:,1].max()-v[:,1].max()])*1000
        assert abs(dy).max()<.005,(n,dy)
        new[n]=project(variant,v)
        entry.update(idea=idea,why=why,dyMm=dy.tolist(),pixelChanges=[int((x^y).sum()) for x,y in zip(old[n],new[n])])
    assert len(old)==27
    stats={}
    for p,q in itertools.combinations(sorted(old),2):
        before=score(old[p],old[q])
        narrow=score(*[[a[:,256:768] for a in old[n]] for n in [p,q]])
        assert abs(narrow['mean']-oldvals[p,q])<.0011,(p,q,narrow,oldvals[p,q])
        stats[p+' / '+q]=dict(current=before,old512=narrow)
        if p in new or q in new:stats[p+' / '+q]['study']=score(new.get(p,old[p]),new.get(q,old[q]))
    print(form,ctx.info['GL_RENDERER'],len(stats),'pairs, 512 clip',[(n,r['clipped512']) for n,r in proof.items() if any(r['clipped512'])])
    print([(p,q,score(old[p],old[q])['mean'],score(new[p],new[q])['mean']) for p,q in pairs])
    for i in range(0,len(pairs),4):sheet(form,pairs[i:i+4],old,new,proof,here/(form+str(i//4+1)+'.png'))
    (here/(form+'.json')).write_text(json.dumps(dict(renderer=ctx.info['GL_RENDERER'],resolution=[w,h],heightPx=H,units=proof,pairs=stats),ensure_ascii=False,indent=1)+'\n',encoding='utf8',newline='\n')
if __name__=='__main__':
    for form in sys.argv[1:] or ['Normal','Armed']:main(form)
