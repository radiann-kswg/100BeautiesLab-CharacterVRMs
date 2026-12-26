"""Render orthographic colour and coverage from exactly the same geometry."""
from compare import *
shader=ctx.program(vertex_shader="""#version 430
uniform mat3 view;
uniform vec3 origin;
uniform vec2 zoom;
in vec3 p,n,rgb;
in float heating;
out vec3 N,C;
out float H;
void main(){
  vec3 pos=view*p-origin;
  gl_Position=vec4(pos.xy*zoom,-pos.z/3000.,1.);
  N=view*n; C=rgb; H=heating;
}""",fragment_shader="""#version 430
in vec3 N,C;
in float H;
out vec4 frag;
void main(){
  vec3 n=normalize(N);
  vec3 l=normalize(vec3(-.46,.8,.83));
  float diff=.57+.41*max(0.,dot(n,l))+.115*max(0.,n.y);
  float rim=pow(1.-abs(n.z),3.)*.093;
  float shine=.156*pow(max(0.,dot(n,normalize(l+vec3(0,0,1)))),26.);
  vec3 color=C*diff+rim+shine;
  frag=vec4(mix(color,vec3(1.,.62,.12),H),1.);
}""")
post=ctx.program(vertex_shader="""#version 430
out vec2 uv;
void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0.,1.);}
""",fragment_shader="""#version 430
uniform sampler2D col,dep;
uniform vec2 stepPx;
uniform bool mask;
in vec2 uv;
out vec4 frag;
void main(){
  float z=texture(dep,uv).r;
  if(z>.999){frag=vec4(.91,.935,.952,1);return;}
  if(mask){frag=vec4(.042,.087,.13,1);return;}
  float occ=0.,ink=0.;
  for(int i=1;i<=26;i++){
    float a=i*2.399963;
    float r=1.7+.052*i*i;
    float dz=6000.*(z-texture(dep,uv+stepPx*r*vec2(cos(a),sin(a))).r);
    occ+=smoothstep(1.,4.+r*2.,dz)*(1.-smoothstep(70.,160.,dz));
    if(i<=5)ink+=smoothstep(15.,52.,dz);
  }
  frag=vec4(texture(col,uv).rgb*clamp(1.-.028*occ-.04*ink,.55,1.),1.);
}""")
post['col']=0
post['dep']=1
quad=ctx.vertex_array(post,[])
def photo(arr,direction,size,center,width,mask=False):
    w,h=size
    full=w*2,h*2
    axis=basis(*direction)
    zoom=2/width*np.array([1,w/h])
    origin=axis@center
    bounds=(arr[:,:3]@axis[:2].T-origin[:2])*zoom
    assert abs(bounds).max()<.986,(direction,abs(bounds).max())
    color=ctx.texture(full,4)
    depth=ctx.depth_texture(full)
    depth.compare_func=''
    depth.repeat_x=depth.repeat_y=False
    depth.filter=(gl.NEAREST,gl.NEAREST)
    target=ctx.framebuffer([color],depth)
    flat=ctx.simple_framebuffer(full,components=3)
    buf=ctx.buffer(arr)
    obj=ctx.vertex_array(shader,[(buf,'3f 3f 3f 1f','p','n','rgb','heating')])
    shader['view'].write(axis.T.astype('f4').tobytes())
    shader['origin'].value=tuple(origin)
    shader['zoom'].value=tuple(zoom)
    target.use();target.clear();ctx.enable(gl.DEPTH_TEST);obj.render();ctx.disable(gl.DEPTH_TEST)
    flat.use();color.use(0);depth.use(1)
    post['stepPx'].value=tuple(1/np.array(full))
    images=[]
    for k in range(1+int(mask)):
        post['mask']=bool(k)
        quad.render(vertices=3)
        im=Image.frombytes('RGB',full,flat.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        images.append(im.resize(size,Image.Resampling.LANCZOS))
    for x in (obj,buf,target,flat,color,depth):x.release()
    return images

def font(px):return ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',px)
ink='#142b41';tone='#06747a'
W,H=720,620
def sheet(title,labels):
    im=Image.new('RGB',(3*W+76,3*(H+73)+145),'#fcfdfe')
    d=ImageDraw.Draw(im)
    d.text((26,17),'7274IS82    /    武装姿',font=font(35),fill=ink)
    d.text((im.width-26,40),title,font=font(26),fill=tone,anchor='rm')
    for j,label in enumerate(labels):
        d.text((26+j*(W+12)+W/2,102),label,font=font(23),fill=ink,anchor='mm')
    return im

def main():
    print(ctx.info['GL_RENDERER'],flush=True)
    pages=[sheet('待機時　　／　　'+mode,['正面','側面','斜め前']) for mode in ('色と電熱線','輪郭')]
    pages.append(sheet('断面と可動域　　／　　全案で刃長 830 mm',['左手の刃　斜め前','峰と刃先　根元から 170 mm','腕を 62° 振った位置　F69']))
    records={'source':sha,'gpu':ctx.info['GL_RENDERER'],'angleMax':round(float(angles.max()),4),'peakFrame':int(peak)+1,'carryStrokeMM':round(float(carry),3)}
    for i,(variant,caption) in enumerate([
      ('R3','刃板 137 mm　　／　　胸の段間 6 mm'),
      ('A','峰 54 mm → 刃先 3 mm　　／　　胸の段間 60 mm'),
      ('B','峰 32 mm → 刃先 2 mm　　／　　胸の段間 70 mm')]):
        geo=model(variant)
        arr=posed(geo,1)
        blade=geo['Blade']
        result=records[variant]={'triangles':len(arr)//3,'lengthMM':round(float(np.ptp(blade[:,:3]@axis)),2),'maxBladeWithTrimMM':round(float(np.ptp(blade[:,2])),3),'boundsMM':[arr[:,:3].min(0).tolist(),arr[:,:3].max(0).tolist()]}
        assert abs(result['lengthMM']-830)<.2 and result['triangles']<=250000
        print(variant,result,flush=True)
        cache={k:v[:,:3] for k,v in geo.items()}
        cache.update(arms=arm,tray=clips['CoreTray'],bones=bones)
        np.savez(scratch/(variant+'.npz'),**cache)
        y=128+i*(H+73)
        for im in pages:
            d=ImageDraw.Draw(im)
            d.text((26,y),variant,font=font(32),fill=tone)
            d.text((122,y+5),caption,font=font(23),fill=ink)
        for j,view in enumerate([(0,0),(90,0),(35,12)]):
            for page,pic in zip(pages,photo(arr,view,(W,H),(50,770,182),2020,True)):
                page.paste(pic,(26+j*(W+12),y+53))
        focus=np.vstack([geo[k] for k in ('leftHand','Blade')])
        detail=photo(focus,(40,16),(W,H),(620,1078,290),1040)[0]
        pages[2].paste(detail,(26,y+53))
        hot=photo(posed(geo,int(peak)+1),(62,10),(W,H),(50,770,346),2080)[0]
        pages[2].paste(hot,(26+2*(W+12),y+53))
        pages[2].paste(cross_section(blade,variant),(26+W+12,y+53))
    for im,k in zip(pages,['color','mask','motion']):
        im.save(here/('82-'+k+'.png'))
        im.resize((1080,round(1080*im.height/im.width)),Image.Resampling.LANCZOS).save(scratch/(k+'.png'))
    (here/'views.json').write_text(json.dumps(records,indent=2)+'\n',encoding='utf8')

def cross_section(blade,variant):
    arr=blade.reshape(-1,3,10)
    s=(arr[:,:,:3]-base)@axis
    cut=170.05
    tri=arr[(s.min(1)<cut)&(s.max(1)>cut)]
    pts=[]
    for f in tri:
        t=(f[:,:3]-base)@axis
        seg=[]
        for i in range(3):
            j=(i+1)%3
            if (t[i]-cut)*(t[j]-cut)<0:
                p=f[i,:3]+(f[j,:3]-f[i,:3])*(cut-t[i])/(t[j]-t[i])
                seg.append([(p-base)@span,p[2]-290])
        if len(seg)==2:pts.append((seg,f[0,6:9],f[0,9]))
    im=Image.new('RGB',(W*2,H*2),'#e9eff3')
    draw=ImageDraw.Draw(im)
    for seg,col,h in pts:
        xy=[(W+(x-15)*5,H-z*5) for x,z in seg]
        fill='#fb7915' if h else '#162d42'
        draw.line(xy,fill=fill,width=12)
    draw.text((60,44),'断面　／　全案で同じ縮尺',font=font(40),fill=tone)
    for x,label in [(80,'峰'),(2*W-82,'刃先')]:
        draw.text((x,2*H-105),label,font=font(39),fill=ink,anchor='mm')
    draw.line((W-125,2*H-130,W+125,2*H-130),fill=ink,width=6)
    draw.text((W,2*H-80),'50 mm',font=font(36),fill=ink,anchor='mm')
    return im.resize((W,H),Image.Resampling.LANCZOS)
if __name__=='__main__':main()
