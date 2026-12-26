"""LD1 rigid motion study. Rebuild from d1 + the unchanged service trim in Armed-27."""
import sys
from hinge import *
from packet import origin,digest,cache
from scipy.spatial import ConvexHull
out=cache/'round2/755IU-LD1'
out.mkdir(exist_ok=True,parents=True)
src=next(origin('LD1').glob('*.vrm'))
model=File(src)
files=['tray','cycle','gatling','twin']
ib0=np.array(ib[:len(model.joints)])
bind=np.linalg.inv(ib0)
frame=np.arange(1,146)
def row(a):return a/np.linalg.norm(a,axis=-1,keepdims=True)
def col(p,k):return p[k][:,:3,3]
def point(p,k):
    return points(p,k,bind[model.joints.index(m.lut[k])][:3,3])
def body(k):return k.startswith(('GunGrip','GunSpin','Barrel','Shin','Belt','Latch','Hood'))
exact=defaultdict(list)
for key,v,*_ in parts():
    if body(key):exact[key].append(v.astype(float))
hulls={k:q[ConvexHull(q).vertices] for k,vs in exact.items() for q in [np.vstack(vs)]}
def floor(p,side=None):
    bottom=[]
    for k,v in hulls.items():
        if side and not k.rstrip('1234').endswith(side):continue
        bottom.append((p[k][:,1,:3]@v.T).min(1)+p[k][:,1,3])
    return np.min(bottom,0)
def prepare(mode):
    p=path(mode)
    if mode=='ToTwin':
        for k in cloud:
            if not body(k):continue
            sign=1 if k.rstrip('1234').endswith('L') else -1
            col(p,k)[:]+=ease((frame-58)/53)[:,None]*np.array([.277,-.250,0])*sign
    # Supported rest on the lower armour until the closing cue. The host
    # moves the assembly to its final height after that cue.
    lift=ease((frame-120)/24)
    for side in (('L','R') if mode=='ToTwin' else ('',)):
        correction=floor(p,side)*(1-lift)
        for k in cloud:
            if body(k) and k.rstrip('1234').endswith(side):col(p,k)[:,1]-=correction
    # Represent the rise of the receiver tray after the hand-off.
    for k in ('Core','Tray'):
        col(p,k)[:,1]+=.125*ease((frame-36)/15)
    return p
def bridges(mode,p):
    # Six bars per side; the last two rotate into the same belt recess.
    roots=np.array([points(p,'Belt'+side,[sign*.115,.56,.085]) for side,sign in [('L',1),('R',-1)]])
    center=roots.mean(0)
    opening=np.array([release(mode,f,True,True) for f in frame])
    seq={}
    for i,side in enumerate('LR'):
        d=center-roots[i]
        ax=row(d)
        guide=-p['Belt'+side][:,:3,2]
        n=row(guide-ax*np.sum(guide*ax,axis=1)[:,None])
        normal=row(np.cross(ax,n))
        # Six fixed lengths form three parallel V pairs.
        h=np.linalg.norm(d,axis=1)*(1-opening)/6
        assert h.max()<.129, h.max()
        e=n*np.sqrt(.129**2-h*h)[:,None]
        vec=ax*h[:,None]
        q=np.stack([roots[i]+j*vec+(j%2)*e for j in range(7)])
        for j in range(6):
            seq['Bridge'+side+str(j)]=(q[j],q[j+1],normal,j)
    return seq
def rails(paths,bridge_fn=bridges):
    allbars={mode:bridge_fn(mode,p) for mode,p in paths.items()}
    for i,(a,b,A,B) in enumerate(seams):
        # Same fixed link pair for both paths, not per-clip lengths.
        pts={mode:(points(p,a,A),points(p,b,B)) for mode,p in paths.items()}
        reach=max(np.linalg.norm(y-x,axis=1).max() for x,y in pts.values())
        for mode,(x,y) in pts.items():
            d=y-x
            ax=row(d)
            # Pick the least singular pivot normal, and keep the joint in
            # the depth envelope of the deployed armour.
            axes=np.array([[0,0,1],[0.12,0,1],[0,.12,1],[.25,.25,1.]])
            w=next(v for v in axes if np.linalg.norm(np.cross(ax,v),axis=1).min()>.025)
            offset=row(np.cross(ax,w))*(-1 if a=='LatchR' and b=='HoodR' else 1)
            normal=row(np.cross(ax,offset))
            e=(x+y)*.5+offset*np.sqrt((reach*.505)**2-(d*d).sum(1)/4)[:,None]
            for j,(start,end) in enumerate([(x,e),(e,y)]):
                allbars[mode]['Fold'+a[-1]+str(i%5)+'_'+str(j)]=(start,end,normal,j)
    return allbars
def quat(rot):
    q=Rotation.from_matrix(rot).as_quat()
    for i in range(1,len(q)):
        if q[i]@q[i-1]<0:q[i]*=-1
    return q
def channel(clip,side,k,prop,arr):
    j=model.lut[k]
    target=dict(node=j,path=prop)
    found=next((x for x in clip['channels'] if x['target']==target),None)
    if found is None:
        found=dict(target=target,sampler=len(clip['samplers']))
        clip['channels'].append(found)
        clip['samplers'].append(dict(input=clip['samplers'][0]['input'],interpolation='LINEAR'))
    clip['samplers'][found['sampler']]['output']=model.put(arr)
    isrot=prop=='rotation'
    side['tracks']=[t for t in side['tracks'] if (t['bone'],t['rotation'])!=(k,isrot)]
    side['tracks'].append(dict(bone=k,rotation=isrot,data=(arr.astype('f')*([1,-1,-1,1] if isrot else [-1,1,1])).round(8).ravel().tolist()))
