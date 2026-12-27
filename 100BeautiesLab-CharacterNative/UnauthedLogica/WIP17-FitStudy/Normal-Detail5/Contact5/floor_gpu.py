"""Full-mesh playback check. All 1,440 Hz times plus every midpoint, no convex reduction."""
from supports import *
from scipy.spatial.transform import Slerp
from ride import PICK
from time import perf_counter
kernel="""#version 430
layout(local_size_x=256) in;
layout(std430,binding=0) readonly buffer Points{vec4 xyz[];};
layout(std430,binding=1) readonly buffer Frames{vec4 tr[];};
layout(std430,binding=2) buffer Result{int floorMicros[];};
uniform uint count;
shared float y[256];
void main(){
    uint frame=gl_WorkGroupID.y, i=gl_GlobalInvocationID.x,k=gl_LocalInvocationIndex;
    vec4 row=tr[frame];
    float h=1e4;
    for(uint j=i;j<count;j+=gl_NumWorkGroups.x*256u)h=min(h,dot(row,xyz[j]));
    y[k]=h;barrier();
    for(uint step=128;step>0;step>>=1){
        if(k<step)y[k]=min(y[k],y[k+step]);
        barrier();
    }
    if(k==0)atomicMin(floorMicros[frame],int(round(y[0]*1e5)));
}
"""
def run(ctx,k,n):
    path=V.path(n,HERE/'Models')
    m=V.Rig(path)
    skin=m.skin({j:v[:1] for j,v in m.raw.items()})
    points=np.vstack([p['v']@skin[p['bone']][0,:3,:3].T*1000+skin[p['bone']][0,:3,3] for p in m.parts])
    P=np.c_[points,np.ones(len(points))]
    gpu=ctx.buffer(P.astype('f4').tobytes());gpu.bind_to_storage_buffer(0)
    k['count']=len(P)
    file=V.File(path)
    logs={}
    for clip in file.doc['animations'][-2:]:
        d={c['target']['path']:file.get(clip['samplers'][c['sampler']]['output']) for c in clip['channels'] if c['target']['node']==m.root}
        q=R.from_quat(d['rotation'])
        times=np.arange(0,len(q)-.75,.5)
        q=Slerp(np.arange(len(q)),q)(times)
        q=q*q[0].inv()
        z=np.interp(times,np.arange(len(d['translation'])),d['translation'][:,1])*1000
        row=np.c_[q.as_matrix()[:,1,:],z-q.apply(d['translation'][0].astype(float)*1000)[:,1]]
        planes=ctx.buffer(row.astype('f4').tobytes());planes.bind_to_storage_buffer(1)
        out=ctx.buffer(np.full(len(times),2000000000,'i4').tobytes());out.bind_to_storage_buffer(2)
        ctx.finish();t=perf_counter()
        k.run(group_x=min(256,(len(P)+255)//256),group_y=len(times))
        h=np.frombuffer(out.read(),'i4').astype(float)/1e5
        elapsed=perf_counter()-t
        witnesses=np.unique(np.r_[np.arange(0,len(row),1440),np.argmin(h),np.argmax(h[1440:])+1440])
        err=np.max(abs((row[witnesses]@P.T).min(1)-h[witnesses]))
        # Encoded keys target 4 micrometres. Between keys the supporting vertex
        # can change, so report that separate gap and cross-check it with the hull.
        ref=read(HERE/'bake.json')[n]['projection'][clip['name'][4:].lower()]
        assert h.min()>=-.001 and np.max(abs(h[1440::2]))<.01 and err<.001
        assert abs(h[1441::2].max()-ref['maxInterpolatedMm'])<.001
        assert abs(h[1441::2].min()-ref['minInterpolatedMm'])<.001
        logs[clip['name']]=dict(samples=len(h),minimumMm=h.min(),keyMaxMm=h[1440::2].max(),maxTravelMm=h[1440:].max(),gpuSeconds=elapsed,cpuWitnessErrorMm=err)
        planes.release();out.release()
    gpu.release()
    print(n,len(points),round(sum(t['gpuSeconds'] for t in logs.values()),3),flush=True)
    return dict(sha=m.sha,vertices=len(points),clips=logs)
if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    k=ctx.compute_shader(kernel)
    save(HERE/'gpu.json',dict(device=ctx.info['GL_RENDERER'],models={n:run(ctx,k,n) for n in PICK}))
    k.release();ctx.release()
