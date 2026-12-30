"""Full integer-key round trip and relative-motion collision check."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from read_rig import *
from mathutils.bvhtree import BVHTree
from collections import Counter

def tree(v,f):return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
def apply(v,m):return v@m[:3,:3].T+m[:3,3]
def check(num,armed):
    d,model,path,src=info(num,armed)
    rig=Rig(num,armed)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    sc=bpy.context.scene
    before=js(src.parent/'inspection.json')
    if not armed:
        stamp=js(src.parent/'stamp.json')
        assert stamp['blend']==sha(src) and rig.joints[stamp['plate']]==rig.joints[stamp['label']]==rig.names.index(stamp['bone'])
    assert sha(src)==before.get('blend',before.get('blend_sha256'))
    names=sorted(rig.geom)
    assert names==sorted(o.name for o in sc.objects if o.type=='MESH')
    faces=[];ref=[];bind=[];keys=[];count=0
    for name in names:
        o=sc.objects[name];me=o.data
        k=rig.joints[name];keys.append(k)
        assert o.parent.name==rig.names[k] and not o.modifiers and not me.shape_keys
        co=vec(me.vertices,'co',3).astype(float)
        orig=vec(me.loop_triangles,'vertices',3,'i')
        slots=vec(me.loop_triangles,'material_index',1,'i').ravel()
        verts=[];fs=[];sources=[];n=0
        for v,normal,f,mi,slot in rig.geom[name]:
            assert rig.g['materials'][mi]==mat_data(me.materials[slot])
            idx=orig[slots==slot]; vi=np.empty(len(v),'i'); vi[f]=idx
            assert np.array_equal(vi[f],idx)
            sources.append(co[vi]);verts.append(v);fs.append(f+n);n+=len(v)
        assert sum(map(len,fs))==len(orig)
        faces.append(np.vstack(fs));count+=len(orig)
        ref.append(np.vstack(sources));bind.append(np.vstack(verts))
    assert count==before['triangles'] and count<=(250000 if armed else 300000)
    assert len(rig.skin)==sc.frame_end and sc.render.fps==24
    print('CHECK',model,len(names),count,len(rig.skin),flush=True)
    # Relative transforms in the first pose's world coordinates.
    fixed={};hits=defaultdict(list);cache={};seen={};rows=[];move={};fit={};core=None
    def active(k,l):
        if k==l:return False
        if (k,l) not in move:
            a=rig.poses[:,k];b=rig.poses[:,l]
            rel=np.linalg.inv(a)@b
            move[k,l]=bool(np.max(abs(rel[:,:3,3]-rel[0,:3,3]))>1e-6 or np.max(abs(rel[:,:3,:3]-rel[0,:3,:3]))>1e-6)
        return move[k,l]
    if armed:
        center=np.array(sc['core_mm']);fit=dict(designCenterMm=center.tolist(),nearestNonSeatMm=1e8)
    for frame,skin in enumerate(rig.skin,1):
        sc.frame_set(frame)
        xf={k:np.array(sc.objects[rig.names[k]].matrix_world) for k in set(keys)}
        token=(skin.tobytes(),np.array(list(xf.values())).tobytes())
        if token in seen:
            old=seen[token];rows.append(dict(rows[old-1],frame=frame,identicalTo=old))
            for events in hits.values():
                if old in events:events.append(frame)
            continue
        seen[token]=frame
        xyz=[];err=0
        for k,v,a in zip(keys,bind,ref):
            x=(apply(v,skin[k])@AX)*1000
            delta=x-apply(a,xf[k])
            err=max(err,float(np.max(np.einsum('ij,ij->i',delta,delta))))
            xyz.append(x)
        err=err**.5
        assert err<.002,(frame,err)
        lo=np.array([x.min(0) for x in xyz]);hi=np.array([x.max(0) for x in xyz])
        floor=lo[:,2].min();top=hi[:,2].max()
        row=dict(frame=frame,floorMm=floor,heightMm=top-floor,maxVertexErrorMm=err,movingPairs=0)
        if not armed and frame in (1,len(rig.skin)):
            row['diameterMm']=2*np.linalg.norm(np.vstack(xyz)-[0,0,174.7],axis=1).max()
            assert round(row['diameterMm'],1)==349.6
            if frame==1:core=[(x-[0,0,174.7],f) for x,f in zip(xyz,faces)]
        if armed and frame==1:
            row['bodyMm']=max(z for z,k in zip(hi[:,2],keys) if rig.names[k]!='Organ')-floor
            if num=='8214':assert abs(row['bodyMm']-1520)<.002
        trees={}
        def get(i):
            if i not in trees:trees[i]=tree(xyz[i],faces[i])
            return trees[i]
        if armed:
            dist=np.linalg.norm(np.maximum(0,np.maximum(lo-center,center-hi)),axis=1)
            for i in np.argsort(dist):
                if dist[i]>=fit['nearestNonSeatMm']+.001:break
                if 'Seat' in names[i]:continue
                r=get(i).find_nearest(center)[3]
                if r<fit['nearestNonSeatMm']:fit.update(nearestNonSeatMm=r,part=names[i],frame=frame)
            if frame==1:
                parts=[(names[i],get(i)) for i in np.where(dist<176)[0]]
                contact=Counter()
                for v,f in closed:
                    other=tree(v+center-[0,0,.3],f)
                    for label,tr in parts:
                        c=len(tr.overlap(other))
                        if c:contact[label]+=c
                fit['surfacePairsByPart']=dict(contact)
                assert all('Seat' in name for name in contact)
        # Sweep on X. Only fixed pairs at F1 need a BVH test.
        order=np.argsort(lo[:,0]);low=lo[order];high=hi[order]
        end=np.searchsorted(low[:,0],high[:,0],side='right')
        for z,i in enumerate(order):
            if end[z]<=z+1:continue
            sl=slice(z+1,end[z])
            ix=np.flatnonzero((low[sl,1]<=hi[i,1])&(high[sl,1]>=lo[i,1])&(low[sl,2]<=hi[i,2])&(high[sl,2]>=lo[i,2]))
            for j in order[sl][ix]:
                a,b=sorted((int(i),int(j)));k,l=keys[a],keys[b]
                moving=active(k,l)
                if not moving and frame!=1:continue
                stamp=(skin[k].tobytes(),skin[l].tobytes())
                if (a,b) not in cache or cache[a,b][0]!=stamp:
                    c=len(get(a).overlap(get(b)));inside=False
                    if not c:
                        for x,y in ((a,b),(b,a)):
                            if (lo[x]>=lo[y]).all() and (hi[x]<=hi[y]).all():
                                votes=0
                                for ray in [(1,.357,.188),(-.18,1,.31),(.38,-.299,1)]:
                                    normal=get(y).ray_cast(xyz[x][0],ray)[1]
                                    votes+=int(normal is not None and normal.dot(ray)>0)
                                if votes>=2:inside=True
                    cache[a,b]=stamp,c,inside
                _,c,inside=cache[a,b]
                if c or inside:
                    desc=names[a]+' / '+names[b]
                    if moving:hits[desc].append(frame);row['movingPairs']+=1
                    else:fixed[desc]=[c,inside]
        rows.append(row)
        if frame%30==1:print(model,frame,err,len(hits),flush=True)
    standing=rows[0 if armed else 87]
    assert abs(standing['heightMm']-HEIGHT[num][armed])<.002
    if armed:assert fit['nearestNonSeatMm']>=175
    else:assert rows[-1]['diameterMm']==rows[0]['diameterMm']
    result=dict(model=model,version=version(armed),materials=len(rig.g['materials']),files={p.name:sha(p) for p in rig.files},source=sha(src),
        reference=sha(TS if armed else TN),triangles=count,bones=len(rig.names),humanoid=19,weightedBones=len(set(keys)),
        groups=len(rig.names)-19,meshes=len(names),frames=len(rows),uniquePoses=len(seen),heightMm=standing['heightMm'],
        bodyMm=standing.get('bodyMm'),diameterMm=rows[0].get('diameterMm'),floorRangeMm=[min(x['floorMm'] for x in rows),max(x['floorMm'] for x in rows)],
        maxVertexErrorMm=max(x['maxVertexErrorMm'] for x in rows),movingPairs=len(hits),fixedPairs=len(fixed),fit=fit,
        clips={k:len(v) for k,v in rig.clips.items()},moving=hits,fixed=fixed,readback=rows)
    dump(d/'vrm-check.json',result,True)
    print('RESULT',str({k:v for k,v in result.items() if k not in ['readback','fixed','files','source','reference']})[:1300],flush=True)
    assert not hits
    return core

if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    build='--export' in args
    if build:args.remove('--export')
    normal_only='--normal-only' in args
    if normal_only:args.remove('--normal-only')
    forms=(False,) if normal_only else (False,True)
    for num in args:
        if build and num!='8214':
            for a in forms:
                d,model,p,_=info('8214',a)
                r=js(d/'vrm-check.json')
                assert r['movingPairs']==0 and all(sha(d/f)==h for f,h in r['files'].items())
        if build:
            for a in forms:export(num,a)
        closed=check(num,False)
        if not normal_only:check(num,True)

