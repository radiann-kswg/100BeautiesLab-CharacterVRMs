"""Project each recorded floor normal on the VRM and the 120-point input, on the GPU."""
from scan16 import *
from scipy.spatial import ConvexHull
from collections import Counter
import moderngl, csv, ctypes
shader="""#version 430
layout(local_size_x=128) in;
layout(std430,binding=0) readonly buffer A { vec4 points[]; };
layout(std430,binding=1) readonly buffer B { vec4 probe[]; };
layout(std430,binding=2) writeonly buffer C { vec2 answer[]; };
shared float val[128];
shared uint idx[128];
void main(){
 uint row=gl_WorkGroupID.x, k=gl_LocalInvocationID.x;
 float v=-1.0e9; uint winner=0u;
 for(uint i=k;i<uint(points.length());i+=128u){
    float d=-dot(points[i].xyz,probe[row].xyz);
    if(d>v){v=d;winner=i;}
 }
 val[k]=v; idx[k]=winner;barrier();
 for(uint n=64u;n>0u;n>>=1u){
    if(k<n && val[k+n]>val[k]){val[k]=val[k+n];idx[k]=idx[k+n];}
    barrier();
 }
 if(k==0u) answer[row]=vec2(val[0],float(idx[0]));
}"""
def project(ctx,program,V,P):
    def vec(a):return np.column_stack((a,np.zeros(len(a)))).astype('f4')
    cloud=ctx.buffer(vec(V));dirs=ctx.buffer(vec(P));res=ctx.buffer(reserve=len(P)*8)
    for i,b in enumerate((cloud,dirs,res)):b.bind_to_storage_buffer(i)
    program.run(len(P),1,1);ctx.memory_barrier()
    out=np.frombuffer(res.read(),dtype=np.float32).reshape(-1,2)
    for b in (cloud,dirs,res):b.release()
    return out[:,0],out[:,1].astype(int)
def run(tag="Final"):
    if os.name=='nt':ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
    dest=folder/tag
    with (dest/'traces.csv').open(encoding='utf-8-sig') as f:
        trace=[r for r in csv.DictReader(f) if int(r['count'])>0 and abs(float(r['normalImpulse']))>1e-9]
    ctx=moderngl.create_standalone_context(require=430)
    program=ctx.compute_shader(shader)
    data=dict(gpu=ctx.info['GL_RENDERER'],groups=[])
    for h in read(dest/'hulls.json')['hulls']:
        n=h['id'];m=Model(n,current(n))
        assert digest(m.path)==h.get('model',h['sha'])
        phi=np.deg2rad(h['phi'])
        B=np.array([[np.sin(phi),0,np.cos(phi)],[0,1,0],[-np.cos(phi),0,np.sin(phi)]])
        raw=(m.points(1)-[0,174.7,0])@B.T
        names=list(m.geom);bounds=np.cumsum([len(m.geom[k][1]) for k in names])
        hull=ConvexHull(raw).vertices
        trial=np.asarray(h['xyz']).reshape(-1,3)
        rows=[r for r in trace if r['sha']==h['sha']]
        p=np.array([[float(r[k])for k in ('upx','upy','upz')]for r in rows])
        assert np.max(abs(np.linalg.norm(p,axis=1)-1))<1e-4
        p/=np.linalg.norm(p,axis=1)[:,None]
        a,idx=project(ctx,program,raw[hull],p);b,_=project(ctx,program,trial,p)
        delta=a-b
        err=max(abs(float(a[i])+np.min(raw@p[i]))for i in np.linspace(0,len(rows)-1,12,dtype=int))
        assert err<.0001 and delta.min()>-.0001
        for law in ['prior','revised']:
            indices=[i for i,v in enumerate(rows) if v['mode'].endswith(law)]
            j=max(indices,key=lambda i:delta[i])
            r=rows[j];z=delta[indices]
            keys=[names[q] for q in np.searchsorted(bounds,hull[idx[indices]],side='right')]
            rec=dict(id=n,sha=h['sha'],variant='Alt' if 'model'in h else 'Current',law=law,
                samples=len(indices),meanMm=float(z.mean()),peakMm=float(z.max()),p95Mm=float(np.percentile(z,95)),
                spotErrorMm=err,over1=int((z>1).sum()),strongest=dict(hz=int(r['hz']),time=float(r['s']),direction=int(r['direction']),nearest=keys[indices.index(j)]),
                extremal=Counter(keys).most_common(8))
            data['groups'].append(rec)
            print(n,rec['variant'],law,len(z),round(float(z.max()),4),keys[indices.index(j)],flush=True)
    ctx.release()
    save((folder if tag=='Final' else dest)/'support.json',data)
if __name__=='__main__':run(sys.argv[1] if len(sys.argv)>1 else 'Final')
