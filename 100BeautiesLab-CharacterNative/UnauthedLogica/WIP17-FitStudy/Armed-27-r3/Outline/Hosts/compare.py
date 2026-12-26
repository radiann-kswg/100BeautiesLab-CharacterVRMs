"""GPU render of the two Paired and Outline models in their bind poses."""
from pathlib import Path
import json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parents[1]/'Paired'))
sys.path.insert(0,str(here.parents[3]/'DesignSystem/tools'))
from paired import File,basis,tag,cache
sys.path.insert(0,str(cache/'round2/deps'))
import silhouette as mask
import moderngl as gl


def model(root,n):
    return next((root/tag(n)).glob('*-WIP.vrm'))


def ratios(root):
    # Use the exact same raster size, scale and centre as the 27-unit sheet.
    rows=[]
    for n in ('LE2','LR1'):
        tris=mask.tris(model(root,n))
        rows.append([mask.sil(tris,axis) for axis in (0,2)])
    def iou(a,b):
        return float(np.count_nonzero(a&b)/np.count_nonzero(a|b))
    front,side=[iou(a,b) for a,b in zip(*rows)]
    bands=[]
    for i in range(5):
        a,b=np.rint(mask.S*.95-mask.H*np.array([i+1,i])/5).astype(int)
        bands.append(iou(rows[0][0][a:b],rows[1][0][a:b]))
    return dict(front=front,side=side,mean=(front+side)*.5,frontFifthsFromFloor=bands)


source=here.parents[1]/'Paired'
scores=dict(paired=ratios(source),outline=ratios(here))
print(scores)
ctx=mask.ctx
print(ctx.info['GL_RENDERER'])
ctx.enable(gl.DEPTH_TEST)
prog=ctx.program(vertex_shader="""#version 330
uniform mat4 view;
in vec3 pos, normal;
out vec3 N;
void main(){ gl_Position = view * vec4(pos,1); N=normal; }
""",fragment_shader="""#version 330
in vec3 N;
uniform vec3 rgb, eye;
out vec4 color;
void main() {
    vec3 n=normalize(N), l=normalize(eye+vec3(-.64,1,.4));
    float diffuse=max(dot(l,n),0);
    float bevel=pow(max(0,dot(n,normalize(eye+l))),32);
    float edge=pow(1-abs(dot(eye,n)),2);
    color=vec4(rgb*(.67+.34*diffuse)*(1-.4*edge)+.13*bevel,1);
}""")
size=(772,674)
fb=ctx.simple_framebuffer(size,components=4,samples=4)
flat=ctx.simple_framebuffer(size,components=4)


def camera(path,direction,centre,span):
    m=File(path)
    d=np.array(direction,dtype=float)
    d/=np.linalg.norm(d)
    mat=np.eye(4)
    mat[:3,:3]=np.diag([2/span,2/span*size[0]/size[1],-.00042])@basis(d)
    mat[:3,3]=-mat[:3,:3]@centre
    prog['view'].write(mat.T.astype('f').tobytes())
    prog['eye'].value=tuple(d)
    fb.use()
    fb.clear(.84,.875,.90,1)
    for mesh in m.doc['meshes']:
        for pr in mesh['primitives']:
            attrs=pr['attributes']
            rgb=m.doc['materials'][pr['material']]['pbrMetallicRoughness']['baseColorFactor']
            prog['rgb'].value=tuple(np.power(rgb[:3],.455))
            buf=ctx.buffer(np.c_[m.get(attrs['POSITION'])*1000,m.get(attrs['NORMAL'])].astype('f'))
            ix=ctx.buffer(m.get(pr['indices']).astype('u4'))
            vao=ctx.vertex_array(prog,[(buf,'3f 3f','pos','normal')],ix)
            vao.render()
            vao.release()
            ix.release()
            buf.release()
    ctx.copy_framebuffer(flat,fb)
    return Image.frombytes('RGB',size,flat.read(components=3)).transpose(
        Image.Transpose.FLIP_TOP_BOTTOM).resize((386,337),Image.Resampling.LANCZOS)


def font(px):
    return ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',px)


page=Image.new('RGB',(1628,940),'#f3f6f9')
draw=ImageDraw.Draw(page)
ink='#182f46'
teal='#08676b'
draw.text((26,14),'755IU　武装姿の肩と分岐',ink,font(30))
draw.text((1601,28),'VRM    /    BIND POSE      +      WIP 17',teal,font(18),anchor='rm')
for j,title in enumerate(('Paired　正面','Outline　正面','Outline　斜め上','Outline　側面')):
    draw.text((26+397*j,71),title,teal,font(17))
for i,(n,label) in enumerate([('LE2','4入力を束ねる門枠と脇下の開口'),('LR1','前後に開く二股の肩と軸受')]):
    y=110+408*i
    draw.text((26,y),tag(n)+'　　 '+label,ink,font(20))
    for j,(direction,centre,span) in enumerate([
            ((0,0,1),(0,1030,0),1460),((0,0,1),(0,1030,0),1460),
            ((.79,.36,1),(404,1250,0),1040),((1,0,0),(0,1090,0),1370)]):
        page.paste(camera(model(source if j==0 else here,n),direction,centre,span),(26+397*j,y+41))
page.save(here/'compare.png')
(here/'silhouette.json').write_text(json.dumps(scores,indent=2)+'\n',encoding='utf8',newline='\n')
