"""Repeatable single-thread CPU / resident GPU comparison on the same baked poses."""
import os
for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','OMP_THREAD_LIMIT'):
    os.environ[name]='1'
import numpy as np
from floor_gpu import *
from statistics import median

def bench(n,ctx,k):
    path=V.path(n,HERE/'Models')
    m=V.Rig(path)
    skin=m.skin({j:v[:1] for j,v in m.raw.items()})
    points=np.vstack([p['v']@skin[p['bone']][0,:3,:3].T*1000+skin[p['bone']][0,:3,3] for p in m.parts])
    p=np.ascontiguousarray(np.c_[points,np.ones(len(points))],dtype='f4')
    file=V.File(path)
    clip=file.doc['animations'][-2]
    d={c['target']['path']:file.get(clip['samplers'][c['sampler']]['output']) for c in clip['channels'] if c['target']['node']==m.root}
    q=R.from_quat(d['rotation'])
    q=q*q[0].inv()
    z=d['translation'][:,1]*1000
    rows=np.c_[q.as_matrix()[:,1,:],z-q.apply(d['translation'][0].astype(float)*1000)[:,1]]
    row=np.ascontiguousarray(rows[np.linspace(720,len(q)-1,96,dtype=int)],dtype='f4')
    gpu=ctx.buffer(p.tobytes());gpu.bind_to_storage_buffer(0)
    planes=ctx.buffer(reserve=row.nbytes);planes.bind_to_storage_buffer(1)
    out=ctx.buffer(reserve=4*len(row));out.bind_to_storage_buffer(2)
    k['count']=len(p)
    warm=np.full(len(row),2000000000,'i4').tobytes()
    def dispatch():
        planes.write(row.tobytes());out.write(warm)
        k.run(group_x=min(256,(len(p)+255)//256),group_y=len(row))
        return np.frombuffer(out.read(),'i4')/1e5
    def single():
        return np.concatenate([(p@chunk.T).min(axis=0) for chunk in np.split(row,6)])
    ctx.finish()
    a=single();b=dispatch()
    delta=float(abs(a-b).max())
    assert delta<.001
    def timing(fn):
        val=[]
        for _ in range(3):
            start=perf_counter();fn();val.append(1000*(perf_counter()-start))
        return median(val)
    cpu=timing(single);gpu_ms=timing(dispatch)
    gpu.release();planes.release();out.release()
    return dict(sha=m.sha,points=len(p),samples=len(row),cpuMs=cpu,gpuMs=gpu_ms,maxErrorMm=delta)
if __name__=='__main__':
    # Project imports can raise thread defaults for later libraries. Keep the current process capped.
    for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','OMP_THREAD_LIMIT'):
        os.environ[name]='1'
    ctx=moderngl.create_standalone_context(require=430)
    k=ctx.compute_shader(kernel)
    results={n:bench(n,ctx,k) for n in PICK}
    total=dict(cpu=sum(x['cpuMs'] for x in results.values()),gpu=sum(x['gpuMs'] for x in results.values()))
    print(total,max(r['maxErrorMm'] for r in results.values()))
    save(HERE/'bench.json',dict(device=ctx.info['GL_RENDERER'],medianOf=3,totalMs=total,measurements=results))
    k.release();ctx.release()
