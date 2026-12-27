"""Fit additional PhysX supports exclusively to the existing closed VRM. No visual hull."""
from pathlib import Path
import sys,json,os,csv
HERE=Path(__file__).resolve().parent
SRC=HERE.parent/'Control5'
ROOT=HERE.parents[4]
RUN=ROOT/'.cache/contact5'
sys.path[:0]=[str(SRC),str(HERE.parent/'Mechanics'),str(HERE.parent)]
import verify as V
import numpy as np,moderngl
from scipy.spatial import ConvexHull,cKDTree
from scipy.spatial.transform import Rotation as R
def save(p,v):
    p.parent.mkdir(exist_ok=True,parents=True);p.write_text(json.dumps(v,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
def read(p):return json.loads(p.read_bytes())
def units():
    return {h['id']:h for h in read(SRC/'Physics/hulls.json')['hulls']}
def basis(phi):
    s,c=np.sin(np.deg2rad(phi)),np.cos(np.deg2rad(phi))
    return np.array([[s,0,c],[0,1,0],[-c,0,s]])
def geometry(n,phi):
    m=V.Rig(V.path(n,SRC/'Models'))
    sk=m.skin({k:v[:1] for k,v in m.raw.items()})
    ids=np.concatenate([np.full(len(p['v']),j,dtype=int) for j,p in enumerate(m.parts)])
    pos=np.vstack([p['v']@sk[p['bone']][0,:3,:3].T*1000+sk[p['bone']][0,:3,3] for p in m.parts])-V.C
    ind=ConvexHull(pos).vertices
    return m,(pos[ind]@basis(phi).T),ids[ind]
def sample(ctx,P,D):
    # Positions in mm. Return the true external support heights and vertex index.
    k=ctx.compute_shader("""#version 430
    layout(local_size_x=128) in;
    layout(std430,binding=0) readonly buffer Points{vec4 p[];};
    layout(std430,binding=1) readonly buffer Axes{vec4 axis[];};
    layout(std430,binding=2) writeonly buffer Contact{vec2 pair[];};
    uniform int count;
    shared float h[128]; shared uint index[128];
    void main(){
      uint j=gl_LocalInvocationID.x,t=gl_WorkGroupID.x; vec3 d=axis[t].xyz;
      float x=-1e9;uint w=0;
      for(uint i=j;i<uint(count);i+=128){float s=dot(d,p[i].xyz);if(s>x){w=i;x=s;}}
      h[j]=x; index[j]=w;barrier();
      for(uint n=64;n>0;n>>=1){if(j<n && h[j]<h[j+n]){h[j]=h[j+n];index[j]=index[j+n];}barrier();}
      if(j==0)pair[t]=vec2(h[0],float(index[0]));
    }""")
    k['count']=len(P)
    a=ctx.buffer(np.c_[P,np.zeros(len(P))].astype('f4').tobytes());a.bind_to_storage_buffer(0)
    results=[]
    for start in range(0,len(D),16384):
        d=D[start:start+16384]
        b=ctx.buffer(np.c_[d,np.zeros(len(d))].astype('f4').tobytes())
        c=ctx.buffer(reserve=len(d)*8);b.bind_to_storage_buffer(1);c.bind_to_storage_buffer(2)
        k.run(len(d));ctx.memory_barrier();ctx.finish()
        results.append(np.frombuffer(c.read(),'f4').copy().reshape(-1,2))
        b.release();c.release()
    k.release();a.release()
    r=np.vstack(results);idx=r[:,1].astype(int)
    assert np.max(abs((P[idx]*D).sum(1)-r[:,0]))<.0001
    assert np.max(abs((D[::max(1,len(D)//48)]@P.T).max(1)-r[::max(1,len(D)//48),0]))<.0001
    return r[:,0].astype(float),idx
def down(angle,tilts):
    x,z=np.meshgrid(np.deg2rad(angle),np.deg2rad(tilts))
    return np.stack([np.sin(x)*np.cos(z),-np.cos(x)*np.cos(z),np.sin(z)],2).reshape(-1,3)
def poly(P):
    q=ConvexHull(P);tri=q.simplices.copy()
    a,b,c=P[tri].transpose(1,0,2)
    flip=(np.cross(b-a,c-a)*q.equations[:,:3]).sum(1)<0
    tri[flip]=tri[flip,::-1]
    assert len(tri)<=250 and len(q.vertices)==len(P)
    return dict(xyz=P.ravel().round(7).tolist(),tri=tri.ravel().tolist())
def values(h):return np.vstack([np.array(i['xyz']).reshape(-1,3) for i in [h]+h.get('extra',[])])
def fit(ctx,n,hs):
    phi=hs[0]['phi'];m,P,who=geometry(n,phi)
    assert all(x['phi']==phi for x in hs)
    # Select from a full directional grid; larger weight at the actual running equator.
    D=down(np.arange(0,360,.5),np.r_[-89:90:3,-8,-4,-2,-1,0,2,4,8,89])
    H,I=sample(ctx,P,D)
    wt=.70+.30*np.exp(-np.square(D[:,2]/.41))
    # Disjoint evaluation directions and explicit references to the three shallow sectors.
    E=down(np.arange(.25,360,.5),np.r_[-87.5:90:5,0,5,-5])
    h,j=sample(ctx,P,E)
    angle={'11':115.,'273':127.,'280':42.25}[n]
    az=down([angle],[0])[0]
    out=[];report={}
    for src in hs:
        B=values(src)
        assert cKDTree(P).query(B)[0].max()<.001
        r=sample(ctx,B,D)[0]
        row={};extra=[]
        for stage in range(3):
            if stage:
                idx=[]
                for q in range(120):
                    k=np.argmax((H-r)*wt);pt=I[k]
                    assert H[k]-r[k]>.0003
                    idx.append(pt)
                    r=np.maximum(r,D@P[pt])
                extra.append(poly(P[idx]))
            a=dict(src,id=src['id']+('_'+str(stage) if stage else ''),extra=list(extra),budget=120*(stage+1),sourceSha=m.sha)
            xyz=values(a)
            miss=h-sample(ctx,xyz,E)[0]
            row[stage]=dict(vertices=len(xyz),maxMm=round(float(miss.max()),5),planeMax=round(float(miss.reshape(-1,720)[-3].max()),5),
                rms=round(float(np.sqrt(np.mean(miss**2))),5),localError=round(float(max(P@az)-max(xyz@az)),5),
                az=angle,part=m.parts[who[(P@az).argmax()]]['name'],sha=m.sha)
            out.append(a)
        report[src['id']]=row
        print(src['id'],row[0]['part'],[(x['maxMm'],x['planeMax'],x['localError']) for x in row.values()],flush=True)
    return out,report
if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    src=units();pool=[];report={'gpu':ctx.info['GL_RENDERER']}
    for n in ('11','273','280'):
        h,r=fit(ctx,n,[src[n+'_'+tag] for tag in 'AB'])
        report.update(r);pool.extend(h)
    save(HERE/'fit.json',report);save(RUN/'Support/hulls.json',dict(hulls=pool))
    ctx.release()
