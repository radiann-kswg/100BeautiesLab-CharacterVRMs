"""GPU contact sheets from the deployed normal VRMs and selected/deployed armed VRMs.

At repo root run pairs.py [00 ID1 ...] [--armed path/to/one/armed.vrm].
Omit identifiers to rebuild all 27 sheets. A single-path override needs one identifier.
"""
from pathlib import Path
import argparse,json,sys
import numpy as np
sys.dont_write_bytecode=True
dest=Path(__file__).resolve().parent
st=dest.parent
sys.path.insert(0,str(st))
from review import ctx,gl,basis,poses,File,assets,Image,ImageDraw,ImageFont
from packet import digest,tag
repo=assets.parents[2]
review=json.loads((st/'Review/review.json').read_bytes())['units']

# Each vertex has exactly one influencing joint. Project the full geometry on GPU
# before computing bounds, including geometry that falls outside the old square crop.
transform=ctx.compute_shader("""#version 430
layout(local_size_x=128) in;
layout(std430,binding=0) readonly buffer Raw {vec4 bindData[];};
layout(std430,binding=1) readonly buffer Bones {mat4 bone[];};
layout(std430,binding=2) writeonly buffer Posed {vec4 result[];};
uniform mat3 view;
uniform uint count;
void main() {
    uint i=gl_GlobalInvocationID.x;
    if(i>=count)return;
    vec4 p=bindData[2*i], n=bindData[2*i+1];
    mat4 t=bone[int(p.w)];
    result[2*i]=vec4(view*(t*vec4(p.xyz,1.)).xyz,n.w);
    result[2*i+1]=vec4(view*mat3(t)*n.xyz,1);
}""")
surface=ctx.program(vertex_shader="""#version 430
layout(std430,binding=3) readonly buffer Materials {vec4 palette[];};
in vec4 place;
in vec4 normal;
uniform vec3 center;
uniform vec2 factor;
out vec3 N;
flat out vec4 albedo;
flat out vec3 emission;
void main(){
    vec3 p=place.xyz-center;
    gl_Position=vec4(factor*p.xy,-p.z*.25,1.);
    N=normal.xyz;
    int m=int(place.w);
    albedo=palette[2*m]; emission=palette[2*m+1].rgb;
}""",fragment_shader="""#version 430
in vec3 N;
flat in vec4 albedo;
flat in vec3 emission;
out vec4 color;
void main(){
    vec3 n=normalize(N),l=normalize(vec3(-.54,1,.73));
    float d=max(0.,dot(n,l)), rim=pow(1.-min(abs(n.z),1.),3.);
    float s=pow(max(0.,dot(n,normalize(l+vec3(0,0,1)))),38.);
    vec3 rgb=pow(max(vec3(0.),albedo.rgb),vec3(.455))*(.67+.4*d-.22*rim);
    color=vec4(rgb+s*.14+sqrt(max(vec3(0.),emission)),albedo.a);
}""")
post=ctx.program(vertex_shader="""#version 430
out vec2 uv;
void main(){
    vec2 xy=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
    uv=xy;gl_Position=vec4(2.*xy-1.,0.,1.);
}""",fragment_shader="""#version 430
in vec2 uv;
uniform sampler2D photo;
uniform sampler2D depth;
uniform vec2 pixel;
uniform float scale;
out vec4 color;
void main(){
    vec3 rgb=texture(photo,uv).rgb;
    float z=texture(depth,uv).r;
    if(z>=.999){color=vec4(rgb,1.);return;}
    float occ=0.,edge=0.;
    for(int i=1;i<=20;i++){
        float a=i*2.399963;
        float radius=1.5+.06*i*i;
        float near=texture(depth,uv+vec2(sin(a),cos(a))*radius*pixel).r;
        float gap=(z-near)*scale;
        occ+=smoothstep(1.,5.+radius*.35,gap)*(1.-smoothstep(58.,130.,gap));
        if(i<=6)edge+=smoothstep(20.,70.,gap);
    }
    color=vec4(rgb*max(.53,1.-.023*occ-.037*edge),1.);
}""")
screen=ctx.vertex_array(post,[])
post['photo'].value=0
post['depth'].value=1

