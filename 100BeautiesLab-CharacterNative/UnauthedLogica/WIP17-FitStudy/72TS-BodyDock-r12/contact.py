"""Blender OpenGL. Solve vertical travel to first touch of the actual Y-axis 40-gon."""
import sys,json
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'72TS-Path-r11'))
from dock_read import h,W,CORE
from measure import gpu
DIV=128
SH=gpu.shader(r"""
void main(){
 uint j=gl_WorkGroupID.x+gl_NumWorkGroups.x*gl_WorkGroupID.y;
 if(j>=uint(total))return;
 uvec4 t=jobs[j];
 uint i=t.x+gl_LocalInvocationID.x;
 if(i>=t.y)return;
 vec3 a[6],b[6],lo=vec3(1e4),hi=-lo;
 for(int k=0;k<3;k++){
   vec4 v=tri[i*3+k];
   a[k]=vec3(dot(poses[t.z*3],v),dot(poses[t.z*3+1],v),dot(poses[t.z*3+2],v));
   lo=min(lo,a[k]);hi=max(hi,a[k]);
 }
 if(lo.y>18.||hi.y< -18.||lo.z> -141.||lo.x>110.||hi.x< -110.||(lo.x> -94.&&hi.x<94.))return;
 for(uint side=0;side<2;side++){
    float c=side==0?-102.:102.;
    if(lo.x>c+8.||hi.x<c-8.)continue;
    int n=3;
    for(int k=0;k<3;k++)b[k]=a[k]-vec3(c,0.,-152.5);
    // Clip against both end caps. The lower envelope of the projected
    // polygon is piecewise linear, as is the top of the wheel.
    for(int l=0;l<2;l++){
       int m=0;
       for(int k=0;k<n;k++){
          vec3 p=b[k],q=b[(k+1)%n];
          float f=l==0?p.y+18.:18.-p.y,g=l==0?q.y+18.:18.-q.y;
          if(f>=0.)a[m++]=p;
          if(f*g<0.)a[m++]=mix(p,q,f/(f-g));
       }
       n=m;for(int k=0;k<n;k++)b[k]=a[k];
    }
    float hit=100.;
    for(int k=0;k<n;k++){
       vec2 p=b[k].xz,q=b[(k+1)%n].xz;
       if(p.x>q.x){vec2 z=p;p=q;q=z;}
       for(int l=0;l<20;l++){
          vec2 u=rim[l].xy,v=rim[l+1].xy;
          float x=max(p.x,u.x),y=min(q.x,v.x);
          if(x>y)continue;
          float dz=(v.y-u.y)/(v.x-u.x);
          if(q.x-p.x<1e-6)hit=min(hit,min(p.y,q.y)-u.y-(x-u.x)*dz);
          else {
            float slope=(q.y-p.y)/(q.x-p.x);
            float r=slope<dz?y:x;
            hit=min(hit,p.y-u.y+(r-p.x)*slope-(r-u.x)*dz);
          }
       }
    }
    atomicMin(hits[t.z*2+side],floatBitsToUint(max(0.,hit+4.)));
 }
}
""",[('tri','vec4',False),('poses','vec4',False),('rim','vec4',False),('jobs','uvec4',False),('hits','uint',True)])

def solve(k,root):
    src=W/'72TS-BodyDock-r11'/k/'dock.glb'
    g,b=h.unpack(src)
    faces=np.vstack([v[f] for v,f,p in h.mesh(g,b,g['nodes'][h.names(g)[CORE]])]).astype(float)*1000
    faces=faces[np.linalg.norm(faces,axis=2).max(1)>171.]
    q=h.paths(g,b)[CORE,'rotation'][1].astype(float)
    q/=np.linalg.norm(q,axis=1,keepdims=True)
    f=np.arange(92*DIV+1)/DIV
    i=f.astype(int);a=q[i];b=q[i+1]
    b=np.where((a*b).sum(1,keepdims=True)<0,-b,b)
    theta=np.arccos(np.clip((a*b).sum(1,keepdims=True),-1,1))
    t=(f-i)[:,None]
    v=a*(1-t)*np.sinc(theta*(1-t)/np.pi)+b*t*np.sinc(theta*t/np.pi)
    v/=np.linalg.norm(v,axis=1,keepdims=True)
    r,inv=np.unique(v,axis=0,return_inverse=True)
    matrices=np.zeros((len(r),3,4))
    matrices[:,:,:3]=h.mat(r)
    p=gpu.up(matrices)
    data=gpu.up(np.column_stack([faces.reshape(-1,3),np.ones(3*len(faces))]))
    angle=np.arange(-10,11)*np.pi/20
    rim=gpu.up(np.column_stack([8*np.sin(angle),8*np.cos(angle),np.zeros((21,2))]))
    hits=gpu.up(np.full(4*((len(r)+1)//2),10.,'f'))
    groups=(len(faces)+63)//64
    for i in range(0,len(r),96):
        count=min(96,len(r)-i)
        jobs=np.zeros((count,groups,4),'I')
        jobs[:,:,0]=64*np.arange(groups)
        jobs[:,:,1]=len(faces)
        jobs[:,:,2]=i+np.arange(count)[:,None]
        gpu.run(SH,count*groups,tri=data,poses=p,rim=rim,jobs=gpu.up(jobs,'UINT'),hits=hits)
    stroke=gpu.raw(hits).view('f')[:len(r)*2].reshape(-1,2)[inv.reshape(-1)].astype(float)-4
    print(k,gpu.dev,len(faces),len(r),stroke.min(0),stroke.max(0),flush=True)
    assert stroke.min()>-3 and stroke.max()<3
    assert np.hypot(102,152.5-stroke.max())-8>171
    np.savetxt(root/(k+'-contact.csv'),np.column_stack([f,stroke]),delimiter=',',fmt='%.9f',
               header=h.sha(src)+' '+gpu.dev+' frame,minus,plus')
if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    for k in ('4030','4052'):solve(k,Path(sys.argv[sys.argv.index('--')+1]))
