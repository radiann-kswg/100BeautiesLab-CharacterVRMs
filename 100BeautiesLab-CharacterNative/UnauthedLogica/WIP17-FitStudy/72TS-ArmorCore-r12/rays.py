"""Blender GPU broad phase and separating plane certificates for r12."""
import sys, json
from pathlib import Path
import gpu
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"72TS-Sweep-Normal-r06"))
from gpu_check import upload

src="""
bool boxhit(vec3 lo, vec3 hi, vec3 p, vec3 dir, float rad){
    vec3 u=(lo-p-rad)*dir,v=(hi-p+rad)*dir;
    vec3 a=min(u,v),b=max(u,v);
    return max(max(a.x,a.y),max(a.z,0.))<=min(min(b.x,b.y),min(b.z,1.));
}
vec3 reciprocal(vec3 d){
    return 1./mix(d,vec3(1e-8),lessThan(abs(d),vec3(1e-8)));
}
// Both tips land at triangular seats. The central cylinder of radius rad
// starts 3*rad from each seat. A conical nose fits inside its convex hull.
bool sep(vec3 n,vec3 a,vec3 b,vec3 c,vec3 d,vec3 ax,float rad){
    float len=length(n);
    if(len<1e-9)return false;
    n/=len;
    float along=abs(dot(n,ax));
    float w=rad*max(0.,sqrt(max(0.,1.-along*along))-3.*along);
    if(rad<0.)w=-rad;
    float s=dot(n,d),x=dot(n,a),y=dot(n,b),z=dot(n,c);
    float t=w<1e-7?-.00012:.00012;
    return max(max(x,y),z)<min(0.,s)-w-t || min(min(x,y),z)>max(0.,s)+w+t;
}
bool clash(vec3 a,vec3 b,vec3 c,vec3 d,vec3 ax,float rad){
    if(sep(cross(b-a,c-a),a,b,c,d,ax,rad))return false;
    if(sep(ax,a,b,c,d,ax,rad))return false;
    if(sep(cross(b-a,ax),a,b,c,d,ax,rad))return false;
    if(sep(cross(c-b,ax),a,b,c,d,ax,rad))return false;
    if(sep(cross(a-c,ax),a,b,c,d,ax,rad))return false;
    // Rim seats: the adjacent lining can be closer than r to a tip.
    // Test planes through an apex and an edge of the obstacle.
    if(sep(cross(a,b),a,b,c,d,ax,rad))return false;
    if(sep(cross(b,c),a,b,c,d,ax,rad))return false;
    if(sep(cross(c,a),a,b,c,d,ax,rad))return false;
    if(sep(cross(a-d,b-d),a,b,c,d,ax,rad))return false;
    if(sep(cross(b-d,c-d),a,b,c,d,ax,rad))return false;
    if(sep(cross(c-d,a-d),a,b,c,d,ax,rad))return false;
    return true;
}
void main(){
    int j=int(gl_GlobalInvocationID.x);
    if(j>=nr)return;
    vec4 first=ray[2*j],second=ray[2*j+1];
    vec3 p=first.xyz, d=second.xyz-p;
    float r=first.w;
    int off=5*n*int(second.w);
    vec3 inv=reciprocal(d);
    for(int i=0;i<n;i++){
        int m=off+i*5;
        vec4 lo=obj[m],hi=obj[m+1];
        if(!boxhit(lo.xyz,hi.xyz,p,inv,abs(r)+.001))continue;
        vec4 x=obj[m+2],y=obj[m+3],z=obj[m+4];
        mat3 rot=mat3(x.xyz,y.xyz,z.xyz);
        vec3 a=rot*(p-vec3(x.w,y.w,z.w)),b=rot*d;
        vec3 ai=reciprocal(b),u=normalize(b);
        int ix=int(lo.w),end=int(hi.w);
        while(ix<end){
            vec4 v=box[2*ix],w=box[2*ix+1];
            if(!boxhit(v.xyz,w.xyz,a,ai,abs(r)+.001)){ix=int(w.w);continue;}
            ix++;
            if(v.w<0.)continue;
            int start=3*int(v.w);
            int stop=start+3*int(tri[start].w);
            for(int f=start;f<stop;f+=3){
                if(clash(tri[f].xyz-a,tri[f+1].xyz-a,tri[f+2].xyz-a,b,u,r)){
                    hit[j]=uint(i+1); return;
                }
            }
        }
    }
    hit[j]=0u;
}
"""

class Test:
    def __init__(self,root):
        gpu.init()
        dev=gpu.platform.renderer_get()
        print("GPU:",dev,flush=True)
        assert "5060 Ti" in dev
        with np.load(root/"bvh.npz") as d:
            self.n=d["obj"].shape[1]
            self.data={k:upload(d[k],"FLOAT") for k in ("obj","tri","boxes")}
        info=gpu.types.GPUShaderCreateInfo()
        info.local_group_size(64,1,1)
        info.push_constant("INT","n")
        info.push_constant("INT","nr")
        for i,key in enumerate(("obj","tri","box","ray")):
            info.storage_buf(i,"vec4",key+"[]",qualifiers={"READ"})
        info.storage_buf(4,"uint","hit[]",qualifiers={"READ","WRITE"})
        info.compute_source(src)
        self.sh=gpu.shader.create_from_info(info)
    def __call__(self,rays):
        ans=np.empty(len(rays),np.uint32)
        for j in range(0,len(ans),32768):
            r=rays[j:j+32768]
            inp=upload(np.ascontiguousarray(r,"f"),"FLOAT")
            out=upload(np.full(len(r),9999,"I"),"UINT")
            sh=self.sh
            sh.bind()
            for k,v in self.data.items():
                sh.storage_block("box" if k=="boxes" else k,v)
            sh.storage_block("ray",inp)
            sh.storage_block("hit",out)
            sh.uniform_int("n",self.n)
            sh.uniform_int("nr",len(r))
            gpu.compute.dispatch(sh,(len(r)+63)//64,1,1)
            ans[j:j+len(r)]=np.asarray(out.read(),np.uint8).ravel().view(np.uint32)[:len(r)]
        assert ans.max(initial=0)<=self.n
        return ans

if __name__=="__main__":
    root=Path(sys.argv[sys.argv.index("--")+1])
    test=Test(root)
    rays=np.load(root/"rays.npy",mmap_mode="r")
    found=test(rays.reshape(-1,2,4))
    np.save(root/"hits.npy",found.reshape(rays.shape[:-2]))