class Capture:
    def __init__(self,path,armed):
        self.path=path
        self.m=m=File(path)
        self.armed=armed
        self.light=None
        self.info={'source':path.relative_to(repo).as_posix(),'sha256':digest(path)}
        if armed:
            light,=path.parent.glob('*-lights.json')
            self.light=json.loads(light.read_bytes())
            self.info['lightsSHA256']=digest(light)
        self.mats=m.doc['materials']
        arrays=[];faces=[[],[]];offset=0
        for mesh in m.doc['meshes']:
            for p in mesh['primitives']:
                a=p['attributes']
                assert np.all(m.get(a['WEIGHTS_0'])==[1,0,0,0])
                v=m.get(a['POSITION']);j=m.get(a['JOINTS_0'])[:,0]
                c=p['material']
                arrays.append(np.column_stack((v,j,m.get(a['NORMAL']),np.full(len(v),c,'f4'))))
                ids=m.get(p['indices']).reshape(-1,3).astype('u4')+offset
                faces[self.mats[c].get('alphaMode')=='BLEND'].append(ids)
                offset+=len(v)
        self.count=offset
        self.trans=np.vstack(faces[1]) if faces[1] else None
        self.raw=ctx.buffer(np.vstack(arrays).astype('f4'))
        self.skin=ctx.buffer(reserve=len(m.joints)*64)
        self.ib=ctx.buffer(np.vstack(faces[0]).astype('u4'))
        self.raw.bind_to_storage_buffer(0)
        self.skin.bind_to_storage_buffer(1)

    def palette(self,frame):
        rows=[]
        for mat in self.mats:
            color=mat['pbrMetallicRoughness'].get('baseColorFactor',[1.,1.,1.,1.]).copy()
            if mat.get('alphaMode')!='BLEND':color[3]=1.
            rows.append([color,mat.get('emissiveFactor',[0.,0.,0.])+[1.]])
        rows=np.array(rows,dtype='f4')
        active={}
        if self.light:
            for name,w in zip(self.light['expressions'],self.light['weights'][frame-1]):
                if not w:continue
                active[name]=w
                exp=self.m.doc['extensions']['VRMC_vrm']['expressions']['custom'][name]
                for bind in exp['materialColorBinds']:
                    key={'color':0,'emissionColor':1}[bind['type']]
                    target=np.array(bind['targetValue'])
                    row=rows[bind['material'],key,:len(target)]
                    row+=w*(target-row)
        return ctx.buffer(rows),active

    def project(self,matrix,angles):
        buf=ctx.buffer(reserve=self.count*32)
        buf.bind_to_storage_buffer(2)
        self.skin.write(matrix.transpose(0,2,1).astype('f4').tobytes())
        transform['view'].write(basis(*angles).T.astype('f4').tobytes())
        transform['count'].value=self.count
        transform.run((self.count+127)//128)
        ctx.memory_barrier()
        xyz=np.frombuffer(buf.read(),'f4').reshape(-1,8)[:,:3]
        assert np.isfinite(xyz).all()
        return buf,xyz

    def draw(self,frame,buf,xyz,size,center,spans):
        # Render at twice display resolution. Transparent surfaces depth-test
        # against the entire opaque mesh, then blend from back to front.
        dims=tuple(i*2 for i in size)
        color=ctx.texture(dims,4)
        depth=ctx.depth_texture(dims)
        depth.compare_func=''
        depth.repeat_x=depth.repeat_y=False
        depth.filter=(gl.NEAREST,gl.NEAREST)
        target=ctx.framebuffer([color],depth)
        result=ctx.simple_framebuffer(dims,components=4)
        palette,active=self.palette(frame)
        palette.bind_to_storage_buffer(3)
        target.use()
        target.clear(.91,.934,.948,1.)
        ctx.enable_only(gl.DEPTH_TEST)
        surface['center'].value=tuple(center)
        surface['factor'].value=tuple(2./spans)
        vao=ctx.vertex_array(surface,[(buf,'4f 4f','place','normal')],self.ib)
        vao.render()
        vao.release()
        if self.trans is not None:
            ctx.enable(gl.BLEND)
            ctx.blend_func=gl.SRC_ALPHA,gl.ONE_MINUS_SRC_ALPHA
            target.depth_mask=False
            order=np.argsort(xyz[:,2][self.trans].mean(1))
            ib=ctx.buffer(self.trans[order])
            vao=ctx.vertex_array(surface,[(buf,'4f 4f','place','normal')],ib)
            vao.render()
            vao.release();ib.release()
            target.depth_mask=True
        ctx.disable(gl.BLEND|gl.DEPTH_TEST)
        result.use()
        color.use(0);depth.use(1)
        post['pixel'].value=tuple(1./np.array(dims))
        post['scale'].value=8.*dims[0]/spans[0]
        screen.render(vertices=3)
        im=Image.frombytes('RGB',dims,result.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        for b in (result,target,depth,color,buf,palette):b.release()
        return im.resize(size,Image.Resampling.LANCZOS),active

    def group(self,n):
        key=review[n]['clip'] if self.armed else 'CoreDeploy'
        clip,=[c for c in self.m.doc['animations'] if c['name']==key]
        x=poses(self.m,clip)
        if self.armed:
            # Keep the full paired stance in the same fixed camera. Prefer an
            # active light or unobscured station when geometry alone is ambiguous.
            f={'ID1':187,'LR3':70,'280':5,'89':93,'14':80}.get(n,review[n]['selected'])
            angle={'06':(0,20),'27':(35,20),'280':(0,9),'LR3':(30,14),
                   '00':(45,0),'07':(68,7),'124':(60,20),'14':(135,15),
                   'ID1':(15,20),'LD1':(25,20),'82':(-45,20)}.get(n,(30,15))
            shots=[(1,angle),(f,angle)]
            size=(789,634)
        else:
            middle={'182':176,'382':176,'181':192,'381':192,'30':157,'225':157}.get(n,163)
            shots=[(118,(31,16)),(middle,(31,16)),(205,(16,42))]
            size=(520,530)
        rows=[self.project(x[f-1],a) for f,a in shots]
        bounds=np.array([[p.min(0),p.max(0)] for _,p in rows])
        lo,hi=bounds[:,0].min(0),bounds[:,1].max(0)
        centers=bounds.mean(1)
        if self.armed:centers[:]=(hi+lo)*.5
        half=np.abs(bounds-centers[:,None,:]).max((0,1))
        scale=float(np.max(2.*half[:2]/size)*1.10)
        span=scale*np.array(size)
        assert np.max(half[:2]*2/span)<.92 and half[2]<4.
        self.info.update(clip=key,frames=len(x),mmPerPixel=round(scale*1000,6),shots=[])
        images=[]
        for i,(fr,angles) in enumerate(shots):
            im,lights=self.draw(fr,*rows[i],size,centers[i],span)
            images.append(im)
            margin=(size/np.array([2.,2.])-np.abs(bounds[i,:,:2]-centers[i,:2]).max(0)/scale)
            self.info['shots'].append(dict(frame=fr,azElDegrees=angles,marginPx=margin.round(2).tolist(),active=lights))
        for b in (self.raw,self.skin,self.ib):b.release()
        return images,self.info

def sheet(n,armed=None):
    key=tag(n)
    src,=assets.glob('*/Normal/'+key+'/*.vrm')
    normal,ni=Capture(src,False).group(n)
    if armed is None:
        folder=st/'Selected'/key
        if list(folder.glob('*.vrm')):armed,=folder.glob('*.vrm')
        else:armed,=assets.glob('*/Armed/'+key+'/*.vrm')
    assert armed.name.startswith(key+'-')
    action,ai=Capture(armed,True).group(n)
    paper='#f9fbfc';ink='#173041';teal='#116766'
    page=Image.new('RGB',(1668,1548),paper)
    d=ImageDraw.Draw(page)
    def label(x,y,text,px,color=ink,anchor='lm'):
        font=ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',px)
        d.text((x,y),text,font=font,fill=color,anchor=anchor)
    def ruler(info,y,length):
        width=round(length/info['mmPerPixel'])
        d.line((1630-width,y,1630,y),teal,3)
        for x in (1630-width,1630):d.line((x,y-6,x,y+6),teal,3)
        label(1610-width,y,str(length)+' mm',21,teal,'rm')
    edition='配置版' if assets in armed.parents else '試作版'
    label(36,49,key.replace('755IU-','755IU.'),45)
    label(1632,48,'通常　配置版　　　武装　'+edition,24,teal,'rm')
    d.line((36,89,1632,89),'#b8cdd2',2)
    label(36,126,'通常姿　／　コアモードへの収納',29)
    ruler(ni,126,100)
    for i,title in enumerate(('展開','収納途中','コアモード')):
        x=36+i*538
        page.paste(normal[i],(x,163))
        label(x+15,726,title,24)
        label(x+505,726,'F'+str(ni['shots'][i]['frame']),23,teal,'rm')
    label(36,803,'武装姿　／　'+ai['clip'],29)
    ruler(ai,803,250)
    for i,title in enumerate(('待機','動作')):
        x=36+i*807
        page.paste(action[i],(x,839))
        label(x+15,1503,title,24)
        label(x+774,1503,'F'+str(ai['shots'][i]['frame']),23,teal,'rm')
    page.save(dest/(n+'.png'),compress_level=3)
    record=dict(unit=key,gpu=ctx.info['GL_RENDERER'],normal=ni,armed=ai)
    (dest/(n+'.json')).write_text(json.dumps(record,indent=1)+'\n',encoding='utf8')
    print(n,edition,ai['clip'],ai['shots'][1]['frame'],ai['sha256'][:8],flush=True)

if __name__=='__main__':
    opt=argparse.ArgumentParser()
    opt.add_argument('units',nargs='*')
    opt.add_argument('--armed',type=Path)
    args=opt.parse_args()
    if args.armed:
        assert len(args.units)==1
        args.armed=args.armed.resolve()
    print(ctx.info['GL_RENDERER'],flush=True)
    for n in args.units or review:
        assert n in review,n
        sheet(n,args.armed)
