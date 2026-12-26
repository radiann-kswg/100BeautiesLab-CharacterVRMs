"""Pose the installed 27 armed VRM files. Compare visible surfaces, including motion within an unchanged outline."""
import sys,json,hashlib,math
from pathlib import Path
import numpy as np, moderngl as gl
from scipy.spatial.transform import Rotation
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
src=here.parents[2]
sys.path.insert(0,str(here.parents[1]/'Armed-27/Tools'))
from packet import File
assets=src.parents[1]/'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica'
out=here/'Review'
ctx=gl.create_standalone_context(require=430)
ctx.enable(gl.DEPTH_TEST)
prog=ctx.program(vertex_shader="""#version 430
layout(std430,binding=0) readonly buffer Bones {mat4 pose[];};
uniform mat3 view;
uniform vec3 offset;
uniform float span;
in vec4 pos;
in vec3 normal,base;
out vec3 N,C;
void main(){
    mat4 p=pose[int(pos.w)];
    vec3 v=view*(p*vec4(pos.xyz,1.)).xyz-offset;
    gl_Position=vec4(v.xy*2./span,-.25*v.z,1.);
    N=view*mat3(p)*normal;
    C=base;
}""",fragment_shader="""#version 430
in vec3 N,C;
out vec4 color;
void main(){
    vec3 n=normalize(N),l=normalize(vec3(-.52,1,.62));
    float lam=max(0.,dot(n,l)), f=pow(1.-min(abs(n.z),1.),3.);
    float s=pow(max(0.,dot(n,normalize(l+vec3(0,0,1)))),38.);
    color=vec4(C*(.7+.35*lam-.23*f)+.11*s,1.);
}""")
def fbo(size,samples=0):return ctx.simple_framebuffer((size,size),components=4,samples=samples)
small=fbo(240);big=fbo(720,4);resolved=fbo(720)
def basis(az,el):
    a,b=np.deg2rad([az,el])
    z=np.array([np.sin(a)*np.cos(b),np.sin(b),np.cos(a)*np.cos(b)])
    x=np.array([np.cos(a),0,-np.sin(a)])
    return np.stack((x,np.cross(z,x),z))
