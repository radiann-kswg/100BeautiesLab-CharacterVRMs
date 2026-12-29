"""Run in Blender background mode using the GPU. F1..205, quarter-frame keys.
The inner motion is r04; shell, guides, phasing and this audit belong to this experiment."""
from pathlib import Path
import sys,ctypes,json,hashlib,math
sys.dont_write_bytecode=True
D=Path(__file__).resolve().parent
P4=D.parent/'Normal-72TS-Roundtrip-r04'
P3=D.parent/'Normal-72TS-Roundtrip-r03'
sys.path[:0]=[str(D),str(P4)]
if sys.platform=='win32':
    assert ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
import numpy as np, bpy, gpu
import shell as S
from motion import Model,TAGS
from geometry import mesh,primitive,ribbon,paint,COLORS
from support import radial
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()

# Test all 15 separating axes. For each internal part check two entire swept
# guide channels, not only the pose of the runner at the sampled instant.
GLSL="""
float sep(vec3 d,vec3 v,mat3 a,vec3 h,mat3 b,vec3 k){
 float sq=dot(v,v);
 if(sq<1e-9)return -1e5;
 return (abs(dot(v,d))-dot(abs(v*a),h)-dot(abs(v*b),k))*inversesqrt(sq);
}
void main(){
 int i=int(gl_GlobalInvocationID.x);
 if(i>=n)return;
 int j=4*i;
 vec3 p=inp[j].xyz;
 mat3 a=mat3(inp[j+1].xyz,inp[j+2].xyz,inp[j+3].xyz);
 vec3 h=vec3(inp[j+1].w,inp[j+2].w,inp[j+3].w);
 vec3 v=vec3(dir.xy,0.);
 mat3 b=mat3(v,vec3(-v.y,v.x,0.),vec3(0.,0.,1.));
 float xa=7.45,xb=45.2+dir.z;
 vec3 k=vec3((xb-xa)*.5,3.,2.85);
 float skin=dir.z-abs(dot(p,v))-dot(abs(v*a),h);
 vec2 gaps;
 for(int s=0;s<2;s++){
  vec3 d=p-((float(s)*2.-1.)*(xa+xb)*.5*v+vec3(0.,0.,6.85));
  float g=-1.e5;
  for(int l=0;l<3;l++){
   g=max(g,sep(d,a[l],a,h,b,k));
   g=max(g,sep(d,b[l],a,h,b,k));
  }
  if(g<2.)for(int l=0;l<3;l++)for(int m=0;m<3;m++)
     g=max(g,sep(d,cross(a[l],b[m]),a,h,b,k));
  gaps[s]=g;
 }
 outp[i]=vec4(gaps,skin,p.z-dot(abs(b[2]*a),h));
}
"""
# A second dispatch checks the integrated model at its own times. No hiding
# negative contacts, except the 21-piece rigid head's original internal seats.
PAIRS=GLSL[:GLSL.index('void main')]+"""
void main(){
 int i=int(gl_GlobalInvocationID.x),j=int(gl_GlobalInvocationID.y),z=int(gl_GlobalInvocationID.z);
 if(i>=j||j<21||j>=n)return;
 int x=4*(n*z+i), y=4*(n*z+j);
 vec3 d=inp[x].xyz-inp[y].xyz;
 float r=inp[x].w+inp[y].w;
 if(dot(d,d)>r*r)return;
 mat3 a=mat3(inp[x+1].xyz,inp[x+2].xyz,inp[x+3].xyz);
 mat3 b=mat3(inp[y+1].xyz,inp[y+2].xyz,inp[y+3].xyz);
 vec3 h=vec3(inp[x+1].w,inp[x+2].w,inp[x+3].w);
 vec3 k=vec3(inp[y+1].w,inp[y+2].w,inp[y+3].w);
 float g=-1.e5;
 for(int l=0;l<3;l++){
    g=max(g,sep(d,a[l],a,h,b,k)); g=max(g,sep(d,b[l],a,h,b,k)); if(g>=-0.0003)return;
 }
 for(int l=0;l<3;l++)for(int m=0;m<3;m++){
    g=max(g,sep(d,cross(a[l],b[m]),a,h,b,k));
    if(g>=-0.0003)return;
 }
 uint idx=atomicAdd(errors[0],1u);
 if(idx<200u)errors[idx+1u]=uint((z*n+i)*n+j);
}
"""
def shader(src,check):
    ci=gpu.types.GPUShaderCreateInfo()
    ci.local_group_size(8,8,1) if check else ci.local_group_size(64)
    ci.push_constant('INT','n')
    if not check:ci.push_constant('VEC3','dir')
    ci.compute_source(src)
    ci.storage_buf(0,'vec4','inp[]',qualifiers={'READ'})
    ci.storage_buf(1,'uint' if check else 'vec4','errors[]' if check else 'outp[]',qualifiers={'READ','WRITE'} if check else {'WRITE'})
    return gpu.shader.create_from_info(ci)
