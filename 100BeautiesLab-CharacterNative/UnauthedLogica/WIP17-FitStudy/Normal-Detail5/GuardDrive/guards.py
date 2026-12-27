from pads import *
from tune import OUT,PAD,RUN
from scipy.spatial import ConvexHull
import trimesh

def unit(x):return x/np.linalg.norm(x)
def curved(s,a,b):
    x,y=np.meshgrid(np.arange(98,105),np.arange(a,b+1))
    p=np.stack([s*x,y,-np.sqrt(174.85**2-x*x-y*y)],2).reshape(-1,3)
    # Keep the middle of each arc attached to its carrier.
    axis=unit(p.mean(0))
    return np.vstack([p,p-.26*axis])
def surface(mesh):
    return np.concatenate([np.asarray(mesh.triangles),np.repeat(mesh.face_normals[:,None,:],3,axis=1)],2)
def metal(t):
    x=trimesh.Trimesh(t[:,:,:3].reshape(-1,3),np.arange(len(t)*3).reshape(-1,3))
    x.merge_vertices(digits_vertex=4)
    return x
def profile(allpts):return trimesh.convex.convex_hull(allpts)
def routed(x,holes):
    assert x.is_volume
    m=trimesh.boolean.difference([x]+holes,engine='manifold')
    assert m.is_volume
    return surface(m)
Y=np.array([0.,1.,0.])
def base(p,sk):
    M=sk[p['bone']][0]
    return np.c_[p['v']@M[:3,:3].T*1000+M[:3,3]-V.C,p['n']@M[:3,:3].T]
