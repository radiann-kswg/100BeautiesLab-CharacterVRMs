"""Render the original and R3 VRM bind poses with the same orthographic camera."""
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from paired import File, cache, here, scratch, packet, tag, unit, basis, digest, json

sys.path.insert(0,str(cache/'round2/deps'))
import moderngl as gl

# unit, camera centre and field (mm), eye direction
panels = [
    ('181', '回転束の軸受', (416,587,480), 246, (.23,.26,1)),
    ('381', '転輪の回転目印', (349,143,102), 187, (1,.13,.1)),
    ('182', '膝軸の分割ガード', (562,564,-317), 211, (1,.1,-.16)),
    ('382', 'ロッドの引込目盛', (278,695,273), 298, (1,.12,.3)),
    ('LE2', '遮断板の案内', (231,960,335), 254, (.33,.26,1)),
    ('LE2', '左刃の軸受', (579,719,397), 166, (1,.13,.25)),
    ('LR1', '肩の旋回軸と指標', (352,1156,158), 174, (.17,.55,1)),
    ('LR3', '手首外側の固定爪', (628,954,648), 210, (1,.35,.5)),
]
ctx=gl.create_standalone_context()
print(ctx.info['GL_RENDERER'])
shader=ctx.program(vertex_shader="""#version 330
uniform mat4 view;
in vec3 p,n; out vec3 N;
void main(){gl_Position=view*vec4(p,1.0);N=n;}""",
fragment_shader="""#version 330
in vec3 N; uniform vec3 rgb, eye; out vec4 color;
void main(){
 vec3 normal=normalize(N);
 vec3 light=normalize(eye+vec3(-.58,1.,.38));
 float lambert=max(0.,dot(normal,light));
 float rim=pow(1.-abs(dot(normal,eye)),2.);
 float spec=pow(max(0.,dot(normal,normalize(light+eye))),30.);
 color=vec4(rgb*(.64+.34*lambert)*(1.-.4*rim)+.15*spec,1.);
}""")
edge=344
fb=ctx.simple_framebuffer((edge*2,edge*2),components=4,samples=4)
flat=ctx.simple_framebuffer(fb.size,components=4)
ctx.enable(gl.DEPTH_TEST)


def crop(path,centre,span,eye):
    asset=File(path)
    d=unit(np.asarray(eye))
    mat=np.eye(4)
    mat[:3,:3]=np.diag([2/span,2/span,-.00038])@basis(d)
    mat[:3,3]=-mat[:3,:3]@centre
    shader['view'].write(mat.T.astype('f').tobytes())
    shader['eye'].value=tuple(d)
    fb.use()
    fb.clear(.88,.91,.93,1)
    for mesh in asset.doc['meshes']:
        for pr in mesh['primitives']:
            attrs=pr['attributes']
            p=asset.get(attrs['POSITION'])*1000
            normals=asset.get(attrs['NORMAL'])
            rgba=asset.doc['materials'][pr['material']]['pbrMetallicRoughness']['baseColorFactor']
            shader['rgb'].value=tuple(np.asarray(rgba[:3])**.455)
            buf=ctx.buffer(np.c_[p,normals].astype('f'))
            idx=ctx.buffer(asset.get(pr['indices']).astype('u4'))
            vao=ctx.vertex_array(shader,[(buf,'3f 3f','p','n')],idx)
            vao.render()
            vao.release()
            idx.release()
            buf.release()
    ctx.copy_framebuffer(flat,fb)
    return Image.frombytes('RGB',flat.size,flat.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((edge,edge),Image.Resampling.LANCZOS)


def font(x):
    return ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',x)


ink='#132a41'
aqua='#066f70'
page=Image.new('RGB',(1492,1684),'#f3f6f8')
draw=ImageDraw.Draw(page)
draw.text((34,18),'武装形態  /  支点と摺動部',ink,font(31))
draw.text((1458,40),'WIP 17     /     VRM     +     R3     /     BIND POSE',aqua,font(19),anchor='rm')
for i,(n,detail,centre,span,eye) in enumerate(panels):
    x=34+(i//4)*728
    y=85+(i%4)*394
    original=packet(n)
    dest=here/tag(n)/original.name
    rec=json.loads((dest.parent/'details.json').read_bytes())
    assert digest(original)==rec['source'] and digest(dest)==rec['result']
    draw.text((x,y),tag(n)+'    '+detail,ink,font(18))
    draw.text((x+edge,y+15),'元',ink,font(16),anchor='rm')
    draw.text((x+edge*2+8,y+15),'R3',aqua,font(16),anchor='rm')
    for j,file in enumerate((original,dest)):
        page.paste(crop(file,centre,span,eye),(x+j*(edge+8),y+35))
page.save(here/'closeups.png')
