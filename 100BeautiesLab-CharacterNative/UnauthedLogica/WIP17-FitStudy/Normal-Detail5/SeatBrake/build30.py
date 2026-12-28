"""30. Recover the window/rail surface on extension, with independent rigid slides."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'GuideBrake'))
from relief import *
ROOT=Path(__file__).resolve().parent
GB=ROOT.parent/'GuideBrake'
def split(tris,planes):
    ds=tris[:,:,:3]@planes[:,:3].T-planes[:,3]
    mask=(ds.min(1)<-1e-8).all(1)
    out=[]; inside=[]
    for tri in tris[mask]:
        P=tri
        pieces=[]
        for plane in planes:
            d=P[:,:3]@plane[:3]-plane[3]
            if d.max()<=0:continue
            if d.min()>=0:pieces=[tri];P=[];break
            keep=[];rest=[]
            for j,row in enumerate(P):
                if (d[j-1]>0)!=(d[j]>0):
                    v=P[j-1]+(row-P[j-1])*d[j-1]/(d[j-1]-d[j])
                    keep.append(v);rest.append(v)
                (keep if d[j]>0 else rest).append(row)
            for k in range(1,len(keep)-1):pieces.append([keep[0],keep[k],keep[k+1]])
            P=np.array(rest)
        for k in range(1,len(P)-1):inside.append([P[0],P[k],P[k+1]])
        out.extend(pieces)
    def clean(x):
        x=np.array(x)
        area=np.linalg.norm(np.cross(x[:,1,:3]-x[:,0,:3],x[:,2,:3]-x[:,0,:3]),axis=1)
        return x[area>1e-8]
    return np.concatenate((tris[~mask],clean(out))),clean(inside)
def divide(r,sk,i,stop):
    p=r.parts[i]
    name=p['name']
    sign=1 if name in ('V2_L window','V2_rail top B') else -1
    side='L' if sign==1 else 'R'
    orig=base(p,sk)[p['f']].astype('f8')
    orig[:,:,0]*=sign
    level='400' if 'window' in name else '490'
    rod=next(q for q in r.parts if q['name']=='Rail door rod '+side+' '+level)
    x=sign*base(rod,sk)[:,0]
    x0=float((x.max()+x.min())/2)
    x1=x0+14.7132
    if level=='400':
        y,inner=split(orig,slot([x0,-41.8],[105,-41.75],-66.1,3.05 if sign>0 else 3.2))
    else:
        y,part=split(orig,slot([x0,48.2],[x1,48.25],stop+.5,3.2))
        y,b=split(y,slot([x1,48.25],[x1,29],-77.0,3.2))
        inner=np.concatenate([part,b])
    y[:,:,0]*=sign;inner[:,:,0]*=sign
    return y,inner,side+level
def install(r,f,sk,i,y,key=None,delta=None):
    p=r.parts[i];j=p['bone'];K=sk[j][0]
    v=y.reshape(-1,6).copy()
    v[:,3:]/=np.maximum(1e-8,np.linalg.norm(v[:,3:],axis=1,keepdims=True))
    pos=(v[:,:3]+V.C-K[:3,3])@K[:3,:3]*.001
    vals,index=np.unique(np.c_[pos,v[:,3:]@K[:3,:3]].astype('f4'),axis=0,return_inverse=True)
    if key:
        doc=f.doc
        child=len(f.nodes)
        ib=f.get(f.skin['inverseBindMatrices'])
        f.skin['inverseBindMatrices']=f.put(np.vstack([ib,ib[f.joints.index(j)]]))
        f.nodes[j].setdefault('children',[]).append(child)
        f.nodes.append(dict(name=key,translation=delta[0].tolist()))
        f.joints.append(child);f.lut[key]=child
        f.add(key,doc['materials'][p['mat']]['name'],vals[:,:3],vals[:,3:],index.ravel())
        f.nodes[-1]['name']=doc['meshes'][-1]['name']=key+' insert'
        for clip in doc['animations']:
            deploy=clip['name']=='CoreDeploy'
            src=next(s for s in clip['samplers'] if doc['accessors'][s['input']]['count']==205) if deploy else clip['samplers'][0]
            inp=src['input'];count=doc['accessors'][inp]['count']
            clip['channels'].append(dict(sampler=len(clip['samplers']),target=dict(node=child,path='translation')))
            clip['samplers'].append(dict(input=inp,interpolation='LINEAR',output=f.put(delta if deploy else np.tile(delta[0],(count,1)))))
    else:
        mids=[x['mesh'] for x in f.nodes if 'mesh' in x]
        prim=f.doc['meshes'][mids[i]]['primitives'][0];a=prim['attributes']
        a.update(POSITION=f.put(vals[:,:3],bounds=True),NORMAL=f.put(vals[:,3:]),WEIGHTS_0=f.put(np.tile([1,0,0,0],(len(vals),1))),
                 JOINTS_0=f.put(np.tile([f.joints.index(j),0,0,0],(len(vals),1)),5123))
        prim['indices']=f.put(index.ravel(),5125)
def make(stop=-83.35):
    n='30';r=V.Rig(edited(n));f=V.File(edited(n))
    sk=r.skin({k:v[:1] for k,v in r.raw.items()})
    w=r.world({k:v[:1] for k,v in r.raw.items()})
    # Claude ServiceLite only supplies the right rear door. Preserve its exact buffers.
    lite=V.Rig(Path(sys.argv[1]) if len(sys.argv)>1 else V.path('30',ROOT.parent/'ServiceLite'/'Models'))
    assert lite.sha=='654c60a6e827028d6f61582ee54f121044f6ce64bd38e7c1426e860d438aad74'
    key='Armour back shell A Door A R'
    j=next(i for i,p in enumerate(r.parts) if p['name']==key)
    q=lite.parts[j]
    assert q['name']==key and q['bone']==r.parts[j]['bone'] and q['mat']==r.parts[j]['mat']
    prim=f.doc['meshes'][next(u['mesh'] for u in f.nodes if u['name']==key)]['primitives'][0]
    prim['attributes'].update(POSITION=f.put(q['v'],bounds=True),NORMAL=f.put(q['n']),JOINTS_0=f.put(np.tile([f.joints.index(q['bone']),0,0,0],(len(q['v']),1)),5123),WEIGHTS_0=f.put(np.tile([1,0,0,0],(len(q['v']),1))))
    prim['indices']=f.put(q['f'].ravel(),5125)
    tracks=[]
    for i,p in enumerate(r.parts):
        name=p['name']
        if name.startswith('Shoe door sleeve ') and name.endswith('490'):
            # Relieve the overlapping backer only. The original bearing bore
            # (Shoe rod sleeve) still sets the running clearance.
            bar=next(v for v in r.parts if v['name']==name.replace('Shoe door sleeve','Rail door rod'))
            points=base(bar,sk)[:,:2]
            origin=(points.min(0)+points.max(0))*.5
            m=shape(r,sk,i)
            radial=m.vertices[:,:2]-origin
            lip=np.linalg.norm(radial,axis=1)<3.3
            m.vertices[lip,:2]=origin+1.07*radial[lip]
            assert m.is_volume
            install(r,f,sk,i,surface(m))
        if name.startswith('Rail door rod ') and name.endswith('490'):
            q=base(p,sk);q[q[:,2]>-85.61,2]=stop
            install(r,f,sk,i,q[p['f']])
        if name not in ['V2_L window','V2_R window','V2_rail top B','V2_rail top A']:continue
        y,b,key=divide(r,sk,i,stop)
        install(r,f,sk,i,y)
        s=1 if key[0]=='L' else -1
        T=np.minimum(np.arange(1,206),np.arange(205,0,-1))
        def close(a,b):
            u=np.clip((T-a)/(b-a),0,1)
            return 1-u*u*(3-2*u)
        if '400' in key:
            offsets=np.outer(close(6,13),[-7*s,0,12])
        else:
            offsets=np.stack([-31*s*close(12,21),19*close(15,24),18*close(16,25)-2*(1-close(8,12))*close(14,18)],1)
            offsets+=np.outer((1-close(14,17))*close(18,21),[0,3,-1])
        delta=offsets@w[p['bone']][0,:3,:3]*.001
        key='Seat'+key
        install(r,f,sk,i,b,key,delta)
        tracks.append(dict(bone=key,rotation=False,data=(delta*[-1,1,1]).ravel().tolist()))
    path=V.path(n,ROOT/'Models');path.parent.mkdir(exist_ok=True,parents=True)
    f.write(path);m=V.Rig(path)
    for old in edited(n).parent.glob('*.json'):
        data=read(old)
        if 'trial' in data:data['trial']=m.sha
        if old.name.endswith('-motion.json'):data['tracks']+=tracks
        save(path.parent/old.name,data)
    print(m.sha,len(m.parts),len(m.joints))
if __name__=='__main__':make()
