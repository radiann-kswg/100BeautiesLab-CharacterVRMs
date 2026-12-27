"""Ground-5. Trial clips only. Use the deployed 280 for reference and Deploy-35 for animation."""
from rig import *

SHA = dict(zip(IDS,'acf9268611d5 688168260a69 271eb42b8579 5ccd666b570c 40bdf7e54937'.split()))
PRE = np.arange(1,89)
MIRROR = np.r_[np.arange(88),np.full(30,87),np.arange(86,-1,-1)]

def rotate_group(a,tr,f):
    # Apply the same world-space rigid motion to a telescoping terminal
    # and its separately parented guides. Rebuild their local channels.
    w=a.world(tr)
    j=a.ids
    pin=next(p for p in a.parts if p['name']=='Pin stem pin')
    stem=j['Wheel stem']
    pivot=points(pin['v'].mean(0,keepdims=True)*1000,w[stem]@a.ibm[stem])[:,0]
    retract=curve((52-f)/5.75)
    angle=np.deg2rad(3)*curve((f-21)/6)*retract
    offset=(w[j['Strut 1']]@a.ibm[j['Strut 1']])[:,:3,:3]@[0.,-73.2,-31.46]
    offset*= (curve((f-21)/4.5)*retract/np.linalg.norm(offset,axis=1))[:,None]
    q=R.from_rotvec(w[stem][:,:3,0]*angle[:,None]).as_matrix()
    active=(f>21)&(f<52)
    for b in [j['Strut 2'],j['Strut 3'],stem]+[j[f'Guide{k:03}'] for k in range(88,94)]:
        turn=b not in (j['Strut 2'],j['Strut 3'])
        m=w[b]
        if turn:
            m[:,:3,3]=pivot+(q@(m[:,:3,3]-pivot)[...,None])[...,0]
            m[:,:3,:3]=q@m[:,:3,:3]
        m[:,:3,3]+=offset*(.5 if b==j['Strut 2'] else 1)
        local=np.linalg.inv(w[a.parent[b]])@m
        for kind,v,default in [('translation',local[:,:3,3]/1000,[0,0,0]),
                               ('rotation',R.from_matrix(local[:,:3,:3]).as_quat(),[0,0,0,1])]:
            if not turn and kind=='rotation': continue
            x=tr.setdefault((b,kind),np.tile(np.array(a.nodes[b].get(kind,default),float),(len(f),1)))
            if kind=='rotation': v[(v*x).sum(1)<0]*=-1
            x[active]=v[active]

def support(a,tr,f):
    # Lower face containing the projection of C. Its normal is the trial
    # gravity direction. Only evaluate during tripod handover.
    s=a.skin(tr)
    tilt=np.zeros((len(f),3))
    for i in np.flatnonzero((f>37)&(f<46)):
        eq=ConvexHull(a.hull(s,i)).equations
        eq=eq[eq[:,1]<-.99]
        face=eq[np.argmax(-eq[:,3]/eq[:,1])]
        x,_,z=face[:3]/face[1]
        axis=np.array([-z,0,x])
        angle=np.arctan(np.linalg.norm(axis))
        assert angle<np.deg2rad(2.3)
        tilt[i]=axis*angle/max(np.linalg.norm(axis),1e-12)
    q=R.from_rotvec(tilt)
    r=a.root
    t=tr[r,'translation']*1000
    tr[r,'translation']=(q.apply(t-C)+C)/1000
    rot=tr.setdefault((r,'rotation'),np.tile(a.nodes[r].get('rotation',[0.,0.,0.,1.]),(len(f),1)))
    active=(f>37)&(f<46)
    rot[active]=(q[active]*R.from_quat(rot[active])).as_quat()
    return np.rad2deg(np.linalg.norm(tilt,axis=1))

def make(n,a,f):
    tr=a.interpolate(f)
    if n=='30': rotate_group(a,tr,f)
    if n in ('11','273','27','280'):
        # Keep the knuckles on their original pivots; adjust only the hinge stroke.
        gain={'11':-.65*curve((f-1)/5)*curve((23-f)/6),
              '273':-.5*curve((f-1)/5)*curve((23-f)/6),
              '27':.25*curve((f-5)/5)*curve((20-f)/5)+.75*curve((f-12)/6)*curve((27-f)/5),
              '280':curve((f-5)/5)*curve((20-f)/5)}[n]
        for side in 'LR':
            k=a.ids['Cheek '+side],'rotation'
            on=gain!=0
            u=R.from_quat(tr[k][on]).as_rotvec()
            tr[k][on]=R.from_rotvec(u*(1+gain[on,None])).as_quat()
    tilt=support(a,tr,f) if n=='11' else np.zeros(len(f))
    y=a.floor(a.skin(tr))
    if n in ['27','280']:
        # Keep hover clearance fixed once the chassis is clear.
        target=y[0]+(16-y[0])*curve((f-1)/(18 if n=='27' else 6))
        mask=(f>1)&(f<87)
    else:
        target=np.zeros_like(y)
        mask=(f>=16)&(f<76)
    tr[a.root,'translation'][mask,1]+=(target-y)[mask]/1000
    return tr,tilt

