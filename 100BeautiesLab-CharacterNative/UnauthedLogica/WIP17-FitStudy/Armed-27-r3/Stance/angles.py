"""Follow-up views. Use original VRM colours, including BLEND base alpha. No emission animation."""
from review import np,File,ctx,gl,assets,Image,ImageDraw,ImageFont,poses,basis,here,out,hashlib,json
shader=ctx.program(vertex_shader="""#version 330
uniform mat4 camera;
in vec3 p,n;
in vec4 c;
out vec4 C;
void main(){
    gl_Position=camera*vec4(p,1);
    C=vec4(c.rgb*(.70+.36*max(0.,dot(n,normalize(vec3(.48,1.,.7))))),c.a);
}""",fragment_shader="""#version 330
in vec4 C;out vec4 color;
void main(){color=C;}""")
size=(960,700)
fb=ctx.simple_framebuffer(size,components=4,samples=4)
res=ctx.simple_framebuffer(size,components=4)
def geometry(n,frame):
    tag=('7274IS' if n.isnumeric() else '755IU-')+n
    p,=assets.glob('*/Armed/'+tag+'/*.vrm')
    m=File(p)
    clip,=[c for c in m.doc['animations'] if c['name'].endswith('Cycle')]
    x=poses(m,clip)[frame-1]
    arrays=[];inds=[];at=0
    for mesh in m.doc['meshes']:
        for pr in mesh['primitives']:
            a=pr['attributes']
            j=m.get(a['JOINTS_0'])[:,0]
            assert j.min()==j.max()
            r=x[j[0]]
            mat=m.doc['materials'][pr['material']]
            rgba=np.array(mat['pbrMetallicRoughness']['baseColorFactor'])
            rgba[:3]**=.455
            if mat.get('alphaMode')!='BLEND':rgba[3]=1
            arrays.append(np.c_[m.get(a['POSITION'])@r[:3,:3].T+r[:3,3],m.get(a['NORMAL'])@r[:3,:3].T,np.tile(rgba,(len(j),1))])
            inds.append(m.get(pr['indices']).reshape(-1,3).astype('u4')+at);at+=len(j)
    return np.vstack(arrays).astype('f4'),np.vstack(inds),hashlib.sha256(p.read_bytes()).hexdigest()
def views(n,frame,configs):
    v,tri,h=geometry(n,frame)
    a=v[tri[:,0],-1]<1.
    images=[]
    axes=[basis(az,el) for az,el,_ in configs]
    spans=[];centres=[]
    for axis in axes:
        q=v[:,:3]@axis.T
        centres.append((q.min(0)+q.max(0))*.5)
        spans.append(max(np.ptp(q[:,:2],axis=0)/size))
    zoom=max(spans)*1.11
    for axis,centre,(_,_,enabled) in zip(axes,centres,configs):
        fb.use();fb.clear(.88,.91,.93,1);ctx.enable(gl.DEPTH_TEST)
        M=np.eye(4);M[:3,:3]=np.diag([2/(size[0]*zoom),2/(size[1]*zoom),-.25])@axis
        M[:3,3]=-np.diag([2/(size[0]*zoom),2/(size[1]*zoom),-.25])@centre
        shader['camera'].write(M.T.astype('f4').tobytes())
        buf=ctx.buffer(v)
        for blend in [False,True]:
            f=tri[a==blend]
            if not f.size:continue
            if blend and enabled:
                ctx.enable(gl.BLEND);ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
                fb.depth_mask=False
                f=f[np.argsort(v[f,:3].mean(1)@axis[2])]
            ib=ctx.buffer(f.astype('u4'));vao=ctx.vertex_array(shader,[(buf,'3f 3f 4f','p','n','c')],ib)
            vao.render();vao.release();ib.release()
            ctx.disable(gl.BLEND);fb.depth_mask=True
        buf.release();ctx.copy_framebuffer(res,fb)
        images.append(Image.frombytes('RGB',size,res.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((480,350),Image.Resampling.LANCZOS))
    return images,h

rows=[('ID1',187,'第3台の起立　／　透過の有無と角度の影響',[(90,0,False),(90,0,True),(15,20,True)]),
      ('06',39,'上の段が重ならず、6基が読める角度',[(0,0,True),(0,20,True),(38,20,True)]),
      ('27',44,'三葉を上から確認し、吸気の向きを読む',[(0,0,True),(45,0,True),(45,20,True)]),
      ('280',68,'放熱板と正面表示の重なり',[(0,0,True),(30,0,True),(45,0,True)]),
      ('LR3',1,'胸の表示と左右の手の空間　／　点灯制御は別',[(0,0,True),(30,0,True),(45,0,True)]),
      ('225',36,'帯の先端と胴の間　／　正面、斜め、側面',[(0,0,True),(45,10,True),(90,0,True)]),
      ('06',39,'前輪と後ろの2基の重なり　／　正面、斜め、側面',[(0,0,True),(35,20,True),(90,0,True)]),
      ('00',43,'四隅を残して前後が読めるか　／　正面、側面、背面',[(0,0,True),(90,0,True),(180,0,True)]),
      ('82',1,'上段と下段の継ぎ目　／　格納時の左右の違い',[(-45,0,True),(0,0,True),(45,0,True)]),
      ('82',69,'上段と下段の継ぎ目　／　展開時の左右の違い',[(-45,0,True),(0,0,True),(45,0,True)])]
def sheet(rows,title,dest):
    im=Image.new('RGB',(1512,2210),'#f5f7f8');pen=ImageDraw.Draw(im)
    font=lambda s:ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',s)
    pen.text((28,14),title,fill='#22384e',font=font(31))
    for i,(n,f,label,config) in enumerate(rows):
        pictures,h=views(n,f,config)
        assert json.loads((out/'review.json').read_bytes())['units'][n]['sha256']==h
        y=74+i*426
        pen.text((28,y),n+'   F'+str(f)+'　　 '+label,fill='#20384e',font=font(22))
        for j,(pic,(a,b,t)) in enumerate(zip(pictures,config)):
            x=24+492*j
            im.paste(pic,(x,y+39))
            pen.text((x+4,y+393),'横 '+str(a)+'°　上 '+str(b)+'°'+(('　基礎色の透明度あり' if t else '　不透明で比較') if n=='ID1' else ''),fill='#146566',font=font(17))
    im.save(here/dest)
sheet(rows[:5],'機体を直す前に　　／　　角度と透明度の比較','angles.png')
sheet(rows[5:],'次に比較する3機　　／　　評価が分かれた82の両側','priorities.png')
print(ctx.info['GL_RENDERER'])
