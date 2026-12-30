"""Check all new triangles against the complete re-read GLB; ignore flush contacts."""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent.parent/"72TS-ArmorCore-r12"))
import rays
from rays import gpu,np,Test,upload
root=Path(sys.argv[sys.argv.index("--")+1])
rays.src=rays.src[:rays.src.index("// Both tips")]+"""
bool sep(vec3 n,vec3 p,vec3 q,vec3 a,vec3 b,vec3 c){
    float t=length(n);
    if(t<1.e-8)return false;
    n/=t;
    float x=dot(a,n),y=dot(b,n),z=dot(c,n);
    float s=dot(p,n),u=dot(q,n);
    return max(max(x,y),z)<=min(min(s,u),0.)+.00025 ||
           min(min(x,y),z)>=max(max(s,u),0.)-.00025;
}
bool clash(vec3 a,vec3 b,vec3 c,vec3 p,vec3 q){
    if(sep(cross(p,q),p,q,a,b,c))return false;
    if(sep(cross(b-a,c-a),p,q,a,b,c))return false;
    vec3 U[3]=vec3[3](p,q,q-p),V[3]=vec3[3](b-a,c-a,c-b);
    for(int i=0;i<3;i++)for(int j=0;j<3;j++)
        if(sep(cross(U[i],V[j]),p,q,a,b,c))return false;
    return true;
}
void main(){
    int j=int(gl_GlobalInvocationID.x);
    if(j>=nr)return;
    int self=int(ray[3*j].w),off=int(ray[3*j+1].w)*n*5;
    int o=off+self*5;
    vec4 x=obj[o+2],y=obj[o+3],z=obj[o+4];
    mat3 tr=transpose(mat3(x.xyz,y.xyz,z.xyz));
    vec3 A=tr*ray[j*3].xyz+vec3(x.w,y.w,z.w);
    vec3 B=tr*ray[j*3+1].xyz+vec3(x.w,y.w,z.w);
    vec3 C=tr*ray[j*3+2].xyz+vec3(x.w,y.w,z.w);
    vec3 lo=min(min(A,B),C)-.001,hi=max(max(A,B),C)+.001;
    hit[j]=0u;
    for(int i=0;i<self;i++){
        int m=off+i*5;
        vec4 L=obj[m],H=obj[m+1];
        if(any(greaterThan(L.xyz,hi))||any(lessThan(H.xyz,lo)))continue;
        x=obj[m+2];y=obj[m+3];z=obj[m+4];
        tr=mat3(x.xyz,y.xyz,z.xyz);
        vec3 a=tr*(A-vec3(x.w,y.w,z.w)),p=tr*(B-A),q=tr*(C-A);
        vec3 lower=a+min(vec3(0.),min(p,q))-.001, upper=a+max(vec3(0.),max(p,q))+.001;
        int ix=int(L.w),end=int(H.w);
        while(ix<end){
            vec4 v=box[2*ix],w=box[2*ix+1];
            if(any(greaterThan(v.xyz,upper))||any(lessThan(w.xyz,lower))){ix=int(w.w);continue;}
            ix++;
            if(v.w<0.)continue;
            int start=3*int(v.w);
            int stop=start+3*int(tri[start].w);
            for(int f=start;f<stop;f+=3){
                if(clash(tri[f].xyz-a,tri[f+1].xyz-a,tri[f+2].xyz-a,p,q)){
                    hit[j]=uint(i+1);return;
                }
            }
        }
    }
}
"""
# Three calibration triangles: piercing, clear of the plane, and tip contact.
example=root/"calibration"
example.mkdir()
obj=np.zeros((1,2,5,4),"f")
obj[:,:,0,:3]=-2.
obj[:,:,1,:3]=2.
obj[:,:,1,3]=1.
obj[:,:,2:,:3]=np.eye(3)
box=obj[0,:1,:2].copy()
tri=np.array([[-1,-1,0,1],[1,-1,0,0],[0,1,0,0]],"f")
np.savez(example/"bvh.npz",tri=tri,obj=obj,boxes=box)
sample=np.tile(np.array([[0,0,-1,1],[0,.1,1,0],[.2,0,1,0]],"f"),(3,1,1))
sample[1,:,2]+=1.1
sample[2,0,2]=0
probe=Test(example)
assert list(probe(sample))==[1,0,0]
test=Test(root)
d=np.load(root/"rig.npz")
arm=d["arms"]
names=d["names"].tolist()
suspects={}
total=0
for start in range(0,1,1):
    frames=np.arange(start,1)
    task=np.tile(arm,(len(frames),1,1,1))
    task[:,:,1,3]=frames[:,None]
    found=test(task.reshape(-1,3,4)).reshape(len(frames),-1)
    for i,j in zip(*np.where(found)):
        pair=names[int(arm[j,0,3])]+" / "+names[int(found[i,j])-1]
        suspects.setdefault(pair,set()).add(int(frames[i]))
    total+=len(frames)*len(arm)
report=dict(gpu=gpu.platform.renderer_get(),frame_count=1,triangles_per_frame=len(arm),
            arm_triangle_tests=total,mm_tolerance=.00025,crossings={k:sorted(v) for k,v in suspects.items()})
(root/"audit.json").write_text(json.dumps(report),"utf8")
print("triangle audit",total,len(suspects),list(suspects)[:6],flush=True)
