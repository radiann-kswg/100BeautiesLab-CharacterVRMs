"""Mechanical appearance studies from the original rig, in rest-pose millimetres.
Run at the repository root: python -B studio.py 07 [124 14 82]."""
import sys,json,runpy
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
from itertools import product
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'PairReview'))
from pairs import (Capture,ctx,gl,Image,ImageFont,ImageDraw,poses,repo,digest)

def unit(v):
    v=np.array(v,dtype=float)
    assert np.linalg.norm(v)>1e-5
    return v/np.linalg.norm(v)
class Study(Capture):
    def __init__(self,n):
        # Keep the reviewed source even when a newer VRM is selected or deployed.
        snapshot=root/n/'views.json'
        if snapshot.is_file():
            views=json.loads(snapshot.read_bytes())
            source=dict(views['variants']['base'],source=views['source'],clip=views['clip'])
        else:
            source=json.loads((root.parent/'PairReview'/(n+'.json')).read_bytes())['armed']
        super().__init__(repo/source['source'],True)
        assert self.info['sha256']==source['sha256'] and self.info['lightsSHA256']==source['lightsSHA256']
        self.n=n
        m=self.m
        self.bones=[m.nodes[k]['name'] for k in m.joints]
        self.colors=[c['name'] for c in self.mats]
        self.original={};self.extras=[];self.removed={}
        self.action=source['clip']
        for mesh in m.doc['meshes']:
            p,=mesh['primitives']
            a=p['attributes']
            j,=np.unique(m.get(a['JOINTS_0'])[:,0])
            name=mesh['name']
            assert name not in self.original
            self.original[name]=(self.bones[j],p['material'],m.get(a['POSITION']).astype(float)*1000,
                m.get(a['NORMAL']),m.get(p['indices']).reshape(-1,3).astype('i4'))

    def remove(self,name,mask=None):
        f=self.original[name][4]
        drop=np.ones(len(f),bool) if mask is None else np.asarray(mask,bool)
        assert drop.shape==(len(f),)
        self.removed[name]=self.removed.get(name,False)|drop

    def add(self,bone,mat,tris):
        if type(mat)==str:mat=self.colors.index(mat)
        assert bone in self.bones and 0<=mat<len(self.mats),(bone,mat)
        p=np.array(tris,dtype=float).reshape(-1,3,3)
        norm=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0]);size=np.linalg.norm(norm,axis=1)
        assert np.min(size)>.0001
        self.extras.append((bone,mat,p.reshape(-1,3),np.repeat(norm/size[:,None],3,axis=0),
                            np.arange(len(p)*3).reshape(-1,3)))

    def hull(self,bone,mat,points):
        v=np.asarray(points,float)
        hull=ConvexHull(v)
        t=v[hull.simplices]
        rev=np.sum(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])*hull.equations[:,:3],1)<0
        t[rev]=t[rev,::-1]
        self.add(bone,mat,t)

    def beam(self,bone,mat,p,q,width,depth,cut=0,axis=(1,0,0)):
        p,q=np.array(p,float),np.array(q,float)
        z=unit(q-p)
        u=np.array(axis,float)
        if np.linalg.norm(np.cross(z,u))<1.e-6:u=np.eye(3)[np.argmin(abs(z))]
        y=unit(np.cross(z,u));x=unit(np.cross(y,z))
        size=np.array([width,depth,np.linalg.norm(q-p)])/2
        cut=min(cut,.95*size.min())
        points=[]
        for sign in product([-1,1],repeat=3):
            if cut:
                for ax in np.eye(3):points.append(sign*(size-cut+cut*ax))
            else:points.append(sign*size)
        self.hull(bone,mat,(p+q)*.5+np.array(points)@np.stack((x,y,z)))
    def box(self,bone,mat,center,size,cut=0):
        c=np.array(center,float);z=np.array([0,0,size[2]/2])
        self.beam(bone,mat,c-z,c+z,*size[:2],cut)
    def pin(self,bone,mat,p,q,r,N=12):
        p,q=np.array(p,float),np.array(q,float)
        z=unit(q-p)
        y=unit(np.cross(z,np.eye(3)[np.argmin(abs(z))]));x=unit(np.cross(y,z))
        a=np.arange(N)*2*np.pi/N
        circ=r*(np.cos(a)[:,None]*x+np.sin(a)[:,None]*y)
        self.hull(bone,mat,np.vstack([p+circ,q+circ]))

    def groups(self):
        for name,(b,c,v,n,t) in self.original.items():
            if name in self.removed:
                t=t[~self.removed[name]]
                if not len(t):continue
                ids,idx=np.unique(t.ravel(),return_inverse=True)
                v,n,t=v[ids],n[ids],idx.reshape(-1,3)
            yield name,b,c,v,n,t
        for i,part in enumerate(self.extras):yield 'new%03d'%i,*part
    def rebuild(self):
        self.raw.release();self.ib.release()
        data=[];tri=[[],[]];n=0
        for name,b,c,v,norm,t in self.groups():
            data.append(np.c_[v*.001,np.full(len(v),self.bones.index(b)),norm,np.full(len(v),c)])
            tri[self.mats[c].get('alphaMode')=='BLEND'].append(t+n)
            n+=len(v)
        self.count=n
        self.trans=np.vstack(tri[1]) if tri[1] else None
        self.raw=ctx.buffer(np.vstack(data).astype('f4'))
        self.ib=ctx.buffer(np.vstack(tri[0]).astype('u4'))
        self.info.update(triangles=sum(len(t) for a in tri for t in a),additions=len(self.extras),
                         removed=int(sum(np.sum(m) for m in self.removed.values())))
    def project(self,matrix,angles):
        self.raw.bind_to_storage_buffer(0);self.skin.bind_to_storage_buffer(1)
        return super().project(matrix,angles)

