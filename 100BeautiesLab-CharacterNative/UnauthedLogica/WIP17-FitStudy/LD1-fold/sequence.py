"""Render rigid armour from the WIP17 VRM on the GPU. No model data is written."""
from pathlib import Path
import json,sys,math
import numpy as np
from scipy.spatial.transform import Rotation
import moderngl as gl
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
z=here.parent/'Armed-27'
sys.path.insert(0,str(z/'Tools'))
from packet import File
base=z/'Models/755IU-LD1'
m=File(next(base.glob('*.vrm')))
links=json.loads((base/'service.json').read_bytes())['linkage']
parent={c:i for i,node in enumerate(m.nodes) for c in node.get('children',[])}
ib=m.get(m.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
def pose(name):
    a=next(x for x in m.doc['animations'] if x['name']==name)
    tr={}
    for h in a['channels']:
        tr[h['target']['node'], h['target']['path']]=m.get(a['samplers'][h['sampler']]['output'])
    world={};out={}
    for idx,j in enumerate(m.joints):
        node=m.nodes[j]
        mat=np.tile(np.eye(4),(145,1,1))
        mat[:,:3,3]=tr.get((j,'translation'),node.get('translation',[0]*3))
        if (j,'rotation') in tr:mat[:,:3,:3]=Rotation.from_quat(tr[j,'rotation']).as_matrix()
        world[j]=world.get(parent.get(j),np.eye(4))@mat
        out[node['name']]=world[j]@ib[idx]
    return out
def parts():
    for o in m.nodes:
        if 'mesh' not in o:continue
        for p in m.doc['meshes'][o['mesh']]['primitives']:
            a=p['attributes']
            key=m.nodes[m.joints[m.get(a['JOINTS_0'])[0,0]]]['name']
            yield key,m.get(a['POSITION']),m.get(a['NORMAL']),m.get(p['indices']),p['material']

ctx=gl.create_standalone_context()
print(ctx.info['GL_RENDERER'])
program=ctx.program(vertex_shader="""#version 330
uniform mat4 view,model;
in vec3 p,n; out vec3 N;
void main(){gl_Position=view*model*vec4(p,1.0);N=mat3(model)*n;}""",
fragment_shader="""#version 330
in vec3 N; uniform vec3 rgb; out vec4 color;
void main(){vec3 normal=normalize(N);float light=.74+.26*dot(normal,normalize(vec3(.45,1.,.5)));
float rim=pow(1.-abs(dot(normal,normalize(vec3(.63,.36,.69)))),2.);
float spec=pow(max(0.,dot(normal,normalize(vec3(.5,.75,.44)))),18.);
color=vec4(rgb*light*(1.-.25*rim)+.14*spec,1.0);}""")
assets=[]
for name,v,n,idx,mat in parts():
    col=np.array(m.doc['materials'][mat]['pbrMetallicRoughness']['baseColorFactor'][:3])**.455
    buf=ctx.buffer(np.c_[v,n].astype('f'))
    vao=ctx.vertex_array(program,[(buf,'3f 3f','p','n')],ctx.buffer(idx.astype('u4')))
    assets.append((name,vao,col))
def font(size,b=True):
    return ImageFont.truetype('C:/Windows/Fonts/'+('meiryob.ttc' if b else 'meiryo.ttc'),size)
ink='#172f44'
teal='#007972'
coral='#c34820'
cool='#426cb6'
bg='#eff3f7'
def unit(v):return v/np.linalg.norm(v)
def camera(eye):
    d=unit(np.array(eye))
    u=unit(np.cross([0,1,0],d))
    return np.array([u,np.cross(d,u),-d])
def mat4(r,center,span):
    v=np.eye(4)
    v[:3,:3]=np.diag([2/span,2/span,.28])@r
    v[:3,3]=-v[:3,:3]@center
    return v
canvas=640
fb=ctx.simple_framebuffer((canvas*2,canvas*2),components=4,samples=4)
flat=ctx.simple_framebuffer(fb.size,components=4)
ctx.enable(gl.DEPTH_TEST)
eye=camera([-.84,.5,.8])
ctr=np.array([0,.735,.095])
view=mat4(eye,ctr,1.88)
program['view'].write(view.T.astype('f').tobytes())
def draw(p,f,prev):
    fb.use()
    fb.clear(239/255,243/255,247/255,1.)
    for k,vao,col in assets:
        moving=np.abs(p[k][prev:f+1]-p[k][prev]).max()>.0001
        if k.startswith('Rail'):colour=[.01,.83,.7]
        elif k in ('Core','BaseRail','SlideA','SlideB','Tray'):colour=.48*col+[.18,.28,.48]
        elif moving:colour=col*.46+[.56,.235,.05]
        else:colour=col*.87+[.07,.095,.115]
        program['model'].write(p[k][f].T.astype('f').tobytes())
        program['rgb'].value=tuple(colour)
        vao.render()
    ctx.copy_framebuffer(flat,fb)
    panel=Image.frombytes('RGB',flat.size,flat.read(components=3,alignment=1)).transpose(Image.Transpose.FLIP_TOP_BOTTOM).resize((canvas,canvas),Image.Resampling.LANCZOS)
    dr=ImageDraw.Draw(panel)
    def project(v):
        a,b=(view@np.r_[v,1])[:2]
        return (round(canvas/2*(1+a)),round(canvas/2*(1-b)))
    def ring(x,y,r,color):
        dr.ellipse((x-r,y-r,x+r,y+r),fill=color,outline='white',width=2)
    for link in links:
        ends=[project((p[k][f]@np.r_[a,1])[:3]) for k,a in zip(link['pair'],link['anchors'])]
        dr.line(ends,fill='#056d6b',width=3)
        for x,y in ends:ring(x,y,5,teal)
    return panel
def sheet(mode):
    twin=mode=='ToTwin'
    p=pose(mode)
    frames=[1,36,47,62,73,91,111,145]
    stages=['装甲を保持','コアを送り出す','肩と腰を外へ','左右に開く','脛と覆いを返す','握りと帯を寄せる','左右の位置を決める' if twin else '左右を中央へ','左右の留め具を閉じる' if twin else '中央で留め具を閉じる']
    W,H=2740,1840
    page=Image.new('RGB',(W,H),'white')
    g=ImageDraw.Draw(page)
    def label(x,y,s,size,color=ink,b=True):
        g.text((x,y),s,font=font(size,b),fill=color,anchor='lt')
    label(54,38,'755IU   /   LD1      +      '+('02    TWO HANDS' if twin else '01    SINGLE ASSEMBLY'),29,teal)
    label(52,95,'二丁へ折り畳む' if twin else 'ガトリング砲へ折り畳む',53)
    label(1390,58,'動いた装甲',29,coral)
    label(1640,58,'レールと取付点',29,teal)
    label(1975,58,'コアと受け台',29,cool)
    label(2350,58,'24 fps   /   WIP 17',27)
    label(1390,117,'前の場面からの変化を表示。全場面で視点と縮尺は共通。',26,ink,False)
    for i,f in enumerate(frames):
        x=52+665*(i%4);y=195+750*(i//4)
        panel=draw(p,f-1,frames[max(0,i-1)]-1)
        page.paste(panel,(x,y))
        label(x+16,y+16,'%02d'%(i+1),30)
        label(x+507,y+18,'F%03d'%f,26,teal)
        label(x+8,y+665,stages[i],30)
    g.line((54,1690,2687,1690),fill='#cad6e2',width=2)
    label(54,1726,'検討中',27,coral)
    label(196,1726,'左右の渡しと手への固定は未実装。緑の線は取付点間を結ぶ透視表示。青のコアは受け渡し位置に残る。',26,ink,False)
    label(54,1783,'WIP17    /    ARMOURED BODY     ·     '+mode+'     /     145 FRAMES     ·     ORTHOGRAPHIC     /     1.88 m',19,teal)
    page.save(here/(mode+'.png'),compress_level=3)
if __name__=='__main__':
    for mode in ('ToGatling','ToTwin'):sheet(mode)