def subfloor(a,tr,k):
    f=1+np.arange((len(next(iter(tr.values())))-1)*k+1)/k
    return a.floor(a.skin(a.interpolate(f,tr)))

def fit(n,a):
    # Retain the original articulated knots; insert time only into the
    # constant tail. Preserve F88..118 and F205, at 24 fps.
    extra={'11':[38.68,38.75,42.55,42.844,42.925,43.065,43.125,43.16,43.752,44.272],
           '273':[42.24,42.43,42.54,42.591,42.64,42.74,42.86],
           '30':[],'27':[],'280':[]}[n]
    limit={'11':10,'273':10,'30':4,'27':6,'280':1}[n]
    while True:
        f=np.sort(np.r_[PRE[:88-len(extra)],extra]).astype(float)
        f[-1]=88
        tr,angle=make(n,a,f)
        m=subfloor(a,tr,16)
        if len(extra)>=limit: break
        is_hover=n in ('27','280')
        score=abs(m-(16 if is_hover else 0))*((np.arange(len(m))>=16*19)&(np.arange(len(m))<75*16))
        score[::16]=0
        i=score.argmax()
        if score[i]<.015: break
        extra.append(np.interp(i/16,np.arange(88),f))
    if n not in ('27','280'):
        # Raise both ends only where within-frame rotation would cross the floor.
        m=subfloor(a,tr,64)
        d=np.maximum(0,.0006-np.minimum(m[16*64:76*64].reshape(-1,64).min(1),m[17*64:77*64:64]))
        tr[a.root,'translation'][16:77,1]+=np.maximum(np.r_[0,d],np.r_[d,0])/1000
    return f,angle,{k:x[MIRROR].astype('<f4') for k,x in tr.items()}

def write(n,a,f,angle,tr,dst):
    p=File(a.src)
    an=next(x for x in p.doc['animations'] if x['name']=='CoreDeploy')
    samp=an['samplers']
    channels={(c['target']['node'],c['target']['path']):samp[c['sampler']] for c in an['channels']}
    assert len(channels)==len(samp)
    side=dict(model='7274IS'+n,frames=205,fps=24,tracks=[])
    for key,x in tr.items():
        b,prop=key
        if key not in channels:
            an['channels'].append(dict(sampler=len(samp),target=dict(node=b,path=prop)))
            channels[key]=dict(input=samp[0]['input'],interpolation='LINEAR')
            samp.append(channels[key])
            channels[key]['output']=p.put(x)
        else:
            s=channels[key]
            assert s.get('interpolation','LINEAR')=='LINEAR'
            acc=p.doc['accessors'][s['output']]
            v=p.doc['bufferViews'][acc['bufferView']]
            assert v['byteLength']==x.nbytes and acc['count']==len(x) and not acc.get('byteOffset',0)
            start=v.get('byteOffset',0)
            p.bin[start:start+x.nbytes]=x.tobytes()
            if 'min' in acc:
                acc.update(min=x.min(0).tolist(),max=x.max(0).tolist())
        rot=prop=='rotation'
        data=x.astype(float)*([1,-1,-1,1] if rot else [-1,1,1])
        side['tracks'].append(dict(bone=a.nodes[b]['name'],rotation=rot,data=data.round(9).ravel().tolist()))
    # CoreRest is a separate, fully closed pose. Never change the bay anchor.
    y=a.floor(a.skin({k:x[:1] for k,x in tr.items()}))[0]
    offsets=-curve(np.arange(13)/12)*y
    rest=dict(name='CoreRest',channels=[],samplers=[])
    one=p.put(np.array([0.],np.float32),bounds=True)
    times=p.put(np.arange(13)/24,bounds=True)
    for (b,prop),x in tr.items():
        x=x[:1]
        move=b==a.root and prop=='translation'
        if move:
            x=np.repeat(x,13,axis=0)
            x[:,1]+=offsets/1000
        rest['channels'].append(dict(sampler=len(rest['samplers']),target=dict(node=b,path=prop)))
        rest['samplers'].append(dict(input=times if move else one,output=p.put(x),interpolation='LINEAR'))
    p.doc['animations'].append(rest)
    dst.parent.mkdir(parents=True,exist_ok=True)
    p.write(dst)
    def save(name,o):
        (dst.parent/f'7274IS{n}-{name}.json').write_text(json.dumps(o,separators=(',',':'))+'\n')
    save('motion',side)
    save('rest',dict(model=side['model'],fps=24,offsetMm=offsets.round(7).tolist()))
    save('origin',dict(geometry=a.sha,source=a.sha,trial=hashlib.sha256(dst.read_bytes()).hexdigest(),sourceFrame=f.tolist(),tiltDeg=angle.round(6).tolist()))
    print(n,'extra',f[f!=np.floor(f)],'tilt',max(angle),'core lift',y,flush=True)

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser()
    ap.add_argument('--deploy',type=Path,default=HERE.parent/'Deploy-35/Models')
    ap.add_argument('units',nargs='*')
    args=ap.parse_args()
    for n in args.units or IDS:
        a=Rig(path(n,args.deploy if n=='280' else SOURCE))
        assert a.sha.startswith(SHA[n]),a.sha
        write(n,a,*fit(n,a),path(n,HERE/'Models'))
