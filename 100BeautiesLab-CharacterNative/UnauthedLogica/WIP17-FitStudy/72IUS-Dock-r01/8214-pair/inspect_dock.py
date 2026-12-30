"""Read the saved VRM, sidecars and editable source independently, in mm."""
from collections import defaultdict
import bpy,bmesh,numpy as np
from mathutils.bvhtree import BVHTree
from vrm_io import AX,load,world,js,sha,dump,reflect,vec,mat_data
from pairs import broad

def tree(v,t):
    return BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
def apply(v,m):
    return v@m[:3,:3].T+m[:3,3]
def mm(x):
    r=x.copy()
    r[...,:3,:3]=AX.T@x[...,:3,:3]@AX
    r[...,:3,3]=x[...,:3,3]@AX*1000
    return r
class Read:
    def __init__(self,path):
        g,get=load(path);self.g=g;self.get=get
        self.names=[x['name'] for x in g['nodes'][:-1]]
        assert len(self.names)==len(set(self.names))
        skin=g['skins'][0]
        self.inv=get(skin['inverseBindMatrices']).astype(float).reshape(-1,4,4).transpose(0,2,1)
        assert skin['joints']==list(range(len(self.names)))
        assert np.max(abs(world(g['nodes'],{})[:-1]@self.inv-np.eye(4)))<1e-6
        self.parts=defaultdict(list);self.bones={}
        for pr in g['meshes'][0]['primitives']:
            a=pr['attributes']
            v=get(a['POSITION']).astype(float)@AX*1000
            n=get(a['NORMAL'])@AX
            j=get(a['JOINTS_0'])[:,0];w=get(a['WEIGHTS_0'])
            assert (w==[1,0,0,0]).all() and np.max(abs(np.linalg.norm(n,axis=1)-1))<1e-5
            faces=get(pr['indices']).reshape(-1,3).astype('i')
            used=off=0
            for label,i,count,nt,slot in pr['extras']['parts']:
                assert i==used and (j[i:i+count]==j[i]).all()
                t=faces[off:off+nt]-i
                assert t.min()>=0 and t.max()<count and self.bones.setdefault(label,int(j[i]))==j[i]
                self.parts[label].append((v[i:i+count],t,n[i:i+count],pr['material'],slot))
                off+=nt;used+=count
            assert off==len(faces) and used==len(v)
        self.xyz=[];self.tri=[];self.labels=list(self.parts)
        self.keys=np.array([self.bones[x] for x in self.labels])
        for parts in self.parts.values():
            vv=[];tt=[];total=0
            for v,t,*_ in parts:
                vv.append(v);tt.append(t+total);total+=len(v)
            self.xyz.append(np.vstack(vv));self.tri.append(np.vstack(tt))
    def clip(self,side,name,frames,first=False):
        c=js(side)
        assert c['frames']==frames and c['fps']==24 and side.name.startswith(c['model']+'-')
        table={}
        for tr in c['tracks']:
            key='rotation' if tr['rotation'] else 'translation'
            arr=np.asarray(tr['data'],'f').reshape(frames,-1)*reflect(key)
            if tr['rotation']:assert np.max(abs(np.linalg.norm(arr,axis=1)-1))<1e-6
            table[self.names.index(tr['bone']),key]=arr
        a=next(an for an in self.g['animations'] if an['name']==name)
        assert len(a['channels'])==len(table)==2*(len(self.names)-19)
        for ch in a['channels']:
            t=ch['target'];s=a['samplers'][ch['sampler']]
            assert np.array_equal(self.get(s['output']),table[t['node'],t['path']])
            assert np.array_equal(self.get(s['input']).ravel(),np.asarray(np.arange(frames)/24,'f'))
        poses=np.array([world(self.g['nodes'],{k:v[f] for k,v in table.items()})[:-1] for f in range(1 if first else frames)])
        return mm(poses),mm(poses@self.inv)

def round_trip(d,r,pose,skin):
    bpy.ops.wm.open_mainfile(filepath=str(d.blend),load_ui=False)
    sc=bpy.context.scene
    assert sorted(r.labels)==sorted(o.name for o in sc.objects if o.type=='MESH')
    bad=[];maxerr=0.
    sc.frame_set(1)
    for label,parts in r.parts.items():
        o=sc.objects[label];me=o.data
        assert o.parent.name==r.names[r.bones[label]] and not o.modifiers and not me.shape_keys
        bm=bmesh.new();bm.from_mesh(me)
        if not all(e.is_manifold for e in bm.edges) or bm.calc_volume(signed=True)<=0:bad.append(label)
        bm.free()
        co=apply(vec(me.vertices,'co',3),np.array(o.matrix_world))
        f=vec(me.loop_triangles,'vertices',3,'i')
        slot=vec(me.loop_triangles,'material_index',1,'i').ravel()
        for v,t,n,mi,s in parts:
            assert r.g['materials'][mi]==mat_data(me.materials[s])
            dv=apply(v,skin[0,r.bones[label]])[t]-co[f[slot==s]]
            maxerr=max(maxerr,float(np.linalg.norm(dv,axis=2).max()))
    print('Bind deviation mm',maxerr,'invalid solids',bad,flush=True)
    assert maxerr<.002
    err=0.
    for i,p in enumerate(pose):
        sc.frame_set(i+1)
        m=np.array([np.array(sc.objects[n].matrix_world) for n in r.names[19:]])
        err=max(err,float(abs(m-p[19:]).max()))
    assert err<.002,err
    return dict(bindMm=maxerr,maxMatrixComponentMmOrUnit=err,invalidSolids=bad)

