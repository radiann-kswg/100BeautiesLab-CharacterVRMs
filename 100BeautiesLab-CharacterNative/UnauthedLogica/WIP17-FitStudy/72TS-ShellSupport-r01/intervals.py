"""Interval sweep of the added guides and shell openings against normal r04.
Use the same inner clock as the normal team's sweep.json. mm, Blender background, GPU.
"""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from audit import *
import re
from motion import smooth
# Test both ends against a single separating axis. Vertex tracks between them
# stay in the segment plus a conservative rotational allowance. Positions that
# use a different monotone clock still stay within their own endpoint hull.
SRC="""
float span(vec3 u,mat3 A,vec3 h){return dot(abs(u*A),h);}
float sep(vec3 u,vec3 r,vec3 t,mat3 A,mat3 B,vec3 a,vec3 b,mat3 L,vec3 h){
 if(dot(u,u)<1.e-10)return -1.e5;
 u=normalize(u);
 float x=dot(u,r),y=dot(u,t);
 float rx=span(u,A,a),ry=span(u,B,b);
 return max(min(x-rx,y-ry),min(-x-rx,-y-ry))-span(u,L,h);
}
void main(){
 int i=int(gl_GlobalInvocationID.x);
 if(i>=n)return;
 int j=8*i;
 vec3 p=inp[j].xyz,q=inp[j+4].xyz;
 mat3 A=mat3(inp[j+1].xyz,inp[j+2].xyz,inp[j+3].xyz);
 mat3 B=mat3(inp[j+5].xyz,inp[j+6].xyz,inp[j+7].xyz);
 vec3 a=vec3(inp[j+1].w,inp[j+2].w,inp[j+3].w);
 vec3 b=vec3(inp[j+5].w,inp[j+6].w,inp[j+7].w);
 vec3 v=vec3(dir.xy,0.);
 mat3 L=mat3(v,vec3(-v.y,v.x,0.),vec3(0,0,1));
 float lo=7.45,hi=45.2+dir.z;
 vec3 h=vec3((hi-lo)*.5,3.,2.85);
 float err=inp[j].w+.0003;
 float wall=dir.z-max(abs(dot(v,p))+span(v,A,a),abs(dot(v,q))+span(v,B,b));
 vec2 result;
 for(int s=0;s<2;s++){
    vec3 c=(float(s)*2.-1.)*(lo+hi)*.5*v+vec3(0.,0.,6.85);
    float g=-1.e5;
    for(int x=0;x<3;x++){
      g=max(g,sep(A[x],p-c,q-c,A,B,a,b,L,h));
      g=max(g,sep(L[x],p-c,q-c,A,B,a,b,L,h));
    }
    if(g<3.)for(int x=0;x<3;x++)for(int y=0;y<3;y++)
        g=max(g,sep(cross(A[x],L[y]),p-c,q-c,A,B,a,b,L,h));
    result[s]=g;
 }
 outp[i]=vec4(result-vec2(err),wall-err,err);
}
"""
def test(shader,rows,angle,throw):
    v=math.radians(angle)
    inp=storage(rows)
    out=storage(np.zeros(rows.shape[:2]+(4,),'f'))
    n=int(np.prod(rows.shape[:2]))
    shader.bind();shader.storage_block('inp',inp);shader.storage_block('outp',out)
    shader.uniform_int('n',n);shader.uniform_float('dir',[math.cos(v),math.sin(v),throw])
    gpu.compute.dispatch(shader,(n+63)//64,1,1)
    return get(out,'f').reshape(*rows.shape[:2],4)
def controls(shader):
    # A 2mm cube passes through a rail across the gap between samples,
    # another stays clear, a third occupies the open shell boundary.
    a=np.zeros((1,3,8,4),'f')
    for j in (0,4):
        a[:,:,j+1:j+4,:3]=np.eye(3)
        a[:,:,j+1:j+4,3]=1.
        a[0,:,j,:3]=[(20,(-12 if not j else 12),6),(20,12,6),(251.5,0,100)]
    x=test(shader,a,0.,252.)[0]
    assert x[0,1]<0 and min(x[1,:3])>0 and x[2,2]<0 and x[2,1]>0
    return x.tolist()
def run(k,sh):
    audit=json.loads((D/(k+'-audit.json')).read_text('utf8'))
    sweep=json.loads((P4/'sweep.json').read_text('utf8'))
    for base,name in [(P4,'motion.py'),(P4,'geometry.py'),(P4,'support.py'),(P3,'proposal.py'),(P3,k+'-mesh.npz'),(D,'shell.py'),(D,'audit.py'),(P4,k+'-report.json')]:
        assert sha(base/name)==audit['sources'][name]
    assert sweep['source']==sha(P4/'motion.py')
    internal=next(r for r in sweep['results'] if r['unit']==k)
    assert internal['intervals']==348 and not internal['unresolved']
    m=Model(k);keys=list(m.keys)
    if m.track:keys+=['Belt/left','Belt/right']
    n=len(keys)
    h=m.dims/2
    head=np.array([i<21 or name.startswith('Neck/yoke') for i,name in enumerate(keys)])
    arms=np.array([bool(re.fullmatch('X[0-3]/-?1/(upper[0-9]+|lower[0-9]+|cross)',name)) for name in keys])
    assert int(head.sum())==23 and int(arms.sum())==(168 if k=='4030' else 0)
    post=keys.index('Landing/post');pad=keys.index('Landing/pad')
    def step(t):
        parts=m.pose(t)
        x=np.zeros((n,4,4))
        x[:len(h),0,:3]=[p[2] for p in parts]
        x[:len(h),1:,3]=h
        x[:len(h),1:,:3]=np.asarray([p[3] for p in parts]).transpose(0,2,1)
        if m.track:
            b=m.track
            low=106.-b['H'];high=107.
            x[-2:,0,:3]=[[s*b['x'],0,(high+low)*.5] for s in (-1,1)]
            x[-2:,1:,:3]=np.eye(3)
            x[-2:,1:,3]=[b['w']/2,b['a']+.5,(high-low)*.5]
        return x,math.atan2(26,(m.deck-23-26-56*m.rise)/2)
    a,beta=step(0.)
    radii=np.linalg.norm(a[head,0,:3]-m.p0,axis=1)+np.linalg.norm(a[head,1:,3],axis=1)
    stage=[];bounds=[]
    for t in np.arange(.25,87.01,.25):
        b,end=step(t)
        # Scissor segments consist of an affine translation and T times
        # a residual (length <= 24 in the rotation plane). T acts around
        # the local Y axis. The tower's rotation uses the neck pivot.
        # Half the angular span times radius bounds the deviation from the
        # endpoint hull by the triangle inequality, even for a nonlinear clock.
        src=np.concatenate([a,b],axis=1)
        src[arms,0,3]=12.*abs(beta-end)
        src[head,0,3]=radii*math.pi/4*(smooth(t,71,87)-smooth(t-.25,71,87))
        assert np.array_equal(a[[post,pad]],b[[post,pad]])
        stage.append(src)
        if len(stage)==24 or t==87:
            bounds.append(test(sh,np.asarray(stage,'f'),S.ANGLE[k],S.THROW[k]))
            stage=[]
        a,beta=b,end
    gap=np.concatenate(bounds)
    assert np.isfinite(gap).all() and len(gap)==348
    assert np.allclose(gap[:,pad,:2],-.0003,atol=.0001)
    gap[:,pad,:2]=np.inf # intentional bearing face at z=4
    gap[:,post,:2]=S.START-7. # exact fixed vertical cylinder, checked in audit
    def smallest(x):
        i,j=np.unravel_index(x.argmin(),x.shape)[:2]
        return dict(gap=float(x.min()),part=keys[j],inner_t=[i/4,(i+1)/4])
    rail=smallest(gap[:,:,:2]);shell=smallest(gap[:,:,2])
    gap[:,post,:2]=np.inf
    other=smallest(gap[:,:,:2])
    print(k,'channel',rail,'next',other,'shell',shell,flush=True)
    assert rail['gap']>0 and shell['gap']>0
    # During shell movement the inner assembly is stationary. In shell
    # coordinates a plate point drifts toward the seam. Until it crosses
    # the seam its radius can only decrease. After crossing the seam it is
    # outside this half. Opposite shells cannot reach these positive x plates.
    assert audit['shell']['guide_r_upper']<audit['shell']['conservative_inner']
    assert min(audit['shell'][x] for x in ('seat_xy_gap','lower_port_gap','floor'))>0
    assert audit['closure_clearance']>0 and audit['bearing_lap']>0
    return dict(key=k,inputs={f.name:sha(f) for f in (D/(k+'-audit.json'),P4/'sweep.py',P4/'sweep.json')},
       normal_team_internal=internal,guide=rail,next_guide=other,open_halfspace=shell,
       largest_angular_allowance=float(gap[:,:,3].max()),intervals=348,interval_part_tests=n*348,
       directions=2,analytic_closure_bound=audit['closure_clearance'])
if __name__=='__main__':
    gpu.init()
    assert 'NVIDIA' in gpu.platform.renderer_get()
    sh=shader(SRC,False)
    data=dict(gpu=gpu.platform.renderer_get(),unit='mm',roundoff_deducted=.0003,
              controls=controls(sh),results=[run(k,sh) for k in TAGS])
    (D/'intervals.json').write_text(json.dumps(data,indent=2)+'\n','utf8')
