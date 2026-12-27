"""Project the actual closed shape onto the floor under the measured PhysX poses (24 Hz)."""
from body5 import *
from score import stats
import csv,gzip,io
from collections import defaultdict
D=WORK/'Physics'
def parse(folder,extra):
    kk='extra' if extra else 'drive'
    rows=list(csv.DictReader((folder/'trials.csv').read_text().splitlines()))
    tracks=defaultdict(list)
    with gzip.open(folder/'traces.csv.gz','rt') as f:
        for r in csv.DictReader(f):
            if float(r['s'])>-.0001:
                tracks[r['id'],r['mode'],int(r['direction'])].append([float(r[a]) for a in ('x','z','by','qx','qy','qz','qw')])
    hs=read(D/(kk+'.json'))['hulls']
    return rows,tracks,{a['id']:a for a in hs}
def floor_gpu(ctx,vertices,poses):
    # All points are in mm. Depth is the world Y component of the rotated hull vertex.
    kernel=ctx.compute_shader("""#version 430
    layout(local_size_x=128) in;
    layout(std430,binding=0) readonly buffer Points{vec4 p[];};
    layout(std430,binding=1) readonly buffer Axes{vec4 axes[];};
    layout(std430,binding=2) writeonly buffer Floor{float gap[];};
    uniform int num;
    shared float loc[128];
    void main(){
        uint k=gl_LocalInvocationID.x,frame=gl_WorkGroupID.x;
        float m=1e10;
        for(uint i=k;i<uint(num);i+=128) m=min(m,dot(p[i],axes[frame]));
        loc[k]=m;barrier();
        for(uint it=64;it>0;it>>=1){if(k<it)loc[k]=min(loc[k],loc[k+it]);barrier();}
        if(k==0)gap[frame]=loc[0];
    }""")
    p=np.c_[vertices,np.ones(len(vertices))].astype('f4')
    b=[ctx.buffer(p.tobytes()),ctx.buffer(poses.astype('f4').tobytes()),ctx.buffer(reserve=4*len(poses))]
    for k,x in enumerate(b):x.bind_to_storage_buffer(k)
    kernel['num']=len(p);kernel.run(len(poses));ctx.memory_barrier();ctx.finish()
    gap=np.frombuffer(b[2].read(),'f4').copy()
    for x in b:x.release()
    kernel.release()
    assert np.max(np.abs(gap[::20]-np.min(p@poses[::20].T,axis=0)))<.0002
    return gap
def examine(extra=False):
    rows,tracks,hs=parse(D/'Extra' if extra else D,extra)
    groups=defaultdict(list)
    for row in rows:
        if int(row['direction'])==0 or row['mode'] in ['ice','free']:continue
        groups[row['id'],row['mode'],int(row['direction'])].append({k:v if k in ('id','mode','sha') else float(v) for k,v in row.items()})
    ctx=moderngl.create_standalone_context(require=430)
    out={}
    for n in IDS:
        if not any(k.split('_')[0].split('@')[0]==n for k in hs):continue
        m=RigidCore(n,WORK/'Models')
        P=m.P-C
        V=P[ConvexHull(P).vertices]
        limits=[]
        for tag,h in hs.items():
            if tag.split('_')[0].split('@')[0]!=n:continue
            assert m.rig.sha==h['sha']
            phi=np.deg2rad(h['phi'])
            B=np.array([[np.sin(phi),0,np.cos(phi)],[0,1,0],[-np.cos(phi),0,np.sin(phi)]])
            B=R.from_euler('x',h.get('initialBankDeg',0),degrees=True).as_matrix()@B
            bank=[]
            for (key,mode,sign),rr in groups.items():
                if key!=tag:continue
                assert len(rr)==3 and {x['hz'] for x in rr}=={240,360,480}
                assert all(t['sha']==h['sha'] for t in rr)
                trace=np.asarray(tracks[key,mode,sign])
                assert len(trace)==121
                bank.append(np.c_[R.from_quat(trace[:,3:]).as_matrix()[:,1,:],trace[:,2]*1000])
                metrics=stats(rr,sign)
                metrics.update(path=np.round((trace[:,:2]-trace[0,:2])*1000,2).tolist())
                out.setdefault(tag,[]).append(metrics)
            gaps=floor_gpu(ctx,V@B.T,np.vstack(bank)).reshape(-1,121)
            for q,g in zip(out[tag],gaps):
                q['floorMm']=round(float(g.min()),4)
                q['gapMm']=round(float(g.max()),4)
            limits.append(round(float(gaps.min()),2))
        print(n,limits,flush=True)
    result=dict(device=ctx.info['GL_RENDERER'],tracks=out)
    dump(D/('extraTracks.json' if extra else 'tracks.json'),result)
    ctx.release()
if __name__=='__main__':examine('--extra' in sys.argv)