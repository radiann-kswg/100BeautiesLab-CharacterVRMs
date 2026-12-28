"""Local door relief in closed glTF millimetres; ServiceFit is read-only."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'ServiceFit'))
from build_fit import *
import verify_fit, outside

def make():
    n='30'
    r=V.Rig(edited(n));f=V.File(edited(n))
    assert r.sha==read(FIT/'30-verify.json')['sha']
    sk=r.skin({k:v[:1] for k,v in r.raw.items()})
    mids=[x['mesh'] for x in f.nodes if 'mesh' in x]
    changes={}
    for i,p in enumerate(r.parts):
        name=p['name']
        if name not in ['Armour back shell A Door A L','Armour back shell A Door A R']:continue
        sign=1 if name.endswith(' L') else -1
        m=shape(r,sk,i)
        cutters=[]
        # Open slot to the free edge; rounded ends, not a blind hole.
        for h in [-41.65,48.35]:
            corners=[]
            for j in [-1,1]:
                c=trimesh.creation.cylinder(radius=.72,height=20,sections=24)
                corners.append(c.apply_translation([sign*71.32,h+2.50*j,-149.95]))
            cutters.append(trimesh.util.concatenate([*corners,box(sign*82,h,-149.95,16,6.44,20)]).convex_hull)
        y=cut(m,*cutters)
        assert y.is_volume and y.body_count==1 and y.volume/m.volume>.97
        K=sk[p['bone']][0]
        v=surface(y).reshape(-1,6)
        pos=(v[:,:3]+V.C-K[:3,3])@K[:3,:3]*.001
        vals,index=np.unique(np.c_[pos,v[:,3:]@K[:3,:3]].astype('f4'),axis=0,return_inverse=True)
        prim=f.doc['meshes'][mids[i]]['primitives'][0];a=prim['attributes']
        assert set(a)=={'POSITION','NORMAL','JOINTS_0','WEIGHTS_0'}
        a.update(POSITION=f.put(vals[:,:3],bounds=True),NORMAL=f.put(vals[:,3:]),
                 WEIGHTS_0=f.put(np.tile([1,0,0,0],(len(vals),1))),
                 JOINTS_0=f.put(np.tile([f.joints.index(p['bone']),0,0,0],(len(vals),1)),5123))
        prim['indices']=f.put(index.ravel(),5125)
        changes[name]=dict(volumeRatio=float(y.volume/m.volume),faces=len(y.faces))
    assert len(changes)==2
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
    old=read(FIT/'Receivers/30-times.json')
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