def setup(n):
    folder=root/n
    cfg=runpy.run_path(str(folder/'design.py'))
    variants=[]
    for option in ['base','A','B']:
        s=Study(n)
        if option!='base':cfg['build'](s,option)
        s.rebuild()
        variants.append(s)
    return cfg,variants

shots={
'07':[(1,0,0),(1,90,0),(1,60,20),(6,60,20)],
'124':[(1,0,0),(1,90,0),(1,60,20),(20,60,20)],
'14':[(1,0,0),(1,90,0),(1,135,15),(17,135,15)],
'82':[(1,0,0),(1,90,0),(1,60,18),(69,60,18)]}

def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/meiryob.ttc',size)

def draw(n):
    cfg,arr=setup(n)
    seq=cfg.get('SHOTS',shots[n])
    a=arr[0]
    motion=poses(a.m,next(c for c in a.m.doc['animations'] if c['name']==a.action))
    dest=root/n
    views=[(f,(az,el)) for f,az,el in seq]
    bounds=[]
    for s in arr:
        row=[]
        for f,angle in views:
            buf,p=s.project(motion[f-1],angle)
            row.append([p.min(0),p.max(0)])
            buf.release()
        bounds.append(row)
    x=np.array(bounds)
    lo=x[:,:,0].min(0);hi=x[:,:,1].max(0)
    for j,(_,angle) in enumerate(views):
        at=[k for k,(_,v) in enumerate(views) if v==angle]
        lo[j]=lo[at].min(0);hi[j]=hi[at].max(0)
    size=(648,516)
    center=(hi+lo)*.5
    scale=np.max((hi-lo)[:,:2]/size)*1.09
    spans=np.array(size)*scale
    width=24+len(seq)*(size[0]+8)
    paper='#fafcfd';ink='#142f42';teal='#08676a'
    info=dict(gpu=ctx.info['GL_RENDERER'],source=a.info['source'],mmPerPixel=float(scale*1000),
              shots=seq,clip=a.action,variants={})
    for mode in ['color','mask']:
        page=Image.new('RGB',(width,124+3*(size[1]+72)),paper)
        d=ImageDraw.Draw(page)
        d.text((28,16),'7274IS'+n+'    ／    武装姿の支持と構え',ink,font(34))
        d.text((width-29,37),('色と面' if mode=='color' else '輪郭')+'      ／      同一縮尺      '+('%.2f mm/px'%(scale*1000)),teal,font(24),anchor='rm')
        for i,(f,az,el) in enumerate(seq):
            label={0:'正面',90:'側面'}.get(az,'横 %d°  上 %d°'%(az,el))
            d.text((16+328+i*656,95),label+'     F%d'%f,ink,font(23),anchor='mm')
        for i,s in enumerate(arr):
            y=119+i*(size[1]+72)
            key=['base','A','B'][i]
            title=(('採用済みの A' if n=='82' else '配置版'),*cfg['TITLE'])[i]
            d.text((27,y+9),['基準','案 1','案 2'][i]+'     '+title,teal,font(26))
            rec=info['variants'].setdefault(key,dict(**s.info,title=title,boundsMm=(x[i]*1000).round(3).tolist(),pixels=[]))
            for j,(f,angle) in enumerate(views):
                buf,p=s.project(motion[f-1],angle)
                if mode=='color':
                    pic,_=s.draw(f,buf,p,size,center[j],spans)
                else:
                    # GPU depth-independent flat occupancy, including small detail.
                    pic=mask(s,buf,size,center[j],spans)
                    rec['pixels'].append(int(np.count_nonzero(np.asarray(pic)[:,:,0]<127)))
                page.paste(pic,(16+656*j,y+53))
        page.save(dest/(n+'-'+mode+'.png'))
    (dest/'views.json').write_text(json.dumps(info,indent=2,ensure_ascii=False)+'\n',encoding='utf8')
    print(n,info['gpu'],[v['triangles'] for v in info['variants'].values()],flush=True)
    for s in arr:
        for b in (s.skin,s.raw,s.ib):b.release()

flat=ctx.program(vertex_shader="""#version 430
in vec4 place;
uniform vec3 center;
uniform vec2 factor;
void main(){gl_Position=vec4((place.xy-center.xy)*factor,0.,1.);}""",
fragment_shader="""#version 430
out vec4 color;
void main(){color=vec4(.065,.12,.155,1.);}""")

def mask(s,buf,size,center,spans):
    dims=tuple(2*i for i in size)
    fbo=ctx.simple_framebuffer(dims,components=4)
    fbo.use();fbo.clear(.91,.934,.948,1.);ctx.enable_only(0)
    flat['center'].value=tuple(center);flat['factor'].value=tuple(2./spans)
    vao=ctx.vertex_array(flat,[(buf,'4f 16x','place')],s.ib)
    vao.render()
    pic=Image.frombytes('RGB',dims,fbo.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    for b in (vao,fbo,buf):b.release()
    return pic.resize(size,Image.Resampling.LANCZOS)
if __name__=='__main__':
    for n in sys.argv[1:]:draw(n)
