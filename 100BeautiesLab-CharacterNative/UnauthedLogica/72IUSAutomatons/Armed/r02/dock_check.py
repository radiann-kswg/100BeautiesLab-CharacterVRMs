"""Check released armed-only VRM against approved geometry and the stamped normal F1."""
from read_rig import *
import bmesh, math, sys
sys.path.insert(0,str(ROOT.parent/"WIP17-FitStudy/72IUS-Dock-r01/8214-pair"))
from inspect_dock import Read,apply,tree,mm,collisions

def verify_armed(num):
    """Check the actual mesh transforms, including local placement on a carrier."""
    d,model,path,src=info(num,True)
    rig=Rig(num,True)
    read=Read(path)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    sc=bpy.context.scene
    record=js(d/'inspection.json')
    assert record['blend']==sha(src) and sc.frame_end==len(rig.skin)==301 and sc.render.fps==24
    assert set(read.labels)=={o.name for o in sc.objects if o.type=='MESH'}
    count=sum(map(len,read.tri))
    assert count==record['triangles'] and count<=250000
    local=[]
    for name in read.labels:
        obj=sc.objects[name]; mesh=obj.data
        assert obj.parent.name==read.names[read.bones[name]] and not obj.modifiers and not mesh.shape_keys
        coords=vec(mesh.vertices,'co',3).astype(float)
        indices=vec(mesh.loop_triangles,'vertices',3,'i')
        slots=vec(mesh.loop_triangles,'material_index',1,'i').ravel()
        parts=[]
        for v,t,_,mi,slot in read.parts[name]:
            assert mat_data(mesh.materials[slot])==read.g['materials'][mi]
            source=indices[slots==slot]
            assert source.shape==t.shape
            mapping=np.empty(len(v),dtype='i')
            mapping[t]=source
            assert np.array_equal(mapping[t],source)
            parts.append(coords[mapping])
        assert len(indices)==len(read.tri[len(local)])
        local.append(np.vstack(parts))
    fit=audit(num,rig,sc)
    skins=mm(rig.skin)
    pairs=collisions(read,skins)
    assert not pairs['moving'],pairs['moving']
    fit['cudaBroadPhaseBvhTests']=pairs['tests']
    poses=mm(rig.poses)
    socket=read.names.index('DockSocket')
    rows=[]; seen={}; pose_error=0.
    for i,skin in enumerate(skins):
        sc.frame_set(i+1)
        objects=np.array([np.array(sc.objects[name].matrix_world) for name in read.labels])
        bones=np.array([np.array(sc.objects[name].matrix_world) for name in read.names[19:]])
        pose_error=max(pose_error,float(abs(bones-poses[i,19:]).max()))
        token=(skin.tobytes(),objects.tobytes())
        if token in seen:
            orig=seen[token]
            rows.append(dict(rows[orig],frame=i+1,identicalTo=orig+1))
            continue
        seen[token]=i
        floor=math.inf;top=body=-math.inf; worst=0.
        for name,v,k,co,m in zip(read.labels,read.xyz,read.keys,local,objects,strict=True):
            world=apply(v,skin[k])
            delta=world-apply(co,m)
            err=float(np.sqrt(np.einsum('ij,ij->i',delta,delta).max()))
            assert err<.002,(i+1,name,err)
            worst=max(worst,err)
            floor=min(floor,float(world[:,2].min()))
            high=float(world[:,2].max())
            top=max(top,high)
            if read.names[k]!='Organ':body=max(body,high)
        assert abs(floor)<.002 and abs(top-floor-HEIGHT[num][1])<.002,(i+1,floor,top)
        if num=='8214':assert abs(body-floor-1520)<.002
        rows.append(dict(frame=i+1,floorMm=floor,heightMm=top-floor,bodyMm=body-floor,
            maxVertexErrorMm=worst,movingPairs=0,socketMm=poses[i,socket,:3,3].tolist()))
    assert pose_error<.002,pose_error
    floors=[row['floorMm'] for row in rows]
    result=dict(model=model,version=version(True),materials=len(read.g['materials']),
        files={p.name:sha(p) for p in rig.files},source=sha(src),reference=sha(ROOT/'Armed'/('72IUS'+num)/path.name),
        triangles=count,bones=len(read.names),humanoid=19,weightedBones=len(set(read.keys)),groups=len(read.names)-19,
        meshes=len(local),frames=len(rows),uniquePoses=len(seen),heightMm=rows[0]['heightMm'],bodyMm=rows[0]['bodyMm'],
        diameterMm=None,floorRangeMm=[min(floors),max(floors)],maxPoseComponent=pose_error,
        maxVertexErrorMm=max(row['maxVertexErrorMm'] for row in rows),movingPairs=0,fixedPairs=len(pairs['fixed']),
        fit=fit,clips={k:len(v) for k,v in rig.clips.items()},moving=pairs['moving'],fixed=pairs['fixed'],readback=rows)
    dump(d/'vrm-check.json',result,True)
    print('VERIFIED',model,count,len(rows),result['maxVertexErrorMm'],fit['clearanceLowerMm'],flush=True)

