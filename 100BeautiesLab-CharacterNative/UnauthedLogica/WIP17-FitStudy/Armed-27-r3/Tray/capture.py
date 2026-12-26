"""Matched GPU views of the real F88 tray and core. No stand-in geometry."""
from validate import *
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0,str(cache/'round2/deps'))
import moderngl as gl

ctx=gl.create_standalone_context()
print(ctx.info['GL_RENDERER'])
program=ctx.program(vertex_shader="""#version 330
uniform mat4 view;
in vec3 p,n;
out vec3 N;
void main(){gl_Position=view*vec4(p,1.);N=n;}""",
fragment_shader="""#version 330
in vec3 N;
uniform vec3 rgb,eye;
uniform int solid;
out vec4 frag;
void main(){
 vec3 n=normalize(N);
 vec3 key=normalize(eye*.75+vec3(-.26,1.,.7));
 float diffuse=max(0.,dot(n,key));
 float fresnel=pow(1.-abs(dot(n,eye)),2.);
 float spec=pow(max(0.,dot(n,normalize(key+eye))),26.);
 vec3 color=rgb*(.62+.38*diffuse)*(1.-.33*fresnel)+.19*spec;
 frag=vec4(solid==0?color:vec3(.048,.096,.14),1.);
}""")
W,H=420,246
fb=ctx.simple_framebuffer((W*2,H*2),components=4,samples=4)
flat=ctx.simple_framebuffer(fb.size,components=4)
ctx.enable(gl.DEPTH_TEST|gl.CULL_FACE)


def unit(v):
    return v/np.linalg.norm(v)


def render(path,plate):
    d=File(path)
    T=frames(d)
    origin=T['Tray'][87,:3,3]+[0,plate,0]
    objects=[]
    for obj in d.nodes:
        if 'mesh' not in obj:continue
        for pr in d.doc['meshes'][obj['mesh']]['primitives']:
            a=pr['attributes']
            k=d.nodes[d.joints[d.get(a['JOINTS_0'])[0,0]]]['name']
            if k not in ('Tray','Core'):continue
            q=T[k][87]
            v=d.get(a['POSITION'])*1000@q[:3,:3].T+q[:3,3]
            normals=d.get(a['NORMAL'])@q[:3,:3].T
            rgb=d.doc['materials'][pr['material']]['pbrMetallicRoughness']['baseColorFactor'][:3]
            buf=ctx.buffer(np.c_[v,normals].astype('f'))
            idx=ctx.buffer(d.get(pr['indices']).astype('u4'))
            vao=ctx.vertex_array(program,[(buf,'3f 3f','p','n')],idx)
            objects.append((k,tuple(np.asarray(rgb)**.455),vao,buf,idx))
    def draw(view,field,offset,edges=False,only_tray=False):
        d=unit(np.array(view))
        x=unit(np.cross([0,1,0],d))
        mat=np.eye(4)
        mat[:3,:3]=np.diag([2/field,2*W/H/field,-.0015])@np.stack((x,np.cross(d,x),d))
        mat[:3,3]=-mat[:3,:3]@(origin+np.array([0,offset,0]))
        program['view'].write(mat.T.astype('f').tobytes())
        program['eye'].value=tuple(d)
        program['solid'].value=int(edges)
        fb.use()
        fb.clear(.87,.91,.94,1)
        for k,c,obj,_,_ in objects:
            if only_tray and k!='Tray': continue
            program['rgb'].value=c
            obj.render()
        ctx.copy_framebuffer(flat,fb)
        return Image.frombytes('RGB',flat.size,flat.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((W,H),Image.Resampling.LANCZOS)
    result=(draw((1,.024,.4),300,45),draw((1,.54,.32),518,24,only_tray=True),
            draw((1,.024,.4),300,45,edges=True))
    for _,_,vao,buf,idx in objects:
        vao.release()
        buf.release()
        idx.release()
    return result


def font(n):
    return ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',n)


if __name__=='__main__':
    stats=json.loads((here/'proof.json').read_bytes())
    page=Image.new('RGB',(1614,1610),'#f6f9fa')
    g=ImageDraw.Draw(page)
    dark='#163048'
    accent='#087674'
    g.text((34,20),'7274   /   内部コアの三点支持',dark,font(32))
    g.text((35,71),'CoreTray   F88    ・    台とコアのみを表示    ・    変更前後でカメラと倍率を統一    ・    高さと隙間は前 −X、前 ＋X、後ろの順  (mm)',accent,font(17))
    for x,t in [(34,'追加前'),(464,'三点支持'),(894,'台と受けのみ'),(1324,'輪郭  /  上が追加前')]:
        g.text((x,114),t,dark,font(18))
    for i,n in enumerate(heights):
        y=150+290*i
        src=source(n)
        dst=work/tag(n)/src.name
        rec=stats[tag(n)]
        assert digest(src)==rec['source'] and digest(dst)==rec['result']
        base=rec['seats'][0]['plate']
        a,_,before=render(src,base)
        b,c,after=render(dst,base)
        page.paste(a,(34,y))
        page.paste(b,(464,y))
        page.paste(c,(894,y))
        page.paste(before.resize((200,117),Image.Resampling.LANCZOS),(1338,y))
        page.paste(after.resize((200,117),Image.Resampling.LANCZOS),(1338,y+129))
        g.text((34,y+250),tag(n),dark,font(19))
        row='   /   '.join(f'{h:.2f}' for h in heights[n])
        g.text((464,y+252),row,accent,font(17))
        gaps='   /   '.join(f"{s['gap_mm']:.4f}" for s in rec['seats'])
        g.text((894,y+252),'隙間  (mm)     '+gaps,dark,font(17))
    page.save(here/'comparison.png')
