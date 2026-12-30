"""Stowed, simplified payload. Normal deployment remains a separate model."""
import sys
from pathlib import Path
FULL=Path(__file__).resolve().parent.parent/'72TS-BodyDock-r12b'
sys.path.insert(0,str(FULL))
from join import *
from scipy.spatial import cKDTree
FULL=HERE.parent/"72TS4060-BodyDock-r12"

def hull(points):
    x=points.reshape(-1,3)
    x=np.unique(x[np.sum(x*x,axis=1)>.172**2],axis=0)
    ch=ConvexHull(x)
    assert -ch.equations[:,3].max()>.173
    return x[np.sort(ch.vertices)]

def payload_audit(k,src,dest,lite):
    a,b=h.unpack(src/'ball.glb')
    g,u=h.unpack(dest/'dock.glb')
    v,raw=h.unpack(dest/f'72TS{k}-Armored-WIP.vrm')
    old,ob=h.unpack(FULL/k/'dock.glb')
    l=first(old,ob);r=first(g,u)
    assert l.keys()==r.keys() and h.names(old)==h.names(g)
    for key,(t,p,m) in l.items():
        t1,p1,m1=r[key]
        assert m==m1 and np.array_equal(t,t1) and np.array_equal(p,p1),key
    assert g['materials']==old['materials']
    for i,node in enumerate(g['nodes']):
        if 'mesh' not in node or node['name']==CORE:continue
        before=list(h.mesh(old,ob,old['nodes'][i]))
        after=list(h.mesh(g,u,node))
        assert len(before)==len(after)
        for (p0,f0,x),(p1,f1,y) in zip(before,after):
            assert np.array_equal(p0,p1) and np.array_equal(f0,f1) and x['material']==y['material']
    full=np.vstack([p for p,m in shapes(old,ob).values()])
    actual=shapes(g,u)
    outer=hull(full)
    candidate=hull(np.vstack([p for p,m in actual.values()]))
    extremes=match(outer,candidate)
    band=surfaces(shapes(old,ob),actual)
    limit=limits(g,u,r)
    parts=defaultdict(list);labels=defaultdict(list);world=h.world(a);atlas=[]
    for i,node in enumerate(a['nodes']):
        if 'mesh' not in node:continue
        transform=h.C@world[i,:3]
        for vert,faces,pr in h.mesh(a,b,node):
            tri=((vert.astype(float)@transform[:,:3].T+transform[:,3])*1000-[0,0,174.7])*.001
            if pr['material']==16:atlas.append(h.array(a,b,pr['attributes']['TEXCOORD_0'])[faces])
            parts[pr['material']].append(tri.astype('f')[faces])
            labels[pr['material']].append(np.full(len(faces),i,int))
    # Match each triangle in its material and original part order, including
    # the skinned representation. Count all dropped faces by source node.
    marked=np.vstack(atlas)
    glbmarks=[h.array(g,u,pr['attributes']['TEXCOORD_0'])[f] for pos,f,pr in h.mesh(g,u,g['nodes'][h.names(g)[CORE]]) if pr['material']==16]
    assert np.array_equal(marked,np.vstack(glbmarks))
    joint=h.names(v)[CORE]
    bind=h.world(v)[joint]
    baked={}
    for node in v['nodes']:
        if 'skin' not in node:continue
        joints=v['skins'][node['skin']]['joints']
        if joint not in joints:continue
        bone=joints.index(joint)
        for pos,idx,pr in h.mesh(v,raw,node):
            mask=h.array(v,raw,pr['attributes']['JOINTS_0'])[:,0]==bone
            keep=mask[idx].all(1)
            assert np.array_equal(keep,mask[idx].any(1))
            if not keep.any():continue
            key=v['materials'][pr['material']]['name']
            if key=='Serial':assert np.array_equal(marked,h.array(v,raw,pr['attributes']['TEXCOORD_0'])[idx[keep]])
            assert key not in baked
            baked[key]=pos[idx[keep]]
    dropped=defaultdict(int);kept=defaultdict(int)
    for ma,blocks in parts.items():
        tri=np.vstack(blocks);ids=np.hstack(labels[ma])
        for is_vrm in [False,True]:
            if is_vrm:
                tri=(tri.astype(float)@bind[:3,:3].T+bind[:3,3]).astype('f')
            f=np.arange(len(tri)*3).reshape(-1,3)
            flat=h.collapsed(tri.reshape(-1,3),f)
            for i in ids[flat]:dropped[a['nodes'][i]['name']]+=1
            tri=tri[~flat];ids=ids[~flat]
            if not len(tri):continue
            key=a['materials'][ma]['name']
            ref=baked.pop(key) if is_vrm else actual[ma][0]
            assert np.array_equal(tri,ref),(key,tri.shape,ref.shape)
        for i,n in zip(*np.unique(ids,return_counts=True)):kept[a['nodes'][i]['name']]+=int(n)
    assert not baked

    assert len(kept)==lite['parts'],(len(kept),dropped)
    assert 'Armor__Coil07' in kept and 'Head__Plaque' in kept
    assert sum(kept.values())+sum(dropped.values())==lite['counts']['total']
    group={}
    for name in ('Arm','Link','Landing'):
        subset=[m for n,m in kept.items() if n.split('__')[0]==name]
        assert len(subset)==lite['parts_by_group'][name]
        assert sum(subset)==lite['triangles_by_group'][name]
        group[name]=dict(parts=len(subset),triangles=sum(subset))
    return dict(unchangedTracks=len(l),retainedParts=len(kept),groups=group,band=band,limits=limit,
        hullVertices=len(outer),hullDeviationMm=extremes,serialUVFaces=len(marked),dropped=dict(dropped),
        transferTriangles=sum(kept.values()),glbTriangles=h.count(g),vrmTriangles=h.count(v))

