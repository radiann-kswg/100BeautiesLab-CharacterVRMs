"""Compare 21 reopened Blender poses against rigged VRM positions on the GPU."""
from seat import *
SRC="""#version 430
layout(local_size_x=64) in;
layout(std430,binding=0) readonly buffer Vertices {dvec4 v[];};
layout(std430,binding=1) readonly buffer Range {int ix[];};
layout(std430,binding=2) readonly buffer Transforms {dvec4 rows[];};
layout(std430,binding=3) readonly buffer Blender {double box[];};
layout(std430,binding=4) writeonly buffer Deltas {double error[];};
shared double lower[64];
shared double upper[64];
void main(){
    int part=int(gl_WorkGroupID.x), j=int(gl_LocalInvocationID.x),r=part*3;
    int axis=int(gl_WorkGroupID.y);
    double a=1e9,b=-1e9;
    for(int i=ix[part]+j;i<ix[part+1];i+=64){
        dvec4 p=v[i];
        double pos=dot(rows[r+axis],p);
        a=min(a,pos);b=max(b,pos);
    }
    lower[j]=a;upper[j]=b;barrier();
    for(int m=32;m>0;m/=2){
        if(j<m){
            lower[j]=min(lower[j],lower[j+m]);
            upper[j]=max(upper[j],upper[j+m]);
        }
        barrier();
    }
    if(j==0){
        error[r+axis]=max(abs(lower[0]-box[6*part+axis]),abs(upper[0]-box[6*part+axis+3]));
    }
}"""
def run():
    ctx=gpu()
    prog=ctx.compute_shader(SRC)
    tag='7274IS30'
    root=OUT/'Blender'
    source=path('30',OUT/'Models')
    m=Rig(source);f=File(source)
    report=read(root/(tag+'.json'))
    assert report['sha']==m.sha and report['objects']==len(m.parts) and report['bones']==len(m.joints)
    assert sha(root/(tag+'-SeatStrong.blend'))==report['blend']
    data=read(WORK/'edit/30.json')
    assert len(data)==21 and set(report['actions'])==set(c['name'] for c in f.doc['animations'])
    pos=np.concatenate([p['v'].astype(float)*1000 for p in m.parts])
    ix=np.cumsum([0]+[len(p['v']) for p in m.parts],dtype='i4')
    n=len(m.parts)
    buffers=[ctx.buffer(np.c_[pos,np.ones(len(pos))].tobytes()),ctx.buffer(ix.tobytes()),
             ctx.buffer(reserve=n*3*4*8),ctx.buffer(reserve=n*6*8),ctx.buffer(reserve=n*3*8)]
    for j,buf in enumerate(buffers):buf.bind_to_storage_buffer(j)
    err={}
    for clip in f.doc['animations']:
        keys=[k for k in data if k.startswith(clip['name']+'_')]
        assert keys
        ts=np.array([int(k.split('_')[1])-1 for k in keys])/24.
        tr={}
        for c in clip['channels']:
            samp=clip['samplers'][c['sampler']]
            t=f.get(samp['input']).ravel()
            ids=np.array([np.argmin(abs(t-x)) for x in ts])
            assert len(t)==1 or np.max(abs(t[ids]-ts))<.0001
            tr[c['target']['node'],c['target']['path']]=f.get(samp['output'])[ids]
        sk=m.skin(tr)
        for i,k in enumerate(keys):
            assert len(data[k])==n
            transforms=np.array([sk[p['bone']][i,:3,:] for p in m.parts],dtype='f8')
            boxes=np.array([data[k][p['name']] for p in m.parts],dtype='f8')
            buffers[2].write(transforms.tobytes());buffers[3].write(boxes.tobytes())
            prog.run(n,3);ctx.memory_barrier()
            delta=np.frombuffer(buffers[4].read(),dtype='f8')
            assert np.isfinite(delta).all()
            err[k]=float(delta.max())
    print(ctx.info['GL_RENDERER'],len(err),n,sorted(err.items(),key=lambda x:-x[1])[:3])
    assert len(err)==21 and max(err.values())<.01
    log(root/(tag+'-bounds.json'),err)
    for b in buffers:b.release()
    prog.release();ctx.release()
if __name__=='__main__':run()