def audit(num,rig,scene):
    d,model,path,src=info(num,True)
    from build import study
    record=js(d/'inspection.json')
    origin=(study/record['candidate']).parent
    cand,=[p for p in origin.glob('*-WIP.vrm')]
    assert sha(cand)==js(origin/'check.json')['files'][cand.name]
    old=Read(cand); r=Read(path)
    assert set(r.labels)=={s for s in old.labels if not s.startswith('Core.F1.')}|{'Dock • Seat ring'}
    for label in r.labels:
        obj=scene.objects[label]
        bm=bmesh.new();bm.from_mesh(obj.data)
        assert all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True)>0,label
        bm.free()
        if label=='Dock • Seat ring' or label in record['changed'] or label.endswith(' • Seat'):continue
        assert r.names[r.bones[label]]==old.names[old.bones[label]]
        for (v,t,n,m,_),(v0,t0,n0,m0,_) in zip(r.parts[label],old.parts[label],strict=True):
            assert np.array_equal(v,v0) and np.array_equal(t,t0) and np.array_equal(n,n0),label
            assert r.g['materials'][m]==old.g['materials'][m0]
    for role in ('cycle','tray','lights'):
        f=model+'-'+role+'.json'
        c=js(d/f);ref=js(ROOT/'Armed'/('72IUS'+num)/f)
        if role=='lights':assert c==ref
        else:
            orig=js(next(origin.glob('*-'+role+'.json')))
            assert orig['tracks']==[t for t in c['tracks'] if t['bone']!='DockSocket' or not num.startswith('6')]
            assert ref['tracks']==[t for t in c['tracks'] if not t['bone'].startswith('Dock')]
    assert all(sm['interpolation']=='LINEAR' for a in r.g['animations'] for sm in a['samplers'])
    nd,nmodel,npath,nsrc=info(num,False)
    normal=Rig(num,False);stamp=js(nsrc.parent/'stamp.json')
    check=js(nd/'vrm-check.json')
    assert check['version']==version(False) and stamp['blend']==sha(nsrc)==check['source']
    assert all(sha(nd/f)==h for f,h in check['files'].items())
    assert normal.joints[stamp['plate']]==normal.names.index(stamp['bone'])
    core=Read(npath);cs=mm(normal.skin[0])
    points=[apply(v,cs[k]) for v,k in zip(core.xyz,core.keys)]
    radius=float(np.linalg.norm(np.vstack(points)-[0,0,174.7],axis=1).max())
    assert radius<175
    poses=mm(np.concatenate([rig.clips['tray'],rig.clips['cycle']]))
    xf=mm(np.concatenate([rig.clips['tray'],rig.clips['cycle']])@rig.ibm)
    so=r.names.index('DockSocket')
    base=poses[:,so,:3,3];centers=base+[0,0,174.7]
    assert abs(poses[:,so,:3,:3]-np.eye(3)).max()<1e-6
    assert abs(base[0]+[0,0,175]-scene['core_mm'][:]).max()<.001
    ring=r.labels.index('Dock • Seat ring')
    plate=next(i for i,s in enumerate(r.labels) if s.endswith(' • Seat'))
    assert r.keys[ring]==r.keys[plate]
    assert abs(xf[:,r.keys[ring]]-xf[:,so]).max()<.001
    rim=apply(r.xyz[ring],xf[0,r.keys[ring]])-base[0]
    dish=tree(rim,r.tri[ring])
    # All core triangles are on the safe side of each of the 72 tangent planes.
    triangles=rim[r.tri[ring]]
    normals=np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    normals/=np.linalg.norm(normals,axis=1)[:,None]
    top=normals[:,2]>.94
    assert top.sum()==144
    allpoints=np.vstack(points)
    guards=normals[top]
    margins=np.full(len(guards),np.inf)
    for chunk in np.array_split(allpoints,32):
        margins=np.minimum(margins,(chunk@guards.T).min(0))
    margins-=np.einsum('ij,ij->i',guards,triangles[top,0])
    assert margins.min()>0 and margins.max()<.001,(margins.min(),margins.max())
    support=[];overlap=0
    for p,t,label in zip(points,core.tri,core.labels):
        if p[:,2].min()>14:continue
        overlap+=len(dish.overlap(tree(p,t)))
        for q in np.unique(p[p[:,2]<14],axis=0):
            dist=dish.find_nearest(q)[3]
            if dist<.001:
                assert 'Belly' in label,label
                support.append([*q,dist])
    q=np.array(support)
    print('SUPPORT',len(q),overlap,flush=True)
    assert overlap==0 and len(q)>=72
    angles=np.arctan2(q[:,1],q[:,0])
    assert len(set(np.round(angles*36/np.pi).astype(int)%72))==72
    pole=float(np.vstack(points)[:,2].min()+base[0,2]-apply(r.xyz[plate],xf[0,r.keys[plate]])[:,2].max())
    assert .19<pole<.21
    # Query actual relative centres. Rotation about the hatch pivot sweeps an arc,
    # translations are linear. Subtract half an arc/line step plus float allowance.
    best=1e6;lower=1e6;who=None;probes=0;mounts={};grip=[]
    for i,(v,k,label) in enumerate(zip(r.xyz,r.keys,r.labels)):
        if i in (ring,plate):continue
        path=np.einsum('nji,nj->ni',xf[:,k,:3,:3],centers-xf[:,k,:3,3])
        lo=v.min(0);hi=v.max(0)
        def bbox(ps):return np.linalg.norm(np.maximum(0,np.maximum(lo-ps,ps-hi)),axis=1)
        if bbox(path).min()>205:continue
        tr=tree(v,r.tri[i])
        if label.startswith('Bracket.High') and 'Mount' in label:
            mounts[label]=tr.find_nearest(scene['core_mm'][:])[3]
            assert mounts[label]>181.99
        samples=[path[:1],path[205:]];loss=0.
        for a,b in zip(path[:90],path[1:91]):
            dist=np.linalg.norm(b-a)
            if dist<1e-7:continue
            steps=int(np.ceil(dist/.48))
            samples.append(np.linspace(a,b,steps+1))
            # Sagitta of the interpolated hinge chord (axis radius 210.3 mm).
            sag=210-math.sqrt(210**2-dist**2/4) if r.names[k]=='Dock.Hatch' else 0.
            loss=max(loss,dist/(2*steps)+sag)
        pts=np.unique(np.vstack(samples),axis=0)
        pts=pts[bbox(pts)<190]
        probes+=len(pts)
        nearest=min([190.]+[tr.find_nearest(p)[3] for p in pts])
        if nearest<best:best=nearest;who=label
        lower=min(lower,nearest-loss-.005)
    def limits(i):
        ys=r.xyz[i][:,1];offset=xf[:,r.keys[i],1,3]
        return ys.min()+offset,ys.max()+offset
    if num.startswith('6'):
        for suffix in ('','.001'):
            def part(tag):return next(i for i,s in enumerate(r.labels) if s.endswith(' • '+tag+suffix))
            for j in range(3):
                grip.append(float(min(limits(part('Guide '+str(j)))[1]-limits(part('Guide '+str(j+1)))[0])))
                assert min(limits(part('Mouth '+str(j)))[0]-limits(part('Keeper '+str(j+1)))[1])>.99
    else:
        for side in (-1,1):
            ix=[i for i,s in enumerate(r.labels) if s.startswith(('Slide web','Tongue')) and side*r.xyz[i][:,0].mean()>0]
            ix.sort(key=lambda i:xf[90,r.keys[i],1,3])
            assert len(ix)==(4 if num=='8214' else 3)
            grip.extend(float(min(limits(i)[1]-limits(j)[0])) for i,j in zip(ix,ix[1:]))
    assert min(grip)>{'8214':53.99,'8216':79.99}.get(num,32.99)
    assert lower>175,(lower,who)
    return dict(normalSHA256=sha(npath),stamp=stamp['plate'],radiusMm=radius,centerClosedMm=centers[0].tolist(),
        centerOutMm=centers[90].tolist(),nearestNonSeatMm=best,part=who,probes=probes,clearanceLowerMm=lower-175,
        poleGapMm=pole,ringContactSites=len(q),supportSpanMm=np.ptp(q[:,:2],axis=0).tolist(),
        supportingPlaneMarginsMm=[float(margins.min()),float(margins.max())],
        maxSupportGapMm=float(q[:,3].max()),ringCrossings=overlap,mountRadiiMm=mounts,gripMm=grip,
        fullReturnExact=True,candidateSHA256=sha(cand))
