"""Read the saved binary and JSON back. Called from dock.py only."""
from mathutils.bvhtree import BVHTree
from collections import defaultdict
g,read=io.load(vrm)
nodes=g['nodes'];names=[n['name'] for n in nodes]
assert len(set(names))==len(names)
assert all('matrix' not in n and 'scale' not in n for n in nodes)
assert sorted(c for n in nodes for c in n.get('children',[]))==list(range(1,len(nodes)-1))
ext=g['extensions']['VRMC_vrm']
orig,_=io.load(armed[2])
metadata=orig['extensions']['VRMC_vrm']
assert ext['meta']==dict(metadata['meta'],name=model,version=version)
assert ext['specVersion']=='1.0' and ext['humanoid']==metadata['humanoid']
assert g['skins'][0]['joints']==list(range(len(names)-1))
ibm=read(g['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
assert np.max(abs(io.world(nodes,{})[:-1]@ibm-np.eye(4)))<1e-6
assert js(file('lights'))==dict(js(armed[0]/(armed[1]+'-lights.json')),model=model)
clips={}
for label,count in [('tray',205),('cycle',96)]:
    c=js(file(label))
    assert (c['model'],c['frames'],c['fps'])==(model,count,24)
    data=readpose(g,c)
    anim=next(a for a in g['animations'] if a['name']==label)
    assert len(data)==len(c['tracks'])==len(anim['channels'])==2*(len(nodes)-20)
    for ch in anim['channels']:
        target=ch['target'];s=anim['samplers'][ch['sampler']]
        assert s['interpolation']=='LINEAR'
        assert np.array_equal(read(s['input']).ravel(),np.array(np.arange(count)/24,'f'))
        val=data[target['node'],target['path']]
        assert np.array_equal(read(s['output']),val)
        if target['path']=='rotation':assert abs(np.linalg.norm(val,axis=1)-1).max()<1e-6
    src=js(armed[0]/(armed[1]+'-'+label+'.json'))
    for tr in src['tracks']:
        a=next(t for t in c['tracks'] if (t['bone'],t['rotation'])==(tr['bone'],tr['rotation']))
        assert a==tr,(label,tr['bone'],np.max(abs(np.subtract(a['data'],tr['data']))))
    clips[label]=skin(g,read,c)
assert np.array_equal(clips['tray'],clips['tray'][::-1])
assert np.array_equal(clips['tray'][0],clips['cycle'][0])
assert np.array_equal(clips['cycle'][0],clips['cycle'][-1])
poses=np.concatenate(list(clips.values()))
A=np.eye(4);A[:3,:3]=AX
poses=A.T@poses@A;poses[:,:,:3,3]*=1000
parts=[];verts=[];faces=[];joints=[];materials=[];norms=[]
for pr in g['meshes'][0]['primitives']:
    a=pr['attributes']
    v=read(a['POSITION']).astype(float)@AX*1000
    j=read(a['JOINTS_0']);n=read(a['NORMAL'])@AX
    assert abs(np.linalg.norm(n,axis=1)-1).max()<1e-5
    assert (read(a['WEIGHTS_0'])==[1,0,0,0]).all()
    tri=read(pr['indices']).reshape(-1,3).astype('i')
    off=0
    for label,start,nv,nt,slot in pr['extras']['parts']:
        k=int(j[start,0])
        assert (j[start:start+nv,0]==k).all() and label not in parts
        f=tri[off:off+nt]-start;off+=nt
        assert f.min()==0 and f.max()==nv-1
        parts.append(label);joints.append(k);verts.append(v[start:start+nv]);faces.append(f)
        materials.append(pr['material']);norms.append(n[start:start+nv])
    assert off==len(tri)
core=[i for i,label in enumerate(parts) if label.startswith('Core.F1.')]
seat=parts.index('Apse • Seat')
tray=names.index('Dock.Tray')
assert joints[seat]==tray and all(joints[i]==tray for i in core)
def move(v,m):return v@m[:3,:3].T+m[:3,3]
def bvh(v,f):return BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True)
def audit():
    import gpu
    sys.path.insert(0,str(D.parents[1]/'72TS-Sweep-Normal-r06'))
    import gpu_check
    gpu.init();device=gpu.platform.renderer_get()
    print('Inspect via',device,flush=True)
    assert 'NVIDIA' in device
    gpu_check.check(gpu_check.make_shader())
    assert '||j<21' in gpu_check.SRC
    gpu_check.SRC=gpu_check.SRC.replace('||j<21','')
    shader=gpu_check.make_shader()
    center=np.array([0.,350.,721.44 if unit=='6264' else 761.44])
    origin=center-[0,0,.3]
    coreError=0.
    for i,(v,n,f,m) in enumerate(shell()):
        k=parts.index('Core.F1.%02d'%i)
        expected=dict(m,name='Core '+m['name'],emissiveFactor=np.asarray(m['emissiveFactor'],'f').tolist())
        assert g['materials'][materials[k]]==expected,(g['materials'][materials[k]],expected)
        err=verts[k][faces[k]]-(v[f]+center)
        coreError=max(coreError,float(np.linalg.norm(err,axis=2).max()))
    radius=float(np.linalg.norm(np.vstack([verts[i] for i in core])-origin,axis=1).max())
    assert coreError<.001 and radius<=175
    # Compare every mesh corner and parent transform with the re-opened editing scene.
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    sc=bpy.context.scene
    assert len(parts)==len([ob for ob in sc.objects if ob.type=='MESH'])
    err=0.
    for i,key in enumerate(parts):
        ob=sc.objects[key]
        assert ob.parent.name==names[joints[i]] and not ob.modifiers and not ob.data.shape_keys
        co=vec(ob.data.vertices,'co',3).astype(float)
        tri=vec(ob.data.loop_triangles,'vertices',3,'i')
        delta=move(co,np.array(ob.matrix_world))[tri]-verts[i][faces[i]]
        err=max(err,float(np.linalg.norm(delta,axis=2).max()))
    assert err<.001,err
    ref=np.array([np.array(sc.objects[key].matrix_world) for key in names[19:-1]])
    mx=0.
    for f,pose in enumerate(poses,1):
        sc.frame_set(f)
        cur=np.array([np.array(sc.objects[key].matrix_world) for key in names[19:-1]])
        mx=max(mx,float(np.abs(pose[19:]@ref-cur).max()))
    assert mx<.001,mx
    lo=np.array([v.min(0) for v in verts]);hi=np.array([v.max(0) for v in verts])
    centers=(lo+hi)/2;sizes=(hi-lo)/2+.002
    xf=poses[:,joints]
    table=np.zeros((len(poses),len(parts),4,4),'f')
    table[:,:,0,:3]=np.einsum('fnij,nj->fni',xf[:,:,:3,:3],centers)+xf[:,:,:3,3]
    table[:,:,0,3]=np.linalg.norm(sizes,axis=1)
    table[:,:,1:,:3]=xf[:,:,:3,:3].transpose(0,1,3,2)
    table[:,:,1:,3]=sizes
    rows=list(gpu_check.collide(shader,table))
    print('OBB candidates',sum(map(len,rows)),flush=True)
    # The actual shell is bounded by a single sphere, without material-island assumptions.
    trees=[bvh(v,f) if i not in core else None for i,(v,f) in enumerate(zip(verts,faces))]
    seatHits={parts[i]:len(trees[seat].overlap(bvh(verts[i],faces[i]))) for i in core}
    seatHits={k:v for k,v in seatHits.items() if v}
    bottom=min(verts[k][:,2].min() for k in core)
    gap=bottom-verts[seat][:,2].max()
    assert abs(gap)<.001,gap
    blocked=[];nearest=1e6;nearestPart=None
    fixed={};hits=defaultdict(list);cache={};active={};count=0
    for f,(pose,row) in enumerate(zip(poses,rows),1):
        c=move(origin,pose[tray])
        local=np.einsum('nji,nj->ni',pose[joints,:3,:3],c-pose[joints,:3,3])
        lower=np.linalg.norm(np.maximum(0,np.maximum(lo-local,local-hi)),axis=1)
        dist=1e6;closest=None
        for i in np.argsort(lower):
            if lower[i]>dist+.002:break
            if i in core or i==seat:continue
            d=trees[i].find_nearest(local[i])[3]
            if d<dist:dist=d;closest=parts[i]
        if dist<nearest:nearest=dist;nearestPart=(f,closest)
        if dist<=175:blocked.append([f,closest,dist])
        for q in row:
            i,j=divmod((int(q)&0x7fffffff)-1,len(parts))
            if i in core or j in core:continue
            a,b=joints[i],joints[j]
            if (a,b) not in active:
                rel=np.linalg.inv(poses[:,a])@poses[:,b]
                active[a,b]=abs(rel-rel[0]).max()>1e-5
            moving=active[a,b]
            if not moving and f!=1:continue
            m=np.linalg.inv(pose[a])@pose[b]
            key=i,j,m.tobytes()
            if key not in cache:
                v=move(verts[j],m);other=bvh(v,faces[j])
                overlaps=len(trees[i].overlap(other));inside=False
                if not overlaps:
                    for p,t,box in [(v,trees[i],verts[i]),(verts[i],other,v)]:
                        if (p.min(0)>=box.min(0)).all() and (p.max(0)<=box.max(0)).all():
                            votes=0
                            for ray in [(1,.357,.188),(-.18,1,.31),(.38,-.299,1)]:
                                normal=t.ray_cast(p[0],ray)[1]
                                votes+=int(normal is not None and normal.dot(ray)>0)
                            inside|=votes>=2
                cache[key]=overlaps,inside
            overlaps,inside=cache[key]
            if moving:count+=1
            if overlaps or inside:
                title=parts[i]+' / '+parts[j]
                if moving:hits[title].append(f)
                else:fixed[title]=[overlaps,inside]
    print('NEAREST',nearest,nearestPart,'SEAT',gap,seatHits,'HITS',[(k,min(v),max(v)) for k,v in hits.items()][:15],flush=True)
    assert not blocked and not hits,(blocked[:2],len(hits))
    # Check retained grip of the coaxial slides directly from the readback.
    guide=[]
    for suffix in ('','.001'):
        for j in range(3):
            def part(tag):return next(i for i,k in enumerate(parts) if k.endswith(' • '+tag+suffix))
            u,v=part('Guide '+str(j)),part('Guide '+str(j+1))
            mouth,keeper=part('Mouth '+str(j)),part('Keeper '+str(j+1))
            def ybound(index,limit):return limit[index,1]+xf[:,index,1,3]
            overlap=ybound(u,hi)-ybound(v,lo)
            endgap=ybound(mouth,lo)-ybound(keeper,hi)
            assert min(overlap)>32.99 and min(endgap)>.99
            assert np.max(abs(xf[:,u,:3,:3]-np.eye(3)))<1e-6
            assert np.max(abs(xf[:,v,:3,:3]-np.eye(3)))<1e-6
            guide.append(dict(guide=parts[u],minOverlapMm=float(min(overlap)),minStopGapMm=float(min(endgap))))
    offsets=poses[:,tray,:3,3]
    assert abs(offsets[:,1].max()-288)<.001 and abs(offsets[:,[0,2]]).max()<.001
    assert abs(offsets[:40]).max()<.001 and abs(offsets[205:]).max()<.001
    assert np.max(np.abs(poses[39:166,names.index('Dock.Hatch')]-poses[39,names.index('Dock.Hatch')]))<1e-6
    # Independent geometric sweep of the 175 mm design sphere on the ideal tray path.
    # Work in each part's rest space, moving only the query point. The shortest
    # point-to-set distance is 1-Lipschitz, including at triangle boundaries.
    hatch=names.index('Dock.Hatch')
    pivot=center+[0.,0.,210.]
    radiusPivot=np.linalg.norm(pivot-origin)
    arc=np.linspace(0,np.pi/2,181)
    rotPts=pivot+np.column_stack((0*arc,-radiusPivot*np.sin(arc),-radiusPivot*np.cos(arc)))
    line=np.arange(289)[:,None]*np.array([0.,1.,0.])
    limits=[]
    for i,k in enumerate(joints):
        if i in core or i==seat:continue
        if k==hatch:
            pts=np.vstack((rotPts,rotPts[-1]+line@np.asarray(Matrix.Rotation(math.pi/2,3,'X'))))
            loss=max(.5,radiusPivot*math.pi/720)
        else:
            rate={'Dock.Outer':1/3,'Dock.Inner':2/3,'Dock.Tray':1}.get(names[k],0.)
            pts=origin+(1-rate)*line
            loss=(1-rate)*.5
            if rate==1:pts=pts[:1]
        bbox=np.linalg.norm(np.maximum(0,np.maximum(lo[i]-pts,pts-hi[i])),axis=1)
        # The box is itself a conservative bound for remote surfaces.
        bound=bbox.min()
        if bound<180:
            bound=min([180.]+[trees[i].find_nearest(q)[3] for q in pts[bbox<180]])
        limits.append((float(bound-loss-.005),parts[i]))
    lowerBound,limiting=min(limits)
    assert lowerBound>175,(lowerBound,limiting)
    result=dict(model=model,version=version,sources=sources,idealCorePathLowerBoundMm=lowerBound,limiting=limiting,
        files={p.name:sha(p) for p in [blend,vrm,file('tray'),file('cycle'),file('lights')]},
        frames=[205,96],fps=24,gpu=device,boxes=len(rows)*len(parts)*(len(parts)-1)//2,
        movingCandidates=count,movingHits=len(hits),nearestNonSeatMm=nearest,at=nearestPart,guide=guide,
        seatedMm=origin.tolist(),outMm=move(origin,poses[90,tray]).tolist(),radiusMm=radius,
        seatGapMm=gap,seatPairs=seatHits,vertexErrorMm=err,coreErrorMm=coreError,
        poseMaxComponent=mx,triangles=sum(map(len,faces)),coreTriangles=sum(len(faces[i]) for i in core),
        bones=len(names)-1,rigidMeshes=len(parts),fixedPairs=len(fixed),fixed=fixed)
    dump(dest/'check.json',result,True)
    print('AUDITED',model,result['triangles'],result['boxes'],flush=True)
if mode in ('all','verify','test'):audit()
if mode in ('photo','all'):
    assert js(dest/'check.json')['files'][vrm.name]==sha(vrm)
    exec((D/'photo.py').read_text('utf8'))
