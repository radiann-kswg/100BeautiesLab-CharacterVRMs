"""4060 first touch. Adapt the r12 contact kernel to the X-axis 20-gon."""
import sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'72TS-Path-r11'))
from dock_read import h,W,CORE
from measure import gpu
DIV=256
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
 if(lo.y>69.||hi.y< -69.||lo.z> -160.||lo.x>8.||hi.x< -8.)return;
 for(uint side=0;side<2;side++){
    if((side==0 && lo.y>0.)||(side==1 && hi.y<0.))continue; float c=0.;
    if(lo.x>c+8.||hi.x<c-8.)continue;
    int n=3;
    for(int k=0;k<3;k++)b[k]=a[k]-vec3(c,side==0?-62.:62.,-174.14);
    // Clip against both end caps. The lower envelope of the projected
    // polygon is piecewise linear, as is the top of the wheel.
    for(int l=0;l<2;l++){
       int m=0;
       for(int k=0;k<n;k++){
          vec3 p=b[k],q=b[(k+1)%n];
          float f=l==0?p.y+7.:7.-p.y,g=l==0?q.y+7.:7.-q.y;
          if(f>=0.)a[m++]=p;
          if(f*g<0.)a[m++]=mix(p,q,f/(f-g));
       }
       n=m;for(int k=0;k<n;k++)b[k]=a[k];
    }
    float hit=100.;
    for(int k=0;k<n;k++){
       vec2 p=b[k].xz,q=b[(k+1)%n].xz;
       if(p.x>q.x){vec2 z=p;p=q;q=z;}
       for(int l=0;l<10;l++){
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


def solve(root):
    src=W/'72TS4060-BodyDock-r11e/4060/dock.glb'
    assert h.sha(src).startswith('52e41a2165a5')
    g,b=h.unpack(src)
    alltri=np.vstack([v[f] for v,f,p in h.mesh(g,b,g['nodes'][h.names(g)[CORE]])]).astype(float)*1000
    x=-alltri[:,:,0];r=np.linalg.norm(alltri,axis=2)
    faces=alltri[(abs(x).max(1)>=54)&(abs(x).min(1)<=70)&(r.max(1)>172)]
    assert np.min(abs(faces[:,:,0]))>0 and np.ptp(faces[:,:,0],1).max()<54
    tracks=h.paths(g,b)
    q=tracks[CORE,'rotation'][1].astype(float)
    q/=np.linalg.norm(q,axis=1,keepdims=True)
    f=np.arange(84*DIV,152*DIV+1)/DIV
    i=f.astype(int);a=q[i];b=q[i+1]
    b=np.where((a*b).sum(1,keepdims=True)<0,-b,b)
    theta=np.arccos(np.clip((a*b).sum(1,keepdims=True),-1,1))
    t=(f-i)[:,None]
    v=a*(1-t)*np.sinc(theta*(1-t)/np.pi)+b*t*np.sinc(theta*t/np.pi)
    v/=np.linalg.norm(v,axis=1,keepdims=True)
    assert np.max(abs(q[:85]-q[0]))<1e-6
    l=tracks['Feed__-1_3','translation'][1].astype(float)
    assert np.array_equal(l[:,1:],tracks['Feed__1_3','translation'][1][:,1:])
    diff=1000*(tracks[CORE,'translation'][1].astype(float)-l)
    assert abs(diff[:152,1:]).max()<1.e-6
    m=np.zeros((len(v),3,4))
    m[:,:,:3]=h.mat(v)[:,[1,0,2]]
    assert abs(m[:,1,:3]-[-1,0,0]).max()<1.e-6
    m[:,[0,2],3]=(1-t)*diff[i,1:]+t*diff[i+1,1:]
    p=gpu.up(m)
    data=gpu.up(np.column_stack([faces.reshape(-1,3),np.ones(3*len(faces))]))
    angle=np.arange(-5,6)*np.pi/10
    rim=gpu.up(np.column_stack([8*np.sin(angle),8*np.cos(angle),np.zeros((11,2))]))
    hits=gpu.up(np.full(4*((len(v)+1)//2),10.,'f'))
    groups=(len(faces)+63)//64
    for i in range(0,len(v),128):
        count=min(128,len(v)-i)
        jobs=np.zeros((count,groups,4),'I')
        jobs[:,:,0]=64*np.arange(groups)
        jobs[:,:,1]=len(faces)
        jobs[:,:,2]=i+np.arange(count)[:,None]
        gpu.run(SH,count*groups,tri=data,poses=p,rim=rim,jobs=gpu.up(jobs,'UINT'),hits=hits)
    stroke=gpu.raw(hits).view('f')[:len(v)*2].reshape(-1,2).astype(float)-4
    print(gpu.dev,len(faces),len(v),stroke.min(0),stroke.max(0),flush=True)
    assert stroke.min()>0 and stroke.max()<1
    assert np.hypot(55,174.14-8-stroke.max())>172
    spec=h.read(W/'72TS-Path-r11/4060-95f46e76-stroke.json')['tests']
    for j,s in enumerate((-1,1)):
        ref=np.array([z[1] for z in spec[f'Feed__{s}_3']['contacts']])
        error=abs(ref[84:152]-stroke[:67*DIV+1:DIV,j]).max()
        print('prior integer measurement difference',s,error,flush=True)
        assert error<.0001
    np.savetxt(root/'touch.csv',np.column_stack([f,stroke]),delimiter=',',fmt='%.10f',
               header=h.sha(src)+' '+gpu.dev+' frame,minus,plus')
if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    solve(Path(sys.argv[sys.argv.index('--')+1]))
