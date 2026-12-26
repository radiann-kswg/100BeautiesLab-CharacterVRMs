"""GPU orthographic stills. Compare the same pose, shading and scale in each row."""
from form import *
from review import ctx, gl, Image, ImageDraw, ImageFont
from functools import lru_cache

W,H=814,532
size=(W*2,H*2)
fb=ctx.simple_framebuffer(size,components=4,samples=4)
res=ctx.simple_framebuffer(size,components=4)
shader=ctx.program(vertex_shader="""#version 430
uniform mat4 camera;
uniform mat3 view;
in vec3 pos,n;
in vec4 albedo;
in vec3 emission;
out vec4 color;
void main(){
    gl_Position=camera*vec4(pos,1);
    vec3 p=normalize(view*n),l=normalize(vec3(-.46,1,.8));
    float diff=max(0.,dot(p,l));
    float rim=pow(1.-min(abs(p.z),1.),3.);
    float spec=pow(max(0.,dot(p,normalize(l+vec3(0,0,1)))),38.);
    color=vec4(pow(albedo.rgb,vec3(.455))*(.67+.41*diff-.26*rim)+spec*.125+pow(emission,vec3(.5)),albedo.a);
}""",fragment_shader="""#version 430
uniform int mask;
in vec4 color;
out vec4 pixel;
void main(){pixel=mask>0?vec4(.062,.116,.154,1.):color;}
""")

def colors(frame):
    cols=[]
    for a in materials:
        color=a['pbrMetallicRoughness']['baseColorFactor'][:]
        if a.get('alphaMode')!='BLEND': color[3]=1.
        cols.append(color+[0.,0.,0.])
    cols=np.array(cols)
    if frame:
        for key,w in zip(lights['expressions'],lights['weights'][frame-1]):
            if not w: continue
            for b in m.doc['extensions']['VRMC_vrm']['expressions']['custom'][key]['materialColorBinds']:
                pos=slice(0,4) if b['type']=='color' else slice(4,7)
                row=cols[b['material'],pos]
                row+=w*(np.array(b['targetValue'][:len(row)])-row)
    return cols

def geometry(pick,frame):
    matrices=clips['TurretCycle'][frame-1] if frame else clips['CoreTray'][0]
    col=colors(frame)
    data=[];tri=[];start=0
    for n,j,c,x,nor,t,changed in model(pick):
        r=matrices[j]
        data.append(np.c_[x@r[:3,:3].T+1000*r[:3,3],nor@r[:3,:3].T,np.broadcast_to(col[c],(len(x),7))])
        tri.append(t.astype('u4')+start)
        start+=len(x)
    return np.vstack(data).astype('f4'),np.vstack(tri)

def shot(v,t,az,el,mode):
    view=basis(az,el)
    ref=np.array([0,755,120])
    mat=np.eye(4)
    mat[:3,:3]=np.diag([2/3650,2*W/H/3650,-1/4200])@view
    mat[:3,3]=-mat[:3,:3]@ref
    q=v[:,:3]@mat[:2,:3].T+mat[:2,3]
    assert np.max(np.abs(q))<.997,(az,el,q.min(0),q.max(0))
    shader['camera'].write(mat.T.astype('f4').tobytes())
    shader['view'].write(view.T.astype('f4').tobytes())
    buf=ctx.buffer(v)
    fb.use();fb.depth_mask=True;fb.clear(.91,.936,.95,1)
    ctx.enable_only(gl.DEPTH_TEST)
    shader['mask'].value=int(mode=='mask')
    transp=v[t[:,0],9]<.999
    for blend in [False,True]:
        ids=t[transp==blend]
        if blend and mode=='color':
            ctx.enable(gl.BLEND);ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
            fb.depth_mask=False
            ids=ids[np.argsort(v[ids,:3].mean(1)@view[2])]
        ib=ctx.buffer(ids.astype('u4'))
        vao=ctx.vertex_array(shader,[(buf,'3f 3f 4f 3f','pos','n','albedo','emission')],ib)
        vao.render()
        ib.release();vao.release()
    buf.release();ctx.disable(gl.BLEND);fb.depth_mask=True
    ctx.copy_framebuffer(res,fb)
    im=Image.frombytes('RGB',size,res.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    return im.resize((W,H),Image.Resampling.LANCZOS)

def font(px):return ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',px)
def comparison(f,key,views,subtitle,labels):
    im=Image.new('RGB',(3*W+88,3*(H+80)+152),'#fafcfd')
    d=ImageDraw.Draw(im)
    ink='#193047';blue='#146678'
    d.text((28,20),'755IU.ID1     /     2 列 × 5 台',font=font(39),fill=ink)
    d.text((im.width-28,28),subtitle,font=font(28),fill=blue,anchor='ra')
    for k,label in enumerate(labels):
        d.text((28+(W+16)*k+W//2,109),label,font=font(27),fill=ink,anchor='mm')
    for row,pick in enumerate(('r3','A','B')):
        v,t=geometry(pick,f)
        y=128+row*(H+80)
        d.text((30,y+11),pick,font=font(34),fill=blue)
        d.text((110,y+15),['現行の甲板','表示台を 36 mm 下げ、低い前縁から後列へつなぐ','表示台を 56 mm 下げ、前端を二つに分けて後肩を高くする'][row],font=font(26),fill=ink)
        for col,(az,el,mode) in enumerate(views):
            im.paste(shot(v,t,az,el,mode),(28+(W+16)*col,y+64))
    im.save(here/('ID1-'+key+'.png'))

if __name__=='__main__':
    info=dict(vrm=path.name,sha256=sha,gpu=ctx.info['GL_RENDERER'],spanMM=3650,angles=[[0,0],[90,0],[36,17]],variants={})
    for pick in ('r3','A','B'):
        v,t=geometry(pick,1)
        lo,hi=v[:,:3].min(0),v[:,:3].max(0)
        assert len(t)<=250000 and abs(hi[1]-1510)<.1 and abs(lo[1])<.1
        info['variants'][pick]=dict(triangles=len(t),boundsMM=np.round([lo,hi],2).tolist())
        print(pick,len(t),lo,hi)
    for key,label in [('color','色・透明表示'),('mask','外形・透明部も黒')]:
        comparison(1,key,[(a,e,key) for a,e in info['angles']],label+'　／　F1　　9 起立',['正面','側面','斜め前'])
    comparison(187,'readout',[(90,0,'opaque'),(90,0,'color'),(15,20,'color')],'透明度の比較　／　F187　　2 起立',['側面　不透明で比較','側面　透過あり','横 15° ・ 上 20°　透過あり'])
    (here/'ID1-views.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8')
    print(info['gpu'])