def build(n):
    src=V.path(n,PAD/'Models')
    f=V.File(src);d=f.doc
    d['animations']=[a for a in d['animations'] if a['name'] not in ('CoreForward','CoreReverse')]
    r=V.Rig(src)
    tr={k:x[:1] for k,x in r.raw.items()}
    sk=r.skin(tr);world=r.world(tr)
    ibms=list(f.get(f.skin['inverseBindMatrices']))
    byname={p['name']:(p,i) for p,i in zip(r.parts,[x['mesh'] for x in f.nodes if 'mesh'in x])}
    out=OUT/'Sources'/src.parent.name
    out.mkdir(parents=True,exist_ok=True)
    tag=src.parent.name
    motion=read(src.parent/(tag+'-motion.json'))
    F=1+np.minimum(np.arange(205),np.arange(204,-1,-1))
    ledger=[]
    def joint(j,name,mm,rot=None,pivot=None):
        idx=len(f.nodes);node=dict(name=name)
        f.nodes[j].setdefault('children',[]).append(idx)
        f.nodes.append(node)
        ibm=ibms[f.joints.index(j)].copy()
        W=world[j][0]
        xyz=mm@W[:3,:3]*.001
        if pivot is not None:
            origin=(pivot+V.C-W[:3,3])@W[:3,:3]*.001
            node['translation']=origin.tolist()
            ibm[12:15]-=origin
            xyz+=origin
        f.joints.append(idx);ibms.append(ibm)
        vals={'translation':xyz}
        if rot is not None:
            vals['rotation']=R.from_rotvec(rot@W[:3,:3]).as_quat()
        for prop,x in vals.items():
            unity=x*([-1,1,1] if prop=='translation' else [1,-1,-1,1])
            motion['tracks'].append(dict(bone=name,rotation=prop=='rotation',data=unity.ravel().round(10).tolist()))
            for clip in d['animations']:
                pose=x if clip['name']=='CoreDeploy' else x[:1]
                clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=idx,path=prop)))
                clip['samplers'].append(dict(input=f.put(np.arange(len(pose))/24,bounds=True),output=f.put(pose),interpolation='LINEAR'))
        return idx
    def assign(p,idx,tri,name=None):
        M=sk[p['bone']][0];u=tri.reshape(-1,6)
        coords=(u[:,:3]+V.C-M[:3,3])@M[:3,:3]*.001
        normal=u[:,3:]@M[:3,:3];normal/=np.linalg.norm(normal,axis=1)[:,None]
        vals,rev=np.unique(np.c_[coords,normal].astype('f4'),axis=0,return_inverse=True)
        attrs=dict(POSITION=f.put(vals[:,:3],bounds=True),NORMAL=f.put(vals[:,3:]),
           WEIGHTS_0=f.put(np.tile([1,0,0,0],(len(vals),1))),
           JOINTS_0=f.put(np.tile([f.joints.index(idx),0,0,0],(len(vals),1)),5123))
        prim=dict(attributes=attrs,material=p['mat'],indices=f.put(rev.ravel(),5125))
        if name:
            d['scenes'][0]['nodes'].append(len(f.nodes))
            f.nodes.append(dict(name=name,mesh=len(d['meshes']),skin=0))
            d['meshes'].append(dict(name=name,primitives=[prim]))
        else:
            d['meshes'][byname[p['name']][1]]['primitives']=[prim]

    def move(name,host,geo,shift,angle=None,pivot=None):
        p=byname[host][0];idx=joint(p['bone'],name,shift,angle,pivot)
        assign(p,idx,geo,name+' shoe')
        ledger.append(name)
    if n=='280':
        for suffix in ['60','-60']:
            name='Rail display rod 524 '+suffix
            p,i=byname[name];v=base(p,sk)
            s=np.sign(v[:,0].mean())
            pivot=np.array([s*42,41.5752,156.2115])
            u=np.clip((F-1)/2.5,0,1)*np.clip((10-F)/2.5,0,1)
            angle=-s*np.radians(24)*(u*u*(3-2*u))
            k='Swing524'+('L' if s>0 else 'R')
            idx=joint(p['bone'],k,np.zeros((205,3)),angle[:,None]*Y,pivot)
            prim=d['meshes'][i]['primitives'][0]['attributes']
            prim['JOINTS_0']=f.put(np.tile([f.joints.index(idx),0,0,0],(len(v),1)),5123)
            ledger.append(k)
    if n in ['11','280']:
        name='V2_visor' if n=='11' else '280 Display housing'
        p=byname[name][0]
        v=base(p,sk);tri=v[p['f']]
        chosen=np.zeros(len(tri),bool)
        if n=='11':
            chosen[read(OUT/'visor.json')]=True
            assert chosen.sum()==47 and abs(tri[chosen,:,0]-.378).max()<24.01
            travel=1.
        else:
            chosen=(tri[:,:,1]>72).all(1)
            assert chosen.sum()==288
            travel=1.25
        cut=tri[chosen]
        # Extend the existing rim with a sliding skirt, keep a recessed support.
        if n=='280':
            # Separate the top rim with a horizontal bearing gap. Do not extrude into the doors.
            shell=metal(tri)
            def cap(y):
                return trimesh.creation.box([160,8,60],transform=trimesh.transformations.translation_matrix([0,y+4,155]))
            strip=surface(trimesh.boolean.intersection([shell,cap(73.5)],engine='manifold'))
            assign(p,p['bone'],routed(shell,[cap(73.46)]))
        else:
            pocket=.30
            assign(p,p['bone'],np.concatenate([tri[~chosen],shift(cut,pocket),flip(wall(cut,pocket))]))
            # Machine a small running clearance around each projected island.
            import manifold3d as mf
            blank=metal(np.concatenate([cut,flip(shift(cut,.18)),wall(cut,.18)]))
            pieces=[]
            for part in blank.split(only_watertight=False):
                assert part.is_volume
                solid=mf.Manifold(mf.Mesh(np.asarray(part.vertices,'f4'),np.asarray(part.faces,'u4')))
                outline=solid.project().offset(-.035, mf.JoinType.Miter)
                shaped=(solid ^ outline.extrude(200)).to_mesh()
                x=trimesh.Trimesh(shaped.vert_properties[:,:3],shaped.tri_verts)
                assert x.is_volume
                pieces.append(surface(x))
            strip=np.concatenate(pieces)
        move('Guard'+n,name,strip,travel*(1-ease((F[:,None]-1)/3))*Z)
    if n=='273':
        for sign,label in [(1,'L'),(-1,'R')]:
            host='Armour back shell Door A '+label
            p=byname[host][0]
            body=metal(base(p,sk)[p['f']])
            cuts=[]
            for i,(a,b) in enumerate([(43,51),(-47,-40),(-60,-56)]):
                face=curved(sign,a,b)
                alpha=np.deg2rad(6*sign)*ease((F-2)/6)
                rr=R.from_rotvec(alpha[:,None]*Y)
                slide=rr.apply(-5*ease((F[:,None]-7)/4)*unit(face.mean(0)))
                # The pivot is at the original core centre. Cut a swept recess with 0.12 mm play.
                swept=np.vstack([q.apply(face)+dx for q,dx in zip(rr[:12],slide[:12])])
                cuts.append(profile(np.vstack([swept+e for e in np.vstack([np.eye(3),-np.eye(3)])*.16])))
                move('Guard273'+label+str(i),host,surface(profile(face)),slide,alpha[:,None]*Y,np.zeros(3))
            assign(p,p['bone'],routed(body,cuts))
    f.skin['inverseBindMatrices']=f.put(ibms)
    dest=out/src.name;f.write(dest)
    check=V.Rig(dest)
    for k,x in r.raw.items():assert np.array_equal(x,check.raw[k]),k
    for ext in ['surface','balance','rest','motion']:
        data=motion if ext=='motion' else read(src.parent/(tag+'-'+ext+'.json'))
        if 'trial'in data:data['trial']=check.sha
        save(out/(tag+'-'+ext+'.json'),data)
    print(n,ledger,check.sha[:12],flush=True)
if __name__=='__main__':
    for n in sys.argv[1:] or ['280','11','273']:build(n)