def storage(arr,typ='FLOAT'):
    return gpu.types.GPUStorageBuf(gpu.types.Buffer(typ,arr.size,np.ascontiguousarray(arr).ravel()))
def get(buf,dt):
    return np.asarray(buf.read(),dtype=np.uint8).ravel().view(dt).copy()
def gpucheck(k,rows,nbody,ninner,keys):
    v=S.frame(k)[:,0]
    gaps=[];issues=[]
    for step in range(0,len(rows),24):
        b=rows[step:step+24]
        m=len(b)
        data=storage(b);output=storage(np.zeros((m*nbody,4),'f'))
        sh=guide
        sh.bind();sh.storage_block('inp',data);sh.storage_block('outp',output)
        sh.uniform_int('n',m*nbody);sh.uniform_float('dir',[v[0],v[1],S.THROW[k]])
        gpu.compute.dispatch(sh,(m*nbody+63)//64,1,1)
        gaps.append(get(output,'f').reshape(m,nbody,4))
        # Ribbon's bent surfaces use their own analytic corridor. The two
        # corridor boxes must not be tested against the intended rollers.
        active=storage(np.ascontiguousarray(b[:,:ninner]));flags=storage(np.zeros(204,np.uint32),'UINT')
        sh=narrow;sh.bind();sh.storage_block('inp',active);sh.storage_block('errors',flags)
        sh.uniform_int('n',ninner);gpu.compute.dispatch(sh,(ninner+7)//8,(ninner+7)//8,m)
        values=get(flags,np.uint32)
        for h in values[1:1+min(int(values[0]),200)]:
            q,j=divmod(int(h),ninner);z,i=divmod(q,ninner)
            issues.append([(step+z)/4,keys[i],keys[j]])
    return np.vstack(gaps),issues
def skin():
    p,f,slot=S.half_mesh()
    tri=p[f]; n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]); norms=np.linalg.norm(n,axis=1)
    assert norms.min()>1e-7 and np.all(p[:,0]>=0)
    edges=(f.astype('i8')*len(p)+np.roll(f,-1,axis=1)).ravel()
    other=(np.roll(f,-1,axis=1).astype('i8')*len(p)+f).ravel()
    assert np.array_equal(np.sort(edges),np.sort(other)) and len(np.unique(edges))==len(edges)
    # A triangle's plane distance is conservative for all inner curved faces.
    dot=np.sum((tri[:,0]-S.ORIGIN)*n,axis=1)/norms
    inner=-dot[slot==1].max()
    assert inner>173.90
    # The meridian rim strips span the same latitude/longitude cell between
    # two radii, so their lower radial bound uses the farthest corner angle.
    unit=(tri-S.ORIGIN)/np.linalg.norm(tri-S.ORIGIN,axis=2)[...,None]
    center=unit.mean(1);center/=np.linalg.norm(center,axis=1)[:,None]
    bound=(((tri-S.ORIGIN)*center[:,None]).sum(-1))[slot!=4].min()
    assert bound>173.80
    port=S.PORT*math.cos(math.pi/128)-9.
    assert port>0 and p[:,2].min()>0
    lug=tri[slot==4].reshape(-1,3)
    assert lug[:,0].min()>41.4 and lug[:,0].max()<=44.5 and abs(lug[:,1]).max()<S.HALF
    assert lug[:,2].min()>4 and abs(lug[:,2].max()-(S.Z0+S.N*S.STEP))<1.e-9
    # The last plate sits on the boss. Prior plates stop short of it.
    ends=[];r=[]
    for i in range(S.N+1):
        d,c=S.plates(i);tip=c[0]+d[0]/2;ends.append(tip)
        r.append(np.linalg.norm([tip,S.HALF,S.ORIGIN[2]-(c[2]-S.STEP/2)]))
    assert max(ends[:-1])<lug[:,0].min() and ends[-1]>44.5 and max(r)<bound
    assert math.hypot(S.START,S.HALF)<9 and S.START>7.
    return dict(half_triangles=len(f),solid=True,skin_mm=S.R_OUT-S.R_IN,
        inner_plane_min=inner,conservative_inner=bound,lower_port_gap=port,
        outside=np.linalg.norm(p-S.ORIGIN,axis=1).max(),floor=p[:,2].min(),guide_r_upper=max(r),
        seat_xy_gap=lug[:,0].min()-max(ends[:-1]),boss_max_R=np.linalg.norm(lug-S.ORIGIN,axis=1).max())