def transform(clip,side,k,r,t):
    channel(clip,side,k,'translation',t)
    channel(clip,side,k,'rotation',quat(r))
def shape(k,color,v,f):
    tri=np.asarray(v)[np.array(f)]
    norm=row(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
    model.add(k,color,tri.reshape(-1,3),norm.repeat(3,axis=0),np.arange(3*len(f)))
def rod(k,L,a,b,depth,off,color,facets=8):
    v=[];f=[]
    for x,r in [(off-depth/2,a),(off+depth/2,a),(off+depth/2,b),(off-depth/2,b)]:
        for j in range(facets):
            t=2*np.pi*j/facets
            v.append([x,r*np.cos(t),L+r*np.sin(t)])
    for i in range(4):
        for j in range(facets):
            a=i*facets+j;b=i*facets+(j+1)%facets
            c=(i+1)%4*facets+j;d=(i+1)%4*facets+(j+1)%facets
            f.extend([[a,b,d],[a,d,c]])
    shape(k,color,v,f)
def beam(k,length,j):
    # Stagger neighbouring leaves along the hinge pin.
    off=(j-2.5 if k.startswith('Bridge') else j-.5)*.005
    v=[[off+x,y,z] for x in [-.0017,.0017] for y in [-.005,.005] for z in [.005,length-.005]]
    q=[(0,1,3,2),(4,6,7,5),(0,4,5,1),(2,3,7,6),(0,2,6,4),(1,5,7,3)]
    shape(k,'IS Graphite',v,[t for a,b,c,d in q for t in [(a,b,c),(a,c,d)]])
    for end in (0,length):rod(k,end,.008,.003,.0038,off,'IS Brass')
    rod(k,length,.0028,.001,.009,off-.0025,'IS Black ceramic')
def matrices(a,b,x):
    z=row(b-a);y=row(np.cross(z,x))
    return np.stack([row(np.cross(y,z)),y,z],axis=-1)

def build(route=prepare,linkage=rails):
    for obj in m.nodes:
        if not obj.get('name','').startswith('Service Shin'):continue
        for pr in m.doc['meshes'][obj['mesh']]['primitives']:
            a=pr['attributes']
            k=m.nodes[m.joints[m.get(a['JOINTS_0'])[0,0]]]['name']
            model.add(k,m.doc['materials'][pr['material']]['name'],m.get(a['POSITION']),m.get(a['NORMAL']),m.get(pr['indices']))
    sides=[json.loads(next(origin('LD1').glob('*-'+s+'.json')).read_bytes()) for s in files]
    clips=model.doc['animations']
    paths={mode:route(mode) for mode in modes}
    bars=linkage(paths)
    report={}
    for idx,mode in enumerate(modes,2):
        p=paths[mode]
        for j in model.joints:
            k=model.nodes[j]['name']
            if not (body(k) or k in ('Core','Tray','BaseRail','SlideA','SlideB')) or k.startswith('Barrel'):continue
            def w(i):return p[model.nodes[i]['name']]@bind[model.joints.index(i)]
            local=np.linalg.inv(w(parent[j]))@w(j)
            transform(clips[idx],sides[idx],k,local[:,:3,:3],local[:,:3,3])
        last=bars[mode]
        tip=str(sum(k.startswith('BridgeL') for k in last)-1)
        gap=np.linalg.norm(last['BridgeL'+tip][1]-last['BridgeR'+tip][1],axis=1)
        support=floor(p)
        pair=np.linalg.norm(last['BridgeL0'][0]-last['BridgeR0'][0],axis=1)
        report[mode]=dict(heldGapMm=float(1e3*gap[:120].max()),finalGapMm=float(1e3*gap[-1]),
            beltMaxMm=float(1e3*pair.max()),floorTo120Mm=float(1e3*np.max(np.abs(support[:120]))),
            grip120mm={s:np.round(point(p,'GunGrip'+s)[119]*1000,3).tolist() for s in 'LR'},
            grip145mm={s:np.round(point(p,'GunGrip'+s)[144]*1000,3).tolist() for s in 'LR'})
        print(mode,report[mode])
    root=model.lut['hips']
    inv=list(ib0.transpose(0,2,1).reshape(-1,16))
    for k in bars[modes[0]]:
        a,b,n,j=bars[modes[0]][k]
        L=np.linalg.norm(b[0]-a[0])
        node=len(model.nodes)
        model.nodes[root]['children'].append(node)
        model.nodes.append(dict(name=k,translation=(a[0]-bind[0,:3,3]).tolist(),rotation=quat(matrices(a,b,n)[:1])[0].tolist()))
        model.lut[k]=node;model.joints.append(node)
        inv.append(np.eye(4).ravel())
        beam(k,L,j)
        for idx,mode in enumerate(modes,2):
            a,b,n,j=bars[mode][k]
            assert np.max(np.abs(np.linalg.norm(b-a,axis=1)-L))<1e-6
            transform(clips[idx],sides[idx],k,matrices(a,b,n),a-bind[0,:3,3])
    model.skin['inverseBindMatrices']=model.put(inv)
    model.write(out/src.name)
    for n,side in zip(files,sides):
        (out/next(origin('LD1').glob('*-'+n+'.json')).name).write_text(json.dumps(side,separators=(',',':'))+'\n',encoding='utf8')
    for file in origin('LD1').glob('*-lights.json'):(out/file.name).write_bytes(file.read_bytes())
    (out/'support.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
if __name__=='__main__':build()
