"""Mill two fixed clearances per side in F1 coordinates. No deformation during animation."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'ServiceFit'))
from build_fit import *
import verify_fit, outside
FB=ROOT.parent/'FitBrake'
def edited(n):return V.path(n,FB/'Models')

def slot(a,b,z,r=3.18):
    # Support planes of a rounded slot. Circumscribed about the swept rod.
    t=np.arange(20)*np.pi/10
    xy=np.c_[np.cos(t),np.sin(t)]
    return np.vstack([np.c_[xy,np.zeros(len(t)),np.maximum(xy@a,xy@b)+r],[0.,0.,1.,z]])

def minus(tris,planes):
    ds=tris[:,:,:3]@planes[:,:3].T-planes[:,3]
    mask=(ds.min(1)<-1e-8).all(1)
    out=[]
    for tri in tris[mask]:
        P=tri
        pieces=[]
        for plane in planes:
            d=P[:,:3]@plane[:3]-plane[3]
            if d.max()<=0:continue
            if d.min()>=0:pieces=[tri];break
            keep=[];rest=[]
            for j,row in enumerate(P):
                if (d[j-1]>0)!=(d[j]>0):
                    v=P[j-1]+(row-P[j-1])*d[j-1]/(d[j-1]-d[j])
                    keep.append(v);rest.append(v)
                (keep if d[j]>0 else rest).append(row)
            for k in range(1,len(keep)-1):pieces.append([keep[0],keep[k],keep[k+1]])
            P=np.array(rest)
        out.extend(pieces)
    if not out:return tris[~mask]
    x=np.array(out)
    area=np.linalg.norm(np.cross(x[:,1,:3]-x[:,0,:3],x[:,2,:3]-x[:,0,:3]),axis=1)
    return np.concatenate((tris[~mask],x[area>1e-8]))

def make():
    n='30'
    r=V.Rig(edited(n));f=V.File(edited(n))
    assert r.sha==read(FB/'30-verify.json')['sha']
    sk=r.skin({k:v[:1] for k,v in r.raw.items()})
    mids=[x['mesh'] for x in f.nodes if 'mesh' in x]
    changes={}
    for i,p in enumerate(r.parts):
        name=p['name']
        if name not in ['V2_L window','V2_R window','V2_rail top B','V2_rail top A']:continue
        sign=1 if name in ('V2_L window','V2_rail top B') else -1
        K=sk[p['bone']][0]
        orig=base(p,sk)[p['f']].astype('f8')
        orig[:,:,0]*=sign
        # The two rods are not mirror copies. Derive X from each actual centre.
        level='400' if 'window' in name else '490'
        rod=next(q for q in r.parts if q['name']=='Rail door rod '+('L' if sign==1 else 'R')+' '+level)
        x=sign*base(rod,sk)[:,0]
        x0=float((x.max()+x.min())/2)
        x1=x0+14.7132
        if 'window' in name:
            y=minus(orig,slot([x0,-41.8],[105,-41.75],-66.1))
        else:
            y=minus(orig,slot([x0,48.2],[x1,48.25],-85.10))
            y=minus(y,slot([x1,48.25],[x1,29],-77.0))
        area=lambda x:np.linalg.norm(np.cross(x[:,1,:3]-x[:,0,:3],x[:,2,:3]-x[:,0,:3]),axis=1).sum()*.5
        changes[name]=dict(areaRatio=float(area(y)/area(orig)),faces=len(y))
        y[:,:,0]*=sign
        v=y.reshape(-1,6)
        v[:,3:]/=np.maximum(1e-8,np.linalg.norm(v[:,3:],axis=1,keepdims=True))
        pos=(v[:,:3]+V.C-K[:3,3])@K[:3,:3]*.001
        vals,index=np.unique(np.c_[pos,v[:,3:]@K[:3,:3]].astype('f4'),axis=0,return_inverse=True)
        prim=f.doc['meshes'][mids[i]]['primitives'][0];a=prim['attributes']
        assert set(a)=={'POSITION','NORMAL','JOINTS_0','WEIGHTS_0'}
        a.update(POSITION=f.put(vals[:,:3],bounds=True),NORMAL=f.put(vals[:,3:]),
                 WEIGHTS_0=f.put(np.tile([1,0,0,0],(len(vals),1))),
                 JOINTS_0=f.put(np.tile([f.joints.index(p['bone']),0,0,0],(len(vals),1)),5123))
        prim['indices']=f.put(index.ravel(),5125)
    assert len(changes)==4
    path=V.path(n,ROOT/'Models');path.parent.mkdir(exist_ok=True,parents=True)
    f.write(path);m=V.Rig(path)
    for old in edited(n).parent.glob('*.json'):
        data=read(old)
        if 'trial' in data:
            assert data['trial']==r.sha
            data['trial']=m.sha;save(path.parent/old.name,data)
        else:shutil.copyfile(old,path.parent/old.name)
    save(ROOT/'30-fit.json',dict(source=r.sha,sha=m.sha,changes=changes))
    print(m.sha,changes,flush=True)

def check():
    ctx=moderngl.create_standalone_context(require=430)
    for mod in [verify_fit,outside]:
        mod.original=edited;mod.edited=lambda n:V.path(n,ROOT/'Models');mod.FIT=ROOT
    verify_fit.verify('30',ctx)
    outside.compare_views('30',ctx);ctx.release()
    contacts.risk=pair_check.scope
    g=contacts.measure('30',ROOT/'Models',directory=ROOT)
    reference=read(FB/'local.json')
    old={k:v for k,v in read(FIT/'Receivers/30-times.json').items() if reference[k][1]}
    assert all(len(old.get(k,[]))==value[1] for k,value in reference.items())
    counts={k:[len(old.get(k,[])),len(g.get(k,[])),len(g.get(k,set())-set(old.get(k,[])))] for k in sorted(old.keys()|g.keys())}
    save(ROOT/'local.json',counts)
    print(counts,flush=True)
    assert not any(x[2] for x in counts.values())

if __name__=='__main__':
    for mode in sys.argv[1:]:
        if mode=='build':make()
        elif mode=='check':check()
        elif mode=='full':
            fleet.HERE=ROOT
            fleet.run('30','After')