views=[basis(0,0),basis(37,14),basis(90,0)]
def poses(m,clip):
    parent={c:i for i,node in enumerate(m.nodes) for c in node.get('children',[])}
    count=max(len(m.get(s['input'])) for s in clip['samplers'])
    tr={}
    for channel in clip['channels']:
        t=channel['target'];sampler=clip['samplers'][channel['sampler']]
        data=m.get(sampler['output'])
        assert t['path'] in ['translation','rotation'] and len(data) in (1,count)
        tr[t['node'],t['path']]=data
    world={}
    def transform(i):
        if i in world:return world[i]
        o=m.nodes[i];v=np.tile(np.eye(4),(count,1,1))
        assert np.allclose(o.get('scale',1),1) and 'matrix' not in o
        v[:,:3,3]=tr.get((i,'translation'),o.get('translation',[0]*3))
        r=tr.get((i,'rotation'),o.get('rotation',[0,0,0,1]))
        v[:,:3,:3]=Rotation.from_quat(r).as_matrix()
        world[i]=transform(parent[i])@v if i in parent else v
        return world[i]
    ib=m.get(m.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    return np.stack([transform(j) for j in m.joints],1)@ib

def render(path,n):
    m=File(path)
    clip,=[c for c in m.doc['animations'] if c['name'].endswith('Cycle')]
    x=poses(m,clip)
    data=[];idx=[];start=0
    for mesh in m.doc['meshes']:
        for p in mesh['primitives']:
            a=p['attributes'];v=m.get(a['POSITION'])
            assert np.allclose(m.get(a['WEIGHTS_0'])[:,0],1)
            rgb=m.doc['materials'][p['material']]['pbrMetallicRoughness']['baseColorFactor'][:3]
            data.append(np.c_[v,m.get(a['JOINTS_0'])[:,0],m.get(a['NORMAL']),np.tile(np.power(rgb,.455),(len(v),1))])
            idx.append(m.get(p['indices']).ravel()+np.uint32(start));start+=len(v)
    vec=np.vstack(data).astype('f4')
    joints=vec[:,3].astype(int)
    corners=[];ji=[]
    for j in np.unique(joints):
        v=vec[joints==j,:3]
        corners.extend(np.where(np.indices((2,2,2)).reshape(3,8).T,v.min(0),v.max(0)))
        ji.extend([j]*8)
    points=(x[:,ji,:3]@np.c_[corners,np.ones(len(ji))][None,:,:,None])[...,0].reshape(-1,3)
    # One conservative camera per direction for all frames. Project all eight
    # corners of every moving joint's AABB. Retain one scale across directions.
    ranges=[points@V.T for V in views]
    centres=[(q.min(0)+q.max(0))*.5 for q in ranges]
    span=max(np.ptp(q[:,:2],axis=0).max() for q in ranges)*1.06
    bones=ctx.buffer(reserve=x.shape[1]*64);bones.bind_to_storage_buffer(0)
    vb=ctx.buffer(vec);ib=ctx.buffer(np.concatenate(idx).astype('u4'))
    vao=ctx.vertex_array(prog,[(vb,'4f 3f 3f','pos','normal','base')],ib)
    prog['span'].value=float(span)
    def capture(f,d,large=False):
        b=big if large else small
        b.use();b.clear(.871,.906,.923,0.)
        bones.write(x[f].transpose(0,2,1).astype('f4').tobytes())
        prog['view'].write(views[d].T.astype('f4').tobytes());prog['offset'].value=tuple(centres[d])
        vao.render()
        if large:
            ctx.copy_framebuffer(resolved,b)
            pic=Image.frombytes('RGBA',b.size,resolved.read(components=4)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            return pic.convert('RGB').resize((364,364),Image.Resampling.LANCZOS),pic.getchannel('A').resize((216,216),Image.Resampling.LANCZOS)
        return np.frombuffer(b.read(components=4),'u1').reshape(240,240,4)
    changes=[]
    for d in range(3):
        ref=capture(0,d).astype('i2')
        scores=[]
        for f in range(len(x)):
            q=capture(f,d)
            assert not q[[0,-1],:,3].any() and not q[:,[0,-1],3].any()
            moving=(np.abs(q-ref).max(2)>30)
            scores.append(moving.sum()/((q[:,:,3]>0)|(ref[:,:,3]>0)).sum())
        changes.append(scores)
    rank=np.array(changes)
    f=int(rank.mean(0).argmax())
    img=Image.new('RGB',(1108,1060),'#f3f6f8');draw=ImageDraw.Draw(img)
    font=ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',21)
    for j,t in enumerate([0,f]):
        y=j*406
        draw.text((10,y+4),n+'    /    '+clip['name']+'   F'+str(t+1),font=font,fill='#172b43')
        draw.text((1100,y+4),('基準姿勢' if not j else '変化画素    '+'     '.join(f'{v*100:.1f}%' for v in rank[:,t])),font=font,anchor='ra',fill='#126b60')
        for d in range(3):
            rgb,alpha=capture(t,d,True)
            img.paste(rgb,(4+d*368,y+37))
            if not j:img.paste('#182736',(78+d*368,830,294+d*368,1046),alpha)
    img.save(out/(n+'.png'))
    for buf in (vao,vb,ib,bones):buf.release()
    print(n,clip['name'],len(x),f+1,(100*rank[:,f]).round(2),flush=True)
    return dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest(),clip=clip['name'],frames=len(x),selected=f+1,
                spanMetres=round(float(span),5),atSelected=rank[:,f].round(6).tolist(),byView=rank.round(6).tolist())
if __name__=='__main__':
    out.mkdir(parents=True,exist_ok=True)
    report={}
    for p in sorted(assets.glob('*/Armed/*/*.vrm')):
        n=p.parent.name[6:]
        if sys.argv[1:] and n not in sys.argv[1:]:continue
        if n=='LD1':
            p,=(here.parents[1]/'LD1-fold/Swivel/755IU-LD1').glob('*.vrm')
        report[n]=render(p,n)
    if not sys.argv[1:]:
        assert len(report)==27
        (out/'review.json').write_text(json.dumps(dict(gpu=ctx.info['GL_RENDERER'],views=['front','37deg','side'],units=report),indent=1)+'\n',encoding='utf8',newline='\n')
