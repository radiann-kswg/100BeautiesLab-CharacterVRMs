"""Selected moments enlarged. Fixed orthographic crop across designs and frames."""
from studio import *
from pairs import basis
cases={
'82':('右の継手と二段の動き',(-60,20),(-594,771,384),764,
      [(1,'初期位置'),(7,'下段が後退'),(33,'継手が上昇'),(40,'上段が後退')]),
'07':('外端の受けと一列の摺動',(68,7),(653,1124,709),890,
      [(1,'初期位置'),(6,'手前が後退'),(22,'隣が後退')]),
'14':('根元・肘・先端の関係',(130,13),(491,898,-449),1390,
      [(1,'収納端'),(16,'第1対'),(48,'第2対'),(80,'第3対')]),
'124':('刃先の振れと固定された受け',(60,20),(472,614,613),1260,
       [(1,'初期位置'),(20,'左右逆方向'),(44,'左右同方向')])}
def render(n):
    cfg,variants=setup(n)
    s=variants[0]
    motion=poses(s.m,next(c for c in s.m.doc['animations'] if c['name']==s.action))
    view,angle,target,extent,frames=cases[n]
    center=basis(*angle)@(np.array(target)*.001)
    size=(540,440)
    span=np.array(size)/size[0]*(extent*.001)
    report={'angle':angle,'target':target,'widthMM':extent,'frames':frames,'gpu':ctx.info['GL_RENDERER'],'source':s.info['sha256']}
    width=36+548*len(frames)
    page=Image.new('RGB',(width,114+501*3),'#f9fbfc')
    d=ImageDraw.Draw(page)
    dark='#16344a';teal='#036c70'
    d.text((24,15),'7274IS'+n+'    ／    '+view,dark,font(32))
    d.text((width-24,37),'横 %d°    上 %d°    ／    幅 %d mm'%(*angle,extent),teal,font(21),anchor='rm')
    for k,(f,label) in enumerate(frames):
        d.text((292+k*548,89),'F%d     %s'%(f,label),dark,font(23),anchor='mm')
    for i,s in enumerate(variants):
        label=[('基準     採用済みの A' if n=='82' else '基準     配置版'),'案 1     '+cfg['TITLE'][0],'案 2     '+cfg['TITLE'][1]][i]
        y=114+i*501
        d.text((24,y),label,teal,font(24))
        for k,(f,_) in enumerate(frames):
            pair=s.project(motion[f-1],angle)
            image,_=s.draw(f,*pair,size,center,span)
            page.paste(image,(22+548*k,y+43))
        for buf in (s.raw,s.skin,s.ib):buf.release()
    page.save(root/n/(n+'-motion.png'))
    (root/n/'detail.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('Done',n,flush=True)
if __name__=='__main__':
    for n in sys.argv[1:] or cases:render(n)
