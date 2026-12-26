"""Orthographic GPU contact sheets and binary masks from the same vertex buffer."""
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import moderngl
gl=moderngl.create_standalone_context(require=430)
print(gl.info['GL_RENDERER'],flush=True)
X,Y,Z=np.eye(3)
def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-12)
shader=gl.program(vertex_shader="""#version 430
uniform mat4 mvp;
in vec3 pos,nor,tint;
out vec3 N;out vec3 C;
void main(){gl_Position=mvp*vec4(pos,1.);N=nor;C=tint;}
""",fragment_shader="""#version 430
in vec3 N,C;
uniform vec3 eye,U;
layout(location=0) out vec4 paint;
layout(location=1) out int index;
void main(){
 vec3 n=normalize(N);
 vec3 light=normalize(eye*.53-U*.57+vec3(0.,.91,.14));
 vec3 bounce=normalize(eye*.36+U*.86+vec3(0.,.1,0.));
 float glossy=mix(.12,.035,smoothstep(.24,.74,dot(C,vec3(.333))));
 float shine=glossy*pow(max(0.,dot(n,normalize(light+eye))),32.)
       +glossy*.48*pow(max(0.,dot(n,normalize(bounce+eye))),26.);
 float d=.37+.19*max(0.,n.y)+.56*max(0.,dot(n,light))+.15*max(0.,dot(n,bounce));
 float edge=pow(1.-clamp(abs(dot(n,eye)),0.,1.),3.);
 paint=vec4(pow(C*d*vec3(.99,1.,1.032)+max(0.,n.y)*.01+shine,vec3(.4545))*(1.-.22*edge),1.);
 index=gl_PrimitiveID+1;
}""")
post=gl.program(vertex_shader="""#version 430
out vec2 uv;
void main(){vec2 v=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(2.*v-1.,0.,1.);uv=v;}
""",fragment_shader="""#version 430
uniform sampler2D depthMap,colorMap;
uniform float zoom;
in vec2 uv;out vec4 frag;
void main(){
 vec3 c=texture(colorMap,uv).rgb;
 float z=texture(depthMap,uv).r;
 if (z>=.99999){frag=vec4(.926,.946,.96,0.);return;}
 float occ=0.,ed=0.;
 for(int j=0;j<32;j++){
   float t=float(j)*2.399963;
   vec2 dir=vec2(cos(t),sin(t));
   float r=1.8+pow(float(j)/32.,1.85)*70.;
   float d=(z-texture(depthMap,uv+dir*r/zoom).r)*6000.;
   occ+=smoothstep(.5*r,r*1.8,d)*(1.-smoothstep(85.,210.,d));
   if(j<8)ed+=smoothstep(11.,28.,abs(d));
 }
 frag=vec4(c*(1.-min(.58,.033*occ+.038*ed)),1.);
}""")
def setup(size):
    global sz,plate,edge,dep,mask,quad
    sz=size
    col=gl.texture((size,size),4)
    dep=gl.depth_texture((size,size));dep.compare_func=''
    mask=gl.texture((size,size),1,dtype='i4')
    plate=gl.framebuffer([col,mask],dep)
    edge=gl.simple_framebuffer((size,size),components=4)
    post['depthMap']=0;post['colorMap']=1
    dep.use(0);col.use(1)
    quad=gl.vertex_array(post,[])
def buffer(data):
    b=gl.buffer(data.astype('f').tobytes())
    return b,gl.vertex_array(shader,[(b,'3f 3f 3f','pos','nor','tint')])
def image(vao,direction,zoom,visible=None):
    eye=unit(np.asarray(direction))
    u=unit(np.cross(Y,eye));v=np.cross(eye,u)
    m=np.eye(4);m[:3,:3]=np.diag([2/zoom,2/zoom,1/3000])@np.stack([u,v,-eye])
    m[:3,3]=-m[:3,:3]@np.array([0,772,0])
    shader['eye']=tuple(eye);shader['U']=tuple(u);shader['mvp'].write(m.T.astype('f').tobytes())
    plate.use();plate.clear()
    gl.enable_only(moderngl.DEPTH_TEST)
    vao.render()
    if visible is not None:
        visible[np.frombuffer(mask.read(),np.int32)]=True
        return
    gl.enable_only(0);edge.use()
    post['zoom']=float(zoom)
    quad.render(vertices=3)
    raw=edge.read(components=4)
    im=Image.frombytes('RGBA',(sz,sz),raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    bw=Image.eval(im.getchannel('A'),lambda x:255-x)
    bounds=im.getchannel('A').getbbox()
    assert min(bounds[:2])>0 and max(bounds[2:])<sz,(direction,bounds)
    return im.convert('RGB'),bw
def face(s):
    return ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',s)
