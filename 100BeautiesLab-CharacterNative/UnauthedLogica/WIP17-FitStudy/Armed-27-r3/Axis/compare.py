"""Comparison photographs from the actual packet vertices, same cameras, no paint-over."""
from axis import *
from PIL import Image, ImageFont, ImageDraw
import moderngl as gl

VIEWS={
 '00': [(594,978,330),(.67,.1,1),527,'反転環と対向位置印'],
 '05': [(377,1108,-154),(.72,.36,1),310,'左右3軸の翼根'],
 '06B': [(564,896,901),(.93,.55,.07),472,'後退部の肩と案内'],
 '06': [(490,285,598),(1,.12,.12),485,'六輪の軸受'],
 '07': [(514,1172,600),(.64,1,.17),609,'並進の案内と横梁'],
 '11': [(0,896,560),(.56,.28,1),426,'120°ごとの固定環'],
 '82': [(-695,758,426),(-1,.17,.6),430,'桁上げの案内と指標'],
 '89': [(-67,1100,435),(-.58,.37,1),469,'独立した16口の受け'],
 '93': [(0,807,456),(.12,.22,1),451,'45°ごとの外周目盛'],
 '189': [(338,1170,530),(.56,.03,.75),211,'開度の位置印'],
 '225': [(265,1282,-350),(1,.38,-.34),345,'搬送帯の折り返し'],
 '273': [(430,1353,529),(.36,.16,1),492,'中空軸と共通バーの案内']
}
ctx=gl.create_standalone_context()
print(ctx.info['GL_RENDERER'])
size=432
fb=ctx.simple_framebuffer((size*2,size*2),components=4)
ctx.enable(gl.DEPTH_TEST|gl.CULL_FACE)
program=ctx.program(vertex_shader="""#version 330
uniform mat4 view;
in vec3 pos,nor; out vec3 normal;
void main(){gl_Position=view*vec4(pos,1.);normal=nor;}""",
fragment_shader="""#version 330
in vec3 normal;uniform vec3 base;uniform vec3 eye;out vec4 outputColor;
void main(){
 vec3 n=normalize(normal);
 vec3 key=normalize(eye*0.46+vec3(.31,.79,.44));
 float d=.57+.28*max(0.,dot(n,key))+.26*max(0.,dot(n,eye));
 float rim=pow(1.-abs(dot(n,eye)),3.);
 float spec=.17*pow(max(0.,dot(n,normalize(key+eye))),26.);
 outputColor=vec4(base*d*(1.-.24*rim)+spec,1.);
}""")
def photo(n,new):
    p,eye,span,_=VIEWS[n]
    if n=='06B': n='06'
    d=unit(np.array(eye));x=unit(np.cross(Y,d));y=np.cross(d,x)
    mat=np.eye(4)
    mat[:3,:3]=np.diag((2000/span,2000/span,.22))@np.stack([x,y,-d])
    mat[:3,3]=-mat[:3,:3]@np.array(p)*.001
    program['eye'].value=tuple(d)
    program['view'].write(mat.T.astype('f').tobytes())
    fb.use()
    fb.clear(.91,.934,.958,1.)
    m=File(next(((here if (here/tag(n)).is_dir() else cache/'axis')/tag(n)).glob('*.vrm')) if new else packet(n))
    for mesh in m.doc['meshes']:
        for a in mesh['primitives']:
            attr=a['attributes']
            pos=m.get(attr['POSITION']);nor=m.get(attr['NORMAL'])
            c=m.doc['materials'][a['material']]['pbrMetallicRoughness']['baseColorFactor'][:3]
            program['base'].value=tuple(np.asarray(c)**.454)
            v=ctx.buffer(np.c_[pos,nor].astype('f'))
            i=ctx.buffer(m.get(a['indices']).astype('u4'))
            vao=ctx.vertex_array(program,[(v,'3f 3f','pos','nor')],i)
            vao.render()
            vao.release();v.release();i.release()
    return Image.frombytes('RGB',fb.size,fb.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((size,size),Image.Resampling.LANCZOS)
def font(n):return ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',n)
if __name__=='__main__':
    page=Image.new('RGB',(1920,176+6*(size+104)),'white')
    dr=ImageDraw.Draw(page)
    dr.text((64,38),'7274    /    武装姿の可動部',font=font(46),fill='#183347')
    dr.text((64,110),'11機のVRM　　各組の左は従来版、右は今回の試作。同じ視点と倍率で比較。',font=font(24),fill='#36716f')
    for j,n in enumerate(allnum+['06B']):
        x=64+(j%2)*925;y=178+(j//2)*(size+101)
        dr.text((x,y),n.replace('06B','06')+'    '+VIEWS[n][3],font=font(27),fill='#183347')
        for k in [0,1]:
            left=x+(size+8)*k
            page.paste(photo(n,k),(left,y+48))
    page.save(here/'comparison.png',compress_level=4)
