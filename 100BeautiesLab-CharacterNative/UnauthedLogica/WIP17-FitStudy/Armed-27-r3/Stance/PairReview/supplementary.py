"""Same-angle details from verified PairReview VRMs, preserving material bindings."""
import sys
sys.dont_write_bytecode=True
from pairs import (Capture,Image,ImageDraw,ImageFont,ctx,dest,repo,poses,basis,json,np)

# Unit, view, frames, target joint(s), span in mm, label and caption.
panels=[
 ('07',(60,20),(1,6),['Recoil0'],620,'筒口の後退','1 基目が軸に沿って 56 mm 後退。'),
 ('124',(60,20),(1,20),['leftKnife'],560,'刃先の上下動','手前の刃先は約 29 mm 上昇。'),
 ('14',(135,15),(1,17),['leftTip0'],1310,'背面の刃先','刃先が上へ約 398 mm、後ろへ約 225 mm。'),
 ('89',(45,0),(17,21),['Port02','Port03'],298,'上段の 2 口','左の口が戻り、右の口が 15 mm 沈む。'),
 ('82',(60,20),(1,69),['leftHand','leftLowerArm'],1340,'正面から見て右の刃','左腕の動き。先端と肘の位置を比較。'),
 ('82',(-60,20),(1,33),['Carry'],518,'機体右の継手','81 mm 上昇。F69 で元の位置。'),
 ('182',(135,12),(1,61),['leftFoot'],560,'左後脚の接地','底面が約 17 mm 浮き上がる。'),
 ('382',(135,12),(1,61),['leftFoot'],560,'左後脚の接地','約 17 mm 浮き、縁の灯りも切り替わる。')
]
size=(548,418)
def render(unit,view,frames,joints,span):
    a=json.loads((dest/(unit+'.json')).read_bytes())['armed']
    cap=Capture(repo/a['source'],True)
    assert cap.info['sha256']==a['sha256'] and cap.info['lightsSHA256']==a['lightsSHA256']
    m=cap.m
    clip=next(c for c in m.doc['animations'] if c['name']==a['clip'])
    matrices=poses(m,clip)
    jointsIndex=[m.joints.index(m.lut[name]) for name in joints]
    raw=np.frombuffer(cap.raw.read(),dtype='f4').reshape(-1,8)
    focus=np.isin(raw[:,3],jointsIndex)
    bind=raw[:,:3]
    if unit in ('07','124'):focus&=bind[:,2]>.71
    if unit in ('182','382'):focus&=bind[:,1]<.26
    shots=[cap.project(matrices[f-1],view) for f in frames]
    selected=np.concatenate([p[focus] for _,p in shots])
    center=(selected.min(0)+selected.max(0))*.5
    if unit=='14':center[1]-=.012
    spans=np.array(size)*.001*span/size[0]
    record=dict(unit=unit,sha256=a['sha256'],clip=clip['name'],view=view,frames=frames,spanMm=span,
                centerViewMm=(center*1000).round(3).tolist(),range={})
    for name in sorted(set(joints+{'82':['Carry','leftHand'],'124':['rightKnife']}.get(unit,[]))):
        j=m.joints.index(m.lut[name])
        p=bind[raw[:,3]==j].astype('f8')
        pos=[p@matrices[f-1,j,:3,:3].T+matrices[f-1,j,:3,3] for f in frames]
        delta=(pos[1]-pos[0])*1000
        k=np.linalg.norm(delta,axis=1).argmax()
        record['range'][name]=dict(maxVertexMotionMm=float(np.linalg.norm(delta[k])),
            furthestDeltaMm=delta[k].round(4).tolist(),minHeightMm=[round(float(q[:,1].min()*1000),3) for q in pos])
    images=[]
    for f,(buf,points) in zip(frames,shots):
        image,_=cap.draw(f,buf,points,size,center,spans)
        images.append(image)
    for buf in (cap.raw,cap.skin,cap.ib):buf.release()
    diff=np.abs(np.asarray(images[1],dtype='i2')-np.asarray(images[0],dtype='i2')).max(2)
    record['changedPixelsGt25']=int((diff>25).sum())
    return images,record

def sheet():
    img=Image.new('RGB',(2340,2434),'#f8fafc')
    d=ImageDraw.Draw(img)
    ink='#183449';teal='#0b6767'
    def txt(x,y,text,px,clr=ink,at='lm'):
        d.text((x,y),text,font=ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',px),anchor=at,fill=clr)
    txt(36,55,'7274　／　武装姿の動作を拡大',43)
    txt(2304,60,'各組は同じ角度・同じ縮尺　　横は正面からの角度、上は俯角',25,teal,'rm')
    results=[]
    for i,(n,v,frames,joints,span,label,desc) in enumerate(panels):
        x=36+i%2*1158;y=104+i//2*575
        images,info=render(n,v,frames,joints,span)
        results.append(info)
        print(n,joints,info['changedPixelsGt25'],flush=True)
        d.line((x,y,x+1110,y),'#bacfd6',2)
        txt(x,y+33,n+'　'+label,30)
        txt(x+1110,y+33,'横 %d°　上 %d°　／　画幅 %d mm'%(*v,span),22,teal,'rm')
        for j,(f,pic) in enumerate(zip(frames,images)):
            left=x+j*562
            img.paste(pic,(left,y+67))
            txt(left+6,y+517,'F%d'%f,23,teal)
        txt(x+1110,y+517,desc,20,ink,'rm')
    img.save(dest/'angles.png',compress_level=4)
    (dest/'angles.json').write_text(json.dumps(dict(gpu=ctx.info['GL_RENDERER'],imageSize=size,panels=results),indent=1)+'\n',encoding='utf8')

if __name__=='__main__':sheet()
