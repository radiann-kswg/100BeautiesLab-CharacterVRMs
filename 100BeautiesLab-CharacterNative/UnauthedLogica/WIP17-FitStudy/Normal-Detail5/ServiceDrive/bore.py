"""Cut receiver channels while keeping all original clip keys and moving rods."""
from contacts import *
from pathlib import Path
import shutil
from itertools import product
from scipy.spatial import cKDTree
HERE=Path(__file__).resolve().parent
TMP=Path('.cache/service-drive')
def baseline(n):return OUT/('Relief273' if n=='273' else '')/'Models'
def source(n):return V.path(n,baseline(n))
def covered(n,k):
    if n=='273':return k in ('V2_visor','EdgeVisor plate')
    if k.startswith(('EdgeJoint','EdgeRod')):return True
    return k.startswith('Rail door rod ') or (n!='30' and k.startswith('Shoe hinge arm '))
def route(n):
    src=source(n);r=V.Rig(src)
    f=V.File(src)
    folder=HERE/'Models'/src.parent.name
    folder.mkdir(parents=True,exist_ok=True)
    data=read(HERE/'Before'/(n+'.json'))
    assert data['sha']==r.sha
    parts=r.parts
    targets=defaultdict(set)
    for i,j,span in data['hits']:
        for a,b in [(i,j),(j,i)]:
            name=parts[a]['name']
            if not covered(n,parts[b]['name']):continue
            if name.startswith(('Rail door post ','Shoe door sleeve ','Shoe rod sleeve ','Armour core frame ','Armour side shell')):
                targets[a].add(b)
    change={};rejected={}
    frames=np.arange(1,88.001,.25)
    sk=r.skin(r.interpolate(frames))
    bind={k:x[:1] for k,x in sk.items()}
    def vals(p):return base(p,bind)[:,:3]
    meshids=[x['mesh'] for x in f.nodes if 'mesh' in x]
    for i,js in sorted(targets.items()):
        p=parts[i];name=p['name']
        x=metal(base(p,bind)[p['f']])
        if not x.is_volume:rejected[name]='open input';continue
        K=sk[p['bone']]
        cuts=[]
        for j in sorted(js):
            b=parts[j];B=sk[b['bone']]
            M=K[0]@np.linalg.inv(K)@B@np.linalg.inv(B[0])
            assert np.max(abs(M[:,:3,:3]-np.eye(3)))<.00005,name
            v=vals(b)
            # Sweep the convex profile and clearance of this guide through its relative translations.
            t=np.unique(np.round(M[:,:3,3],1),axis=0)
            if len(t)>8:t=t[ConvexHull(t,qhull_options='QJ').vertices]
            cloud=(t[:,None,:]+v[None,:,:]).reshape(-1,3)
            cloud=cloud[ConvexHull(cloud).vertices]
            corners=np.array(list(product([-.105,.105],repeat=3)))
            shape=profile((cloud[:,None,:]+corners).reshape(-1,3))
            cuts.append(shape)
        if not cuts:continue
        y=trimesh.boolean.difference([x]+cuts,engine='manifold')
        ratio=float(y.volume/x.volume)
        # A split guide has two jaws on the same carriage. Leave both in place.
        sleeve='sleeve' in name
        if y.body_count>x.body_count and not sleeve:
            bodies=sorted(y.split(only_watertight=False),key=lambda b:-b.volume)
            if bodies[0].volume>y.volume*.965:
                y=bodies[0];ratio=float(y.volume/x.volume)
        if not y.is_volume or ratio<(.32 if sleeve else .64) or y.body_count>(2 if sleeve else x.body_count):
            rejected[name]=[ratio,y.body_count,x.body_count];continue
        tri=surface(y).reshape(-1,6)
        pos=(tri[:,:3]+V.C-K[0,:3,3])@K[0,:3,:3]*.001
        normals=tri[:,3:]@K[0,:3,:3]
        mesh=f.doc['meshes'][meshids[i]]['primitives'][0]
        attrs=mesh['attributes']
        assert set(attrs)=={'POSITION','NORMAL','JOINTS_0','WEIGHTS_0'}
        vals6,idx=np.unique(np.c_[pos,normals].astype('f4'),axis=0,return_inverse=True)
        attrs.update(POSITION=f.put(vals6[:,:3],bounds=True),NORMAL=f.put(vals6[:,3:]),
                     WEIGHTS_0=f.put(np.tile([1,0,0,0],(len(vals6),1))),
                     JOINTS_0=f.put(np.tile([f.joints.index(p['bone']),0,0,0],(len(vals6),1)),5123))
        mesh['indices']=f.put(idx.ravel(),5125)
        change[name]=[round(ratio,6),len(y.faces)]
    dest=folder/src.name
    if change:f.write(dest)
    else:shutil.copyfile(src,dest)
    mod=V.Rig(dest)
    assert all(np.array_equal(mod.raw[k],x) for k,x in r.raw.items())
    for file in src.parent.glob('*.json'):
        o=read(file)
        if 'trial' in o:o['trial']=mod.sha
        save(folder/file.name,o)
    print(n,len(change),str(rejected)[:450],flush=True)
    save(HERE/(n+'-route.json'),dict(source=r.sha,sha=mod.sha,channels=change,unchanged=rejected))
if __name__=='__main__':
    for n in sys.argv[1:]:route(n)