def collisions(r,skin):
    low=np.array([v.min(0) for v in r.xyz])
    high=np.array([v.max(0) for v in r.xyz])
    rot=skin[:,r.keys,:3,:3]
    mid=(rot@((low+high)*.5)[...,None])[...,0]+skin[:,r.keys][:,:,:3,3]
    radius=(abs(rot)@((high-low)*.5)[...,None])[...,0]+.0002
    boxes=np.concatenate([mid-radius,mid+radius],axis=2)
    candidates=broad(boxes)
    hits={};fixed={};tests=0
    # A relative motion changes only when the skin matrices cease to coincide.
    diff=np.max(abs(skin[:,:,None]-skin[:,None,:]),axis=(0,3,4))
    move=diff>.0005
    memo={};trees={};coords={}
    for k,row in enumerate(candidates):
        def get(i):
            stamp=skin[k,r.keys[i]].tobytes()
            if i not in trees or trees[i][0]!=stamp:
                coords[i]=apply(r.xyz[i],skin[k,r.keys[i]])
                trees[i]=(stamp,tree(coords[i],r.tri[i]))
            return trees[i][1]
        for i,j in zip(*np.nonzero(row)):
            a,b=r.keys[i],r.keys[j]
            moving=move[a,b]
            if k and not moving:continue
            stamp=(skin[k,a].tobytes(),skin[k,b].tobytes())
            if (i,j) not in memo or memo[i,j][0]!=stamp:
                t,u=get(i),get(j);tests+=1
                n=len(t.overlap(u));inside=False
                if not n:
                    for l,h,bvh in ((i,j,u),(j,i,t)):
                        if (boxes[k,l,:3]>=boxes[k,h,:3]).all() and (boxes[k,l,3:]<=boxes[k,h,3:]).all():
                            votes=0
                            for ray in [(1,.357,.188),(-.18,1,.31),(.38,-.299,1)]:
                                normal=bvh.ray_cast(coords[l][0],ray)[1]
                                votes+=int(normal is not None and normal.dot(ray)>0)
                            if votes>=2:inside=True
                memo[i,j]=stamp,n,inside
            _,n,inside=memo[i,j]
            if n or inside:
                key=r.labels[i]+' / '+r.labels[j]
                if moving:hits.setdefault(key,[]).append(k+1)
                else:fixed[key]=[n,inside]
    print('BVH tests',tests,'fixed',len(fixed),'moving',list(hits)[:16],flush=True)
    return dict(tests=tests,fixed=fixed,moving=hits)

