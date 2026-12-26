"""Horizontal 15 and 45 degree views, original r3 full body and both unchanged studies."""
from study import Lip,r,np,Image,ImageDraw,here,model,json
r.setup(1536)
sheet=Image.new('RGB',(1680,957),'#ecf1f5')
draw=ImageDraw.Draw(sheet)
def label(x,y,msg,sz=20):
    draw.text((x,y),msg,font=r.face(sz),fill='#24435c')
label(22,14,'7274IS00     /     前縁と四脚　　水平・正面から15°と45°',27)
for i,t in enumerate(('15°　色面','15°　輪郭','45°　色面','45°　輪郭')):
    label(110+402*i,61,t)
bones=['']
for node in model.nodes:
    if 'mesh' not in node:continue
    p,=model.doc['meshes'][node['mesh']]['primitives']
    j,=np.unique(model.get(p['attributes']['JOINTS_0'])[:,0])
    bones.extend([model.nodes[model.joints[j]]['name']]*(len(model.get(p['indices']))//3))
legs=np.array([key.startswith(('left','right')) and not key.endswith('Hatch') for key in bones])
summary={'gpu':r.gl.info['GL_RENDERER'],'extentMm':2600,'px':r.sz}
base={}
for row,stage in enumerate(('r3','A','B')):
    lip=Lip(stage)
    buf,vao=r.buffer(lip.data)
    label(16,203+286*row,stage,25)
    assert lip.oldcount+1==len(bones)
    if lip.new:small,trim=r.buffer(lip.data[-lip.new*3:])
    for col,angle in enumerate((15,45)):
        a=np.radians(angle)
        eye=(np.sin(a),0.,np.cos(a))
        im,bw=r.image(vao,eye,2600)
        px=np.frombuffer(r.mask.read(),np.int32).reshape(r.sz,r.sz)[::-1]
        if not lip.new:base[angle]=px
        else:
            _,mask=r.image(trim,eye,2600)
            shown=px>lip.oldcount
            underlying=base[angle]
            all_lip=np.asarray(mask)<128
            js,counts=np.unique(underlying[shown&legs[underlying]],return_counts=True)
            behind={}
            for j,n in zip(js,counts):behind[bones[j]]=behind.get(bones[j],0)+int(n)
            summary.setdefault(stage,{})[str(angle)]={'visible':int(shown.sum()),
                'lipCoversLeg':int((shown&legs[underlying]).sum()),
                'behind':behind,
                'legCoversLip':int((all_lip&~shown&legs[underlying]).sum()),
                'newOutline':int((shown&(underlying==0)).sum())}
        solid=Image.new('RGB',bw.size,'#172b3c')
        solid.paste('#ecf1f5',mask=bw,box=(0,0,r.sz,r.sz))
        for k,tile in enumerate((im,solid)):
            sheet.paste(tile.resize((398,398),Image.Resampling.LANCZOS).crop((0,66,398,343)),(68+402*(2*col+k),93+row*286))
    if lip.new:trim.release();small.release()
    vao.release();buf.release()
print(summary)
sheet.save(here/'00-angles.png')
(here/'angles.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf8')
