"""Still studies only. Read R3 directly and rasterise in-memory rigid volumes on the GPU."""
from pathlib import Path
import json, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
scratch=Path('.cache/wip17/detail27/stanceH')
scratch.mkdir(parents=True,exist_ok=True)
base=here.parents[1]/'Paired'
sys.path.insert(0,str(base))
from paired import File,cache,basis,tag,digest
sys.path.insert(0,str(cache/'round2/deps'))
import moderngl as gl

ctx=gl.create_standalone_context()
print(ctx.info['GL_RENDERER'],flush=True)
prog=ctx.program(vertex_shader="""#version 330
uniform mat4 view;
in vec3 p, n, rgb;
out vec3 N,C;
void main(){gl_Position=view*vec4(p,1);N=mat3(view)*n; C=rgb;}
""",fragment_shader="""#version 330
in vec3 N,C;
out vec4 frag;
void main(){
 vec3 n=normalize(N*vec3(1,1,-2.65));
 vec3 l=normalize(vec3(-.53,.82,.76)), h=normalize(l+vec3(0,0,1));
 float light=.49+.48*max(0,dot(n,l))+.15*max(0,n.y);
 float glint=.19*pow(max(0,dot(n,h)),21);
 float edge=.09*pow(1-abs(n.z),3);
 frag=vec4(C*light+glint+edge,1);
}""")
post=ctx.program(vertex_shader="""#version 330
out vec2 uv;
void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0.,1.);}
""",fragment_shader="""#version 330
uniform sampler2D col,zbuf;
uniform vec2 pixel;
uniform int solid;
in vec2 uv;
out vec4 frag;
void main(){
 float z=texture(zbuf,uv).r;
 if(z>=.999){frag=vec4(.915,.934,.945,1);return;}
 if(solid>0){frag=vec4(.048,.076,.094,1);return;}
 float occ=0., ink=0.;
 for(int i=1;i<=24;i++){
   float a=i*2.39996323;
   vec2 d=vec2(cos(a),sin(a));
   float r=.7+.042*i*i;
   float dz=(z-texture(zbuf,uv+d*pixel*r).r)*6000.;
   occ+=smoothstep(1.,5.+r*2.,dz)*(1.-smoothstep(65.,170.,dz));
   if(i<=5) ink+=smoothstep(22.,75.,dz);
 }
 vec3 c=texture(col,uv).rgb;
 frag=vec4(c*clamp(1.-occ*.027-ink*.046,.53,1),1);
}""")
screen=ctx.vertex_array(post,[])
post['col'].value=0
post['zbuf'].value=1