def route(d,r,pose,skin,n,normal):
    socket=r.names.index('DockSocket')
    centers=pose[:,socket,:3,3]+[0,0,174.7]
    core=[apply(v,normal[k]) for k,v in zip(n.keys,n.xyz)]
    v=np.vstack(core)
    radius=float(np.linalg.norm(v-[0,0,174.7],axis=1).max())
    assert 174<radius<175
    isea=next(i for i,s in enumerate(r.labels) if s.endswith(' • Seat'))
    a=apply(r.xyz[isea],skin[0,r.keys[isea]])
    base=pose[0,socket,:3,3]
    seat=tree(a,r.tri[isea])
    gap=float(base[2]+v[:,2].min()-a[:,2].max())
    touches=sum(len(seat.overlap(tree(p+base,t))) for p,t in zip(core,n.tri) if p[:,2].min()<.01)
    contact=v[v[:,2]<=v[:,2].min()+.001]+base
    errors=[seat.find_nearest(p)[3] for p in contact]
    assert abs(gap)<.001 and max(errors)<.001
    assert np.max(abs(skin[:,r.keys[isea],:3,3]-skin[:,socket,:3,3]))<.001
    print('Seat',gap,touches,'radius',radius,flush=True)
    # For the tray all motions are translations. Sample each relative centre line
    # at <=0.5 mm and subtract half a step (distance to a mesh is 1-Lipschitz).
    assert np.max(abs(skin[96:,:,:3,:3]-np.eye(3)))<1e-6
    nearest=1e10;lower=1e10;who=None;points=0
    for i,(xyz,k) in enumerate(zip(r.xyz,r.keys)):
        if i==isea:continue
        path=((centers-skin[:,k,:3,3])[:,None,:]@skin[:,k,:3,:3])[:,0,:]
        lo=xyz.min(0);hi=xyz.max(0)
        if np.linalg.norm(np.maximum(0,np.maximum(lo-path.max(0),path.min(0)-hi)))>min(185,nearest+.3):continue
        tr=tree(xyz,r.tri[i])
        def probe(p,step):
            nonlocal nearest,lower,who,points
            if np.linalg.norm(np.maximum(0,np.maximum(lo-p,p-hi)))>min(185,nearest+.3):return
            dist=tr.find_nearest(p)[3];points+=1
            if dist<nearest:nearest=dist;who=r.labels[i]
            lower=min(lower,dist-step*.5)
        for p in np.unique(path[:96],axis=0):probe(p,0)
        # Translation stages use identical timing. Sample each serialized LINEAR segment.
        for p,q in zip(path[96:183],path[97:184]):
            length=np.linalg.norm(q-p)
            if length<1e-6:continue
            steps=int(np.ceil(length/.5))
            for j in range(steps+1):probe(p+(q-p)*(j/steps),length/steps)
        probe(path[96],0)
    print('Nearest',who,nearest,'path clearance lower',lower-radius,flush=True)
    return dict(radiusMm=radius,seatTrianglePairs=touches,seatGapMm=gap,bottomVertices=len(contact),
                maxContactDistanceMm=max(errors),nearestPart=who,nearestMm=nearest,
                sampled=points,clearanceLowerMm=lower-radius-.002,
                centerClosedMm=centers[96].tolist(),centerOutMm=centers[183].tolist())

def verify(d,render):
    r=Read(d.vrm);n=Read(d.closed)
    folder=d.out
    written=js(folder/'sources.json')
    assert all(written[k]==v for k,v in d.sources.items() if k!='vrm_io.py')
    print('Reader',d.sources['vrm_io.py'],'writer',written['vrm_io.py'],flush=True)
    def file(key):return folder/(d.model+'-'+key+'.json')
    ext=r.g['extensions']['VRMC_vrm']
    original=load(d.ref)[0]
    assert ext==dict(original['extensions']['VRMC_vrm'],meta=dict(original['extensions']['VRMC_vrm']['meta'],name=d.model,version=d.version))
    assert js(file('lights'))==dict(js(d.motions['lights']),model=d.model)
    for name in ['cycle','tray']:
        old=js(d.motions[name]);new=js(file(name))
        assert old['tracks']==[tr for tr in new['tracks'] if not tr['bone'].startswith('Dock')]
    _,normal=n.clip(d.motions['motion'],'CoreDeploy',205,True)
    p1,s1=r.clip(file('cycle'),'cycle',96)
    p2,s2=r.clip(file('tray'),'tray',205)
    assert np.array_equal(p2,p2[::-1]) and (p2[87:118]==p2[87]).all()
    assert np.array_equal(p1[0],p2[0]) and np.array_equal(p1[-1],p2[0])
    pose=np.concatenate([p1,p2]);skin=np.concatenate([s1,s2])
    for i,label in enumerate(r.names):
        if label.startswith('Dock') and label!='DockSocket':
            expected=[d.offset(label,f) for f in range(1,206)]
            assert np.max(abs(s2[:,i,:3,3]-expected))<.001
    if d.task!='render':
        rt=round_trip(d,r,pose,skin)
        hit=collisions(r,skin)
        fit=route(d,r,pose,skin,n,normal[0])
        report=dict(model=d.model,version=d.version,reader=d.sources['vrm_io.py'],triangles=sum(map(len,r.tri)),meshes=len(r.labels),
                    frames=dict(cycle=96,tray=205),bones=len(r.names),roundTrip=rt,fit=fit,
                    files={p.name:sha(p) for p in [d.blend,d.vrm,file('tray'),file('cycle'),file('lights')]},**hit)
        dump(folder/'check.json',report,True)
        assert not hit['moving'] and not rt['invalidSolids'] and fit['clearanceLowerMm']>0
    if render:
        accepted=js(folder/'check.json')
        assert not accepted['moving'] and not accepted['roundTrip']['invalidSolids']
        assert accepted['fit']['clearanceLowerMm']>0 and accepted['files'][d.vrm.name]==sha(d.vrm)
        from payload import combine
        from review import shoot
        loaded=combine(d,r,p2,s2,n,normal[0])
        shoot(d,loaded,p2,s2,n,normal[0])
