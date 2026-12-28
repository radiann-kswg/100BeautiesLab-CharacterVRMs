"""Relay30. Slide each upper bearing with its backer on the existing post.
Dimensions in the closed glTF basis, in mm. No scaling or animated vertices.
"""
from build30 import *
from pathlib import Path
D=Path(__file__).parent.resolve()
B=D.parent/'Bridge30'
def build(root=D,travel=1.92,aperture=False,stop=.20,seat=True):
    path=V.path('30',B/'Models')
    r=V.Rig(path); f=V.File(path)
    assert r.sha.startswith('72bfdc6334aa')
    sk=r.skin({k:v[:1] for k,v in r.raw.items()})
    w=r.world({k:v[:1] for k,v in r.raw.items()})
    mids=[n['mesh'] for n in f.nodes if 'mesh' in n]
    T=np.minimum(np.arange(1,206),np.arange(205,0,-1))
    u=np.clip((T-42)/20,0,1)
    dz=travel*u**3*(10-15*u+6*u*u)
    tracks=[]
    for side,i,j in [('L',214,175),('R',216,177)]:
        par=r.parts[i]['bone'];assert r.parts[j]['bone']==par
        key='Relay'+side+'490'
        delta=np.outer(dz,w[par][0,2,:3])*.001
        child=len(f.nodes);ib=f.get(f.skin['inverseBindMatrices'])
        f.skin['inverseBindMatrices']=f.put(np.vstack([ib,ib[f.joints.index(par)]]))
        f.nodes[par].setdefault('children',[]).append(child)
        f.nodes.append(dict(name=key,translation=[0,0,0]))
        f.joints.append(child);f.lut[key]=child
        for k in (i,j):
            prim=f.doc['meshes'][mids[k]]['primitives'][0]
            prim['attributes']['JOINTS_0']=f.put(np.tile([len(f.joints)-1,0,0,0],(len(r.parts[k]['v']),1)),5123)
        for clip in f.doc['animations']:
            deploy=clip['name']=='CoreDeploy'
            src=next(s for s in clip['samplers'] if f.doc['accessors'][s['input']]['count']==205) if deploy else clip['samplers'][0]
            inp=src['input'];count=f.doc['accessors'][inp]['count']
            clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=child,path='translation')))
            clip['samplers'].append(dict(input=inp,interpolation='LINEAR',output=f.put(delta if deploy else np.zeros((count,3)))))
        tracks.append(dict(bone=key,rotation=False,data=(delta*[-1,1,1]).ravel().tolist()))
    updates={}
    # Bring the two upper inserts to their stops without landing on a coincident face.
    if stop:
        clip=next(c for c in f.doc['animations'] if c['name']=='CoreDeploy')
        a=np.clip((T-21)/4,0,1)
        # Approach the flush stop after the post has finished travelling.
        v=np.clip((T-72)/14,0,1)
        weight=a*a*(3-2*a)
        if seat:weight*=1-v**3*(10-15*v+6*v*v)
        for i,j in [(335,372),(336,373)]:
            parent=r.parts[i]['bone']; node=r.parts[j]['bone']
            assert r.parent[node]==parent
            ch=next(c for c in clip['channels'] if c['target']=={'node':node,'path':'translation'})
            sam=clip['samplers'][ch['sampler']]
            data=f.get(sam['output']).copy()
            data+=np.outer(stop*weight,w[parent][0,2,:3])*.001
            sam['output']=f.put(data)
            updates[f.nodes[node]['name']]=(data*[-1,1,1]).ravel().tolist()
    if aperture:
        open_rail(r,f,sk)
    out=V.path('30',root/'Models')
    out.parent.mkdir(parents=True,exist_ok=True)
    f.write(out); m=V.Rig(out)
    for old in path.parent.glob('*.json'):
        data=read(old)
        if 'trial' in data:data['trial']=m.sha
        if old.name.endswith('-motion.json'):
            data['tracks']+=tracks
            for track in data['tracks']:
                if not track['rotation'] and track['bone'] in updates:
                    track['data']=updates[track['bone']]
        save(out.parent/old.name,data)
    print(m.sha,len(m.parts),len(m.joints),flush=True)
    return m
def open_rail(r,f,sk):
    for side,i,h,s in [('L',336,373,1),('R',335,372,-1)]:
        a,b=[r.parts[k] for k in (i,h)]
        assert b['name']=='Seat'+side+'490 insert'
        # Transfer faces to the same rigid insert in its flush pose.
        moved=r.skin({k:v[87:88] for k,v in r.raw.items()})
        H=sk[a['bone']][0]@np.linalg.inv(moved[a['bone']][0])@moved[b['bone']][0]
        orig=base(a,sk)[a['f']].astype('f8')
        orig[:,:,0]*=s
        box=np.c_[np.vstack((np.eye(3),-np.eye(3))),[119.4,56.8,-80.85,-82.8,-22.3,100.5]]
        keep,extra=split(orig,box)
        keep[:,:,0]*=s;extra[:,:,0]*=s
        install(r,f,sk,i,keep)
        home=dict(sk);home[b['bone']]=H[None]
        band=base(b,home)[b['f']]
        install(r,f,home,h,np.vstack((band,extra)))
if __name__=='__main__':build()