def match(x,y):
    assert x.shape==y.shape,(x.shape,y.shape)
    if np.array_equal(x,y):return 0.
    d=float(max(cKDTree(x).query(y)[0].max(),cKDTree(y).query(x)[0].max())*1000)
    assert d<.0001,d
    return d

def surfaces(old,new):
    def band(tris):
        return tris[np.linalg.norm(tris.astype(float),axis=2).max(1)>=.1746].reshape(-1,9)
    count=0
    error=0.
    for mat,(tris,_) in old.items():
        x=band(tris)
        y=band(new[mat][0])
        error=max(error,match(x,y))
        count+=len(x)
    assert count>0 and set(new)==set(old)
    return dict(faces=count,thresholdMm=174.6,maxDeviationMm=error)

def limits(g,b,tracks):
    # Enclose the relative linear motion on each pair of consecutive keys.
    ids=h.names(g)
    bounds={}
    def value(n,t):
     keys,pts,_=tracks[n,'translation']
     return np.column_stack([np.interp(t,keys,x) for x in pts.T])*1000
    for s in (-1,1):
     for rail in (True,False):
      n=('Support__' if rail else 'Follower__')+str(s)
      x=tracks[n,'translation'][0];u=tracks[CORE,'translation'][0]
      start,end=(151,265) if rail else (0,151)
      test=np.unique(np.r_[u,x]);test=test[(u[start]<=test)&(test<=u[end])]
      rel=value(CORE,test)
      if rail:
       rot=tracks['Ramp__Leaf','rotation'][1][start:end+1]
       assert abs(rot-rot[0]).max()==0.
       rel=(rel-value('Ramp__Slide',test))@h.mat(rot[:1].astype(float))[0]
      else:rel-=value(f'Feed__{s}_3',test)
      rel-=value(n,test)
      pts=np.vstack([v for v,f,p in h.mesh(g,b,g['nodes'][ids[n]]) if rail or g['materials'][p['material']]['name']=='IS TS Gold bright']).astype(float)*1000
      low=np.minimum(rel[1:],rel[:-1]);high=np.maximum(rel[1:],rel[:-1])
      gap=np.maximum(0.,np.maximum(low-pts.max(0),pts.min(0)-high))
      limit=np.linalg.norm(gap,axis=1).min()

      assert limit>174.60
      bounds[n]=dict(interval=[start,end],keys=len(test),lowerMm=float(limit))
    return bounds
