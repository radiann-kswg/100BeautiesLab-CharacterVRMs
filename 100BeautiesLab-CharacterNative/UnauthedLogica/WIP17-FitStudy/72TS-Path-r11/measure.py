"""Keyed CoreDeploy check in Blender. All spatial reports in mm."""
import sys,json,io,csv
from pathlib import Path
import numpy as np

sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from dock_read import Dock,h,CORE,HERE,W
from route import write_once
import transfer_gpu as gpu


def query(tri,segments):
    # Dispatch the r07 segment-triangle kernel once per distinct segment.
    # Precision below 0.001 mm must not be interpreted as a physical tolerance.
    unique,back=np.unique(np.array(segments,'f').reshape(-1,6),axis=0,return_inverse=True)
    count,body=len(unique),len(tri)
    results=gpu.up(np.full((count+3)//4*4,1.e8,'f'))
    per_face=gpu.up(np.full((body+3)//4*4,1.e8,'f'))
    data=gpu.up(gpu.vec4(tri.reshape(-1,3)))
    line=gpu.up(gpu.vec4(unique.reshape(-1,3)))
    jobs=np.zeros((count,(body+63)//64,4),'I')
    jobs[:,:,0]=64*np.arange(jobs.shape[1])
    jobs[:,:,1]=body
    jobs[:,:,2]=np.arange(count)[:,None]
    jobs=jobs.reshape(-1,4)
    for i in range(0,len(jobs),60000):
        block=jobs[i:i+60000]
        gpu.run(gpu.scan,len(block),tris=data,path=line,jobs=gpu.up(block,'UINT'),hits=results,limits=per_face)
    return np.minimum(300.,gpu.raw(results).view('f')[back.ravel()]).astype(float)


def sphere(d,n):
    p=d.relative(n)[:301]
    return query(d.tri[n],np.stack([p,p],1))


def runlength(b):
    ends=np.flatnonzero(np.diff(np.r_[0,b,0]))
    return [[int(i),int(j-1)] for i,j in ends.reshape(-1,2)]


def floor_trace(d):
    tri=d.tri[CORE]
    # The mesh is rigid. Rotate the whole payload on the GPU. Recheck the
    # lowest point of the landing pose in double precision.
    v=tri.reshape(-1,3)
    shift=d.p[CORE][:301]
    mat=d.R[CORE][:301]
    tf=np.concatenate([shift[:,None,:],mat.transpose(0,2,1)],1)
    a,_=gpu.transform({CORE:(v,np.arange(len(v)).reshape(-1,3))},tf[:,None,:,:])
    f=a[:,0,2]
    exact=(v@mat[-1][2]).min()+shift[-1,2]
    assert abs(f[-1]-exact)<.001
    return f,float(exact)


def ranges(d):
    out={}
    for n,t in d.tri.items():
        if n==CORE:continue
        # Mesh-local distance is measured at each key, in that part's rest coordinates.
        q=d.relative(n)[:301]
        low=t.min((0,1))
        high=t.max((0,1))
        bound=np.linalg.norm(np.maximum(0,np.maximum(low-q,q-high)),axis=1).min()
        if bound>220 and 'Track' not in n:continue
        out[n]=sphere(d,n)
    return out


def material_table(d,touch):
    # Each shoe patch has a rectangular outer edge; clip the real payload
    # triangles to its two tangential ranges and its top half-space.
    def cut(points,axis,bound,sign):
        keep=[]
        for a,b in zip(points,points[1:]+points[:1]):
            if sign*(a[axis]-bound)>=0:keep.append(a)
            if (a[axis]-bound)*(b[axis]-bound)<0:
                keep.append(a+(b-a)*((bound-a[axis])/(b[axis]-a[axis])))
        return keep
    results=[]
    for i in range(4):
        n='Shoe_'+str(i)
        t=d.tri[CORE]@d.R[CORE][touch].T@d.R[n][touch]+(d.xyz[touch]-d.p[n][touch])@d.R[n][touch]
        allv=d.tri[n].reshape(-1,3)
        for lo,hi in [(-6.4,-2.4),(2.4,6.4)]:
            pad=allv[(allv[:,1]>=lo-.0001)&(allv[:,1]<=hi+.0001)]
            x=pad[:,0].min()
            z=pad[:,2].max()
            subset=t[(t[:,:,1].max(1)>=lo)&(t[:,:,1].min(1)<=hi)&
                     (t[:,:,2].min(1)<=z)&(t[:,:,0].max(1)>-42)]
            edge=[]
            for tri in subset:
                poly=cut(cut(cut(list(tri),1,lo,1),1,hi,-1),2,z,-1)
                edge.extend(p[0] for p in poly)
            results.append(dict(shoe=n,y=[lo,hi],radial_gap=float(x-max(edge))))
    return results


def seats(d,values,f):
    shoes=['Shoe_'+str(i) for i in range(4)]
    seated=np.ones(601,bool)
    for i,n in enumerate(shoes):
        seated&=(abs(d.local[n][1]-np.eye(3)).max((1,2))<1.e-6)
    seated&=(np.linalg.norm(d.p['Ring']-d.xyz,axis=1)<.0001)
    seated&=(abs(d.R[CORE]-d.R['Ring']).max((1,2))<1.e-6)
    first=int(np.flatnonzero(seated)[0])
    roller={}
    for n in values:
        if n.startswith(('LowerKeeper','UpperKeeper')):
            half=18 if n.startswith('Lower') else 19
            axis=d.R[n][:,:,1]*half
            w=np.stack([d.p[n]-d.xyz-axis,d.p[n]-d.xyz+axis],1)
            seg=np.einsum('tni,tij->tnj',w,d.R[CORE])
            roller[n]=query(d.tri[CORE],seg[:first+1])-8.
    return dict(locked_pose=runlength(seated),contact_edges=material_table(d,first),
                grounded_with_shoes=runlength(seated&np.r_[abs(f)<.001,abs(f[-2::-1])<.001]),
                roller_capsule_gap={n:[float(a.min()),float(a.max())] for n,a in roller.items()}),roller


def analyse(k,src):
    d=Dock(src)
    g=d.stats()
    g.update(device=gpu.dev)
    values=ranges(d)
    g['closest_at_keys']={n:dict(frame=int(a.argmin()),distance=float(a.min())) for n,a in values.items()}
    f,z=floor_trace(d)
    g['floor']=dict(grounded=runlength(np.r_[abs(f)<.001,abs(f[-2::-1])<.001]),
                    min=float(f.min()),landed=z)
    print(k,g['sha'],g['floor'],flush=True)
    print('closest',sorted([(round(a.min().item(),4),n,int(a.argmin())) for n,a in values.items()])[:16],flush=True)
    extra={}
    if k!='4060':
        g['seat'],extra=seats(d,values,f)
        print('seat',g['seat'],flush=True)
    else:
        g['track_margin_x']={}
        for n in d.tri:
            if 'Track' in n or 'cover_band' in n:
                assert not np.ptp(d.p[n],0).any() and not np.ptp(d.R[n],0).any()
                g['track_margin_x'][n]=float(abs(d.world(n,0)[:,:,0]).min()-d.radius-abs(d.xyz[:,0]).max())
    table=io.StringIO()
    w=csv.writer(table,lineterminator='\n')
    selected={n:a for n,a in values.items() if a.min()<=d.radius+2}
    w.writerow(['frame','seconds','Y','Z','bottom']+[n+'_distance' for n in selected]+[n+'_capsule_gap' for n in extra])
    for i in range(601):
        j=min(i,600-i)
        w.writerow([i,f'{i/24:.7f}']+[f'{x:.6f}' for x in [*d.xyz[i,1:],f[j],*[a[j] for a in selected.values()]]]+
                   [f'{a[j]:.6f}' if j<len(a) else '' for a in extra.values()])
    return g,table.getvalue()


if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    root,*units=sys.argv[sys.argv.index('--')+1:]
    for k in units:
        report,table=analyse(k,Path(root)/k/'dock.glb')
        if (Path(root)/k/'dock.glb').resolve()==(W/'72TS-BodyDock-r11'/k/'dock.glb').resolve():
            write_once(k+'-dock.json',(json.dumps(report,indent=2,allow_nan=False)+'\n').encode())
            write_once(k+'-support.csv',table.encode())

