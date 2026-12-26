"""Read back the 12 rigged alternatives. Only test service parts vs other bones."""
import bpy,sys,json,hashlib,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Matrix
from pathlib import Path
from collections import defaultdict

def test(root,n):
    src=root/n/(n+'-service.blend')
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    sc=bpy.context.scene
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    buckets=defaultdict(list)
    for o in sc.objects:
        if o.type!='MESH':continue
        assert len(o.vertex_groups)==1
        key=o.vertex_groups[0].name
        service=bool(o.get('mount'))
        if service:
            assert key==o['mount'] and all(len(v.groups)==1 and v.groups[0].weight==1 for v in o.data.vertices)
            assert any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers)
        for mod in o.modifiers:mod.show_viewport=False
        buckets[service,key].append(o)
    def mesh(items):
        vv=[];ff=[]
        for o in items:
            start=len(vv)
            vv.extend([tuple(o.matrix_world@v.co) for v in o.data.vertices])
            ff.extend([[start+i for i in f.vertices] for f in o.data.polygons])
        a=np.array(vv)*1000
        return a,ff,a.min(0),a.max(0)
    base={k:mesh(objects) for (d,k),objects in buckets.items() if not d}
    extra={k:mesh(objects) for (d,k),objects in buckets.items() if d}
    extra_bvh={k:BVHTree.FromPolygons(v.tolist(),f) for k,(v,f,_,_) in extra.items()}
    bounds={k:np.array([[x,y,z] for x in (a[0],b[0]) for y in (a[1],b[1]) for z in (a[2],b[2])]) for k,(_,_,a,b) in base.items()}
    result={'file':hashlib.sha256(src.read_bytes()).hexdigest(),'parts':len(extra_bvh),'actions':{}}
    assert len(extra)>0
    allkeys=sorted(set(base)|set(extra))
    pb=[rig.pose.bones[k] for k in allkeys]
    inv=[p.bone.matrix_local.inverted() for p in pb]
    assert not rig.animation_data.nla_tracks
    for action in list(bpy.data.actions):
        rig.animation_data.action=None
        for p in rig.pose.bones:p.matrix_basis=Matrix.Identity(4)
        rig.animation_data.action=action
        a,b=map(round,action.frame_range)
        poses=[]
        for frame in range(a,b+1):
            sc.frame_set(frame)
            poses.append([tuple(tuple(row) for row in p.matrix@m) for p,m in zip(pb,inv)])
        poses=np.array(poses);poses[:,:,:3,3]*=1000
        transforms={k:poses[:,j] for j,k in enumerate(allkeys)}
        hits={}
        for k,(u,ff,lo,hi) in extra.items():
            assert np.abs(np.linalg.det(transforms[k][:,:3,:3])-1).max()<1e-4
            flip=np.linalg.inv(transforms[k])
            for j,v in base.items():
                if j==k:continue
                rel=flip@transforms[j]
                pts=bounds[j]@rel[:,:3,:3].transpose(0,2,1)+rel[:,None,:3,3]
                valid=((pts.max(1)>=lo)&(pts.min(1)<=hi)).all(1)
                if not valid.any():continue
                frames=np.flatnonzero(valid)
                _,ids=np.unique(np.round(rel[frames],5),axis=0,return_index=True)
                for t in frames[sorted(ids)]:
                    mat=rel[t]
                    other=v[0]@mat[:3,:3].T+mat[:3,3]
                    if extra_bvh[k].overlap(BVHTree.FromPolygons(other.tolist(),v[1])):
                        hits[k+' / '+j]=int(t+a)
                        break
        result['actions'][action.name]=dict(start=a,end=b,hits=hits)
        print('PLAY',n,action.name,a,b,hits,flush=True)
    assert len(result['actions'])>=2
    (root/n/'motion.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
root, *units=sys.argv[sys.argv.index('--')+1:]
for unit in units:test(Path(root).resolve(),unit)
