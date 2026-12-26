from forms import *
import render as r
from PIL import Image,ImageDraw,ImageFont
fast='--draft' in sys.argv
dest=tmp if fast else here
tmp.mkdir(parents=True,exist_ok=True)
eyes=[(0,0,1),(1,0,0),(.645,.265,1)]
zoom=2490
def still_visibility(f,b,vao):
    # Count the actual triangle budget for this static preview, without
    # touching core or tray. No visibility decisions transfer to a rig.
    seen=np.zeros(f.raw+1,bool)
    for e in eyes:
        r.image(vao,e,zoom,seen)
    for y in (-1,0,1):
        for t in np.arange(8)*pi/4:
            r.image(vao,(cos(t),y,sin(t)),3050,seen)
    for y in (-1,1):
        r.image(vao,(0,y,.0001),3050,seen)
    hidden=np.flatnonzero(f.hide&~seen[1:])
    trim=max(f.raw-249850,0)
    assert len(hidden)>=trim,(len(hidden),trim)
    faces=f.data.reshape(-1,3,9)
    a,c,d=faces[hidden,:,:3].transpose(1,0,2)
    rank=np.argsort(np.linalg.norm(np.cross(c-a,d-a),axis=1))[::-1]
    keep=np.ones(f.raw,bool)
    keep[hidden[rank[:trim]]]=False
    vao.release();b.release()
    return (*r.buffer(faces[keep].reshape(-1,9)),trim,len(hidden))
def compose(n,sz=540):
    r.setup(800 if fast else 1350)
    rows=[];stats={}
    for choice in ('r3','A','B'):
        f=Study(n,choice)
        print(n,choice,f.raw,f.bound,flush=True)
        if choice!='r3':
            np.savez(tmp/(n+'-'+choice+'.npz'),**f.groups)
        b,vao=r.buffer(f.data)
        trim=hidden=0
        if choice!='r3' and not fast:
            b,vao,trim,hidden=still_visibility(f,b,vao)
        cols=[r.image(vao,e,zoom) for e in eyes]
        stats[choice]=dict(raw=f.raw,added=len(f.groups['new']),static_hidden_candidates=hidden,
                          removed=trim,displayed=f.raw-trim,bounds_mm=f.bound.round(2).tolist(),
                          chest_delta_z_mm=f.shift)
        rows.append(cols)
        vao.release();b.release()
    if not fast:
        (dest/(n+'-views.json')).write_text(json.dumps(stats,indent=2)+'\n',encoding='utf8')
    for channel,mode in enumerate(('colour','mask')):
        page=Image.new('RGB',(3*sz+210,3*sz+238),'white')
        dr=ImageDraw.Draw(page)
        dr.text((40,20),'7274IS'+n+'   /   '+('独立した16口' if n=='89' else '4段のよろい戸'),font=r.face(42),fill='#172c40')
        dr.text((page.width-45,36),'武装姿　　'+('色と面' if not channel else '輪郭')+'　　　構えの検討画',font=r.face(26),fill='#376d77',anchor='rt')
        for j,c in enumerate(['正面','側面','斜め']):
            dr.text((124+(sz+16)*j+sz/2,94),c,font=r.face(24),fill='#182f46',anchor='mt')
        for i,row in enumerate(rows):
            y=134+i*(sz+21)
            dr.text((54,y+24),['r3','A','B'][i],font=r.face(38),fill='#19576b',anchor='mt')
            for j,c in enumerate(row):
                page.paste(c[channel].resize((sz,sz),Image.Resampling.LANCZOS),(124+(sz+16)*j,y))
        dr.text((53,page.height-43),'r3　現行　　／　　A　体躯を維持　　／　　B　体躯も変える案',font=r.face(25),fill='#1e4157')
        page.save(dest/(n+'-'+mode+'.png'))
if __name__=='__main__':
    for n in ['89','189']:compose(n,460 if fast else 748)