def collect(k):
    m=Model(k);keys=list(m.keys);ni=len(keys);dims=m.dims.copy()
    if m.track: keys+=['BeltCorridor/-1','BeltCorridor/+1']
    nr=len(keys);steps=[];verts=[];ribbons=[];poses=[]
    for f in np.arange(118,186.01,.25):
        t,op=S.phase(float(f));parts=m.pose(t);assert op==1
        assert [p[0] for p in parts]==keys[:ni]
        assert np.max(abs(np.array([p[1] for p in parts])-dims))<1e-7
        x=np.empty((nr,4,4),'f')
        x[:ni,0,:3]=np.asarray([p[2] for p in parts])
        x[:ni,1:,:3]=np.asarray([p[3] for p in parts]).transpose(0,2,1)
        x[:ni,1:,3]=dims/2
        if m.track:
            b=m.track
            assert abs(b['length']-928.7622)<1.e-6
            low=106.-b['H'];high=107.
            for j,s in enumerate((-1,1)):
                x[ni+j,0,:3]=[s*b['x'],0,(high+low)*.5]
                x[ni+j,1:,:3]=np.eye(3)
                x[ni+j,1:,3]=[b['w']/2,b['a']+.5,(high-low)*.5]
            ribbons.append(ribbon(b,1)[0])
        x[:,0,3]=np.linalg.norm(x[:,1:,3],axis=1)+.003
        steps.append(x)
    rows=np.array(steps,'f')
    checks,issues=gpucheck(k,rows,nr,ni,keys)
    assert np.isfinite(checks).all()
    # Only contact with the added channels is the fixed 6 mm seat at z=4 on the pad.
    pad=keys.index('Landing/pad')
    assert abs(checks[:,pad,:2]).max()<.0001
    # A rotated square bound would incorrectly protrude at the circular post.
    # For concentric vertical cylinders use the analytic cylindrical surfaces.
    post=keys.index('Landing/post')
    for i,r,h,z in ((pad,9.,4.,2.),(post,7.,41.,24.5)):
        assert m.parts[i][5]=='round'
        assert np.allclose(rows[:,i,0,:3], [0,0,z],rtol=0,atol=1e-6)
        assert np.allclose(rows[:,i,1:,:3],np.eye(3),rtol=0,atol=1e-6)
        assert np.array_equal(m.dims[i],[2*r,2*r,h])
    checks[:,pad,:2]=np.inf
    checks[:,post,:2]=S.START-7.
    def minimum(a):
        ind=np.unravel_index(a.argmin(),a.shape)
        return [float(a[ind]),float(ind[0]/4+118),keys[ind[1]]]
    channel=minimum(checks[:,:,:2]);opened=minimum(checks[:,:,2])
    print('AUDIT',k,'channel',channel,'open',opened,'self',len(issues),issues[:2],flush=True)
    assert channel[0]>.001 and opened[0]>.001 and not issues
    # Complete sphere exclusion, including containment, during closure. Every
    # inner component is fixed now. The post and pad are the only exceptions.
    rad=radial(m)
    a=max((v,n) for n,v in rad.items() if n!='Landing/pad')
    sr=skin()
    assert a[0]<sr['conservative_inner']
    report=json.loads((P4/(k+'-report.json')).read_text('utf8'))
    assert not report['missing'] and not report['collisions']
    files=[P4/'motion.py',P4/'support.py',P4/'geometry.py',P3/(k+'-mesh.npz'),P3/'proposal.py',D/'shell.py',D/'audit.py',P4/(k+'-report.json')]
    sources={p.name:sha(p) for p in files}
    assert all(sources[n]==h for n,h in report['sources'].items() if n in sources)
    assert abs(report['max_without_pad']-a[0])<1e-6
    assert abs(report['max_R']-max(rad.values()))<1e-6
    travel=S.THROW[k]
    lap=S.plates(0)[0][0]-travel/S.N
    assert lap>4.
    assert S.phase(1)==S.phase(205)==(87.,0.)
    assert all(S.phase(f)==S.phase(206-f) for f in np.arange(1,88.01,.25))
    rr=max(sr['outside'],max(rad.values()),sr['guide_r_upper'])
    assert rr<=175
    result=dict(key=k,gpu=dev,blender=bpy.app.version_string,sources=sources,
      body_count=ni,actual_head_parts=len(m.head_ids),tracks=2 if m.track else 0,
      new_shell_halves=2,guide_count=2*(S.N+1),unit='mm',plane_angle=S.ANGLE[k],stroke=travel,
      shell=sr,outer_radius=rr,diameter_bound=2*rr,radial_margin=175-rr,
      largest_internal_except_pad=a,closure_clearance=sr['conservative_inner']-a[0],
      minimum_open_plane_gap=opened,minimum_guide_channel_gap=channel,
      bearing_lap=lap,post_clearance=S.START-7.,min_floor=minimum(checks[:,:,3]),
      distinct_inner_samples=len(rows),quarter_frame_samples=817,
      pose_pairs=len(rows)*(ni*(ni-1)//2-210),internal_hits=issues,missing_support=report['missing'],
      screening_tolerance=.0003,rigid_head_internal_pairs_unchanged=210,
      guide_contacts=['Landing/pad against fixed first stage','adjacent guide bearing faces','last stage on integrated seat','closed meridian seam'])
    assert result['min_floor'][0]>=-.0002
    (D/(k+'-audit.json')).write_text(json.dumps(result,indent=2)+'\n','utf8')
    return m,rows[:,:ni],np.asarray(ribbons,'f')
if __name__=='__main__':
    gpu.init();dev=gpu.platform.renderer_get()
    if 'NVIDIA' not in dev:raise RuntimeError('NVIDIA GPU required')
    print('GPU',dev,flush=True)
    guide=shader(GLSL,False);narrow=shader(PAIRS,True)
    opts=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    for k in TAGS:
        m,x,b=collect(k)
        if opts:
            folder=Path(opts[0]);folder.mkdir(exist_ok=True,parents=True)
            np.savez(folder/(k+'.npz'),rows=x,ribbon=b,source=sha(P4/'motion.py'))