def render(v,views,width,height,span):
    size=(width*2,height*2)
    color=ctx.texture(size,4)
    depth=ctx.depth_texture(size)
    depth.compare_func=''
    depth.repeat_x=depth.repeat_y=False
    depth.filter=(gl.NEAREST,gl.NEAREST)
    target=ctx.framebuffer([color],depth)
    flat=ctx.simple_framebuffer(size,components=3)
    buf=ctx.buffer(np.ascontiguousarray(v,dtype='f4'))
    mesh=ctx.vertex_array(prog,[(buf,'3f 3f 3f','p','n','rgb')])
    out=[]
    for direction in views:
        mat=np.eye(4)
        mat[:3,:3]=np.diag([2/span,2*width/span/height,-1/3000])@basis(np.array(direction,dtype=float))
        mat[:3,3]=-mat[:3,:3]@[0,755,0]
        if direction[1]>0:
            mat[0,3]-=.143
            mat[1,3]-=.104
        vmin=np.full(2,np.inf);vmax=-vmin
        for x in np.array_split(v[:,:3],4):
            dots=x@mat[:2,:3].T+mat[:2,3]
            vmin=np.minimum(vmin,dots.min(0));vmax=np.maximum(vmax,dots.max(0))
        assert np.max(np.abs([vmin,vmax]))<.999,(direction,vmin,vmax)
        prog['view'].write(mat.T.astype('f').tobytes())
        target.use();target.clear();ctx.enable(gl.DEPTH_TEST);mesh.render()
        ctx.disable(gl.DEPTH_TEST)
        flat.use();color.use(0);depth.use(1)
        post['pixel'].value=(1/size[0],1/size[1])
        for mono in (0,1):
            post['solid'].value=mono
            screen.render(vertices=3)
            image=Image.frombytes('RGB',size,flat.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            out.append(image.resize((width,height),Image.Resampling.LANCZOS))
    for x in (mesh,buf,target,flat,color,depth):x.release()
    return out

class Studies:
    def __init__(self,model,choice):
        self.n=model
        self.b=choice=='B'
        self.le=model=='LE2'
        self.path=next((base/tag(model)).glob('*.vrm'))
        m=File(self.path)
        self.rgb={a['name'][3:]:np.array(a['pbrMetallicRoughness']['baseColorFactor'][:3])**.455 for a in m.doc['materials']}
        self.tri=[]
        self.moved=[]
        for node in m.nodes:
            if 'mesh' not in node:continue
            for pr in m.doc['meshes'][node['mesh']]['primitives']:
                a=pr['attributes']
                bone=m.nodes[m.joints[m.get(a['JOINTS_0'])[0,0]]]['name']
                v=m.get(a['POSITION'])*1000.
                if self.b:
                    if bone in ('leftFoot','rightFoot'):
                        s=1 if bone=='leftFoot' else -1
                        v+=self.leg(s)
                normals=m.get(a['NORMAL'])
                col=self.rgb[m.doc['materials'][pr['material']]['name'][3:]]
                self.tri.append(np.c_[v,normals,np.broadcast_to(col,v.shape)][m.get(pr['indices']).ravel()])
                if self.b and bone in ('leftFoot','rightFoot'):
                    self.moved.append(self.tri[-1][:,:3].reshape(-1,3,3)*.001)
        self.before=sum(len(t)//3 for t in self.tri)
        index=len(self.tri)
        if choice!='R3':
            from form import design
            design(self)
            self.new=np.concatenate([a[:,:3].reshape(-1,3,3) for a in self.tri[index:]])*.001
            self.moved=np.concatenate(self.moved) if self.moved else np.empty((0,3,3))
            np.savez(scratch/(model+'-'+choice+'.npz'),new=self.new.astype('f4'),moved=self.moved.astype('f4'))

    def leg(self,s):
        if not self.b:return np.zeros(3)
        if self.le:return np.array([113*s,0,-45 if s==1 else 111])
        return np.array([136*s,0,-43 if s==1 else -103])

    def put(self,tris,mat):
        v=np.asarray(tris)
        normal=np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])
        mag=np.linalg.norm(normal,axis=1)
        assert mag.min()>.001,mat
        p=v.reshape(-1,3)
        normal=np.repeat(normal/mag[:,None],3,axis=0)
        self.tri.append(np.c_[p,normal,np.broadcast_to(self.rgb[mat],p.shape)])

    def plate(self,mat,poly,thick,bevel=3,axis=2):
        # Convex panel. Position the facing contour at the last coordinate,
        # then inset the two rims to cut small light-catching edge bevels.
        pts=np.asarray(poly,dtype=float)
        xy=pts[:,:2]
        sign=np.sum(xy[:,0]*np.roll(xy[:,1],-1)-xy[:,1]*np.roll(xy[:,0],-1))
        if sign<0:pts=pts[::-1].copy()
        p=pts.copy(); d=bevel
        e=np.roll(p[:,:2],-1,axis=0)-p[:,:2]
        e=e/np.linalg.norm(e,axis=1)[:,None]
        nor=np.c_[-e[:,1],e[:,0]]
        prior=np.roll(nor,1,axis=0)
        offset=(nor+prior)/np.maximum(.33,1+(nor*prior).sum(1))[:,None]
        inset=p.copy();inset[:,:2]+=offset*d
        levels=[inset-[0,0,thick],p-[0,0,thick-d],p-[0,0,d],inset]
        t=[]
        for i in range(1,len(p)-1):
            t.append(levels[0][[0,i+1,i]])
            t.append(levels[-1][[0,i,i+1]])
        for a,b in zip(levels,levels[1:]):
            for i in range(len(p)):
                j=(i+1)%len(p)
                t.extend([[a[i],a[j],b[j]],[a[i],b[j],b[i]]])
        t=np.asarray(t)
        if axis==0:t=t[:,:,[2,1,0]][:,::-1]
        if self.zone=='shoulder':
            y=t[:,:,1]
            if self.le:
                y-=np.maximum(0,y-1280)*.53
            else:
                y-=np.maximum(0,y-1140)*(.46 if not self.b else .32)
        t[:,:,0]*=self.sign
        if self.sign<0:t=t[:,::-1]
        t+=self.shift
        self.put(t,mat)

    def face(self,mat,outline,z,depth,b=3):
        self.plate(mat,[(x,y,z) for x,y in outline],depth,b)

    def side(self,mat,outline,x,width,b=3):
        self.plate(mat,[(z,y,x) for z,y in outline],width,b,axis=0)

    def bolt(self,mat,x,y,z,r,depth,axis=2):
        if axis==0:x,z=z,x
        self.plate(mat,[(x+r*np.cos(a),y+r*np.sin(a),z) for a in np.arange(8)*np.pi/4],
                   depth,min(2,r*.12,depth*.32),axis=axis)
