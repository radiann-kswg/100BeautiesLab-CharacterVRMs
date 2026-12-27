from rigid import *
import shutil
def make(n,plan):
    src=ref(n); dst=path(n,OUT/'Models')
    dst.parent.mkdir(exist_ok=True,parents=True)
    g=File(src);j=read(src.with_name(f'7274IS{n}-motion.json'))
    ids={};clip=next(c for c in g.doc['animations'] if c['name']=='CoreDeploy')
    fixed=links(Rig(src))
    for name,(win,vec) in plan.items():
        for bone,sign in [(name,1),(name.replace(' L',' R'),-1)]:
            target=g.lut[bone]
            v=np.array(vec)*[sign,1,1]
            channel=next(c for c in clip['channels'] if c['target']==dict(node=target,path='translation'))
            sampler=clip['samplers'][channel['sampler']]
            assert sampler.get('interpolation','LINEAR')=='LINEAR'
            pos=g.get(sampler['output'])
            assert pos.shape==(205,3)
            tr=next(x for x in j['tracks'] if x['bone']==bone and not x['rotation'])
            assert np.max(abs(np.reshape(tr['data'],(-1,3))-pos*[-1,1,1]))<1e-6
            w=weight(np.arange(1,206),win)
            updated=(pos+w[:,None]*v*.001).astype('<f4')
            assert np.array_equal(updated[w==0],pos[w==0])
            sampler['output']=g.put(updated)
            tr['data']=(updated.astype(float)*[-1,1,1]).round(10).ravel().tolist()
            ids[bone]=dict(keys=win,localMm=v.tolist())
    g.write(dst); sha=digest(dst)
    dump(dst.parent/(f'7274IS{n}-motion.json'),j)
    for section in ['surface','balance','rest']:
        f=path(n,prev).with_name(f'7274IS{n}-{section}.json')
        info=read(f)
        if 'trial' in info:
            assert info['trial']==digest(path(n,prev))
            info['trial']=sha
        dump(dst.parent/f.name,info)
    m=Rig(dst); orig=Rig(src)
    assert not set(fixed)-set(links(m)), 'Rigid pair detached'
    for k,b in m.raw.items():
        if not np.array_equal(b,orig.raw[k]):
            assert k[1]=='translation' and m.nodes[k[0]]['name'] in ids
            assert np.array_equal(b[87:118],orig.raw[k][87:118])
            assert np.array_equal(b[[0,-1]],orig.raw[k][[0,-1]])
    print(n,sha[:12],len(ids),flush=True)
    dump(OUT/'Changes'/(n+'.json'),dict(original=digest(path(n,prev)),source=digest(src),trial=sha,strokes=ids,fixed=len(fixed)))
def probe(n,sub):
    dest=OUT/('Dense' if sub==32 else 'Check')
    folder=prev
    if n in ['11','273']:
        folder=scratch/'Fuse'
        stage=path(n,folder);stage.parent.mkdir(parents=True,exist_ok=True)
        shutil.copyfile(ref(n),stage)
    end=205 if sub==32 else 88
    only=list(read(OUT/'Changes'/(n+'.json'))['strokes'])
    for prefix,root in [('before',folder),('after',OUT/'Models')]:
        d=dest/prefix; f=d/(n+'.json')
        if f.exists():
            r=read(f)
            if r.get('groups')==only and r['sha']==digest(path(n,root)) and r['sub']==sub and r['steps']==1+(end-1)*sub:continue
        survey(n,root,d,sub,only,end)
        r=read(f);r['groups']=only;dump(f,r)
    a,b=[read(dest/k/(n+'.json')) for k in ('before','after')]
    x,y=map(counter,[a,b])
    change=lambda i,j:[i,j,b['bones'][i],b['bones'][j],x.get((i,j),0),y.get((i,j),0)]
    report=dict(unit=n,before=len(x),after=len(y),first=sum(x.values()),last=sum(y.values()),
                gone=[change(*z) for z in x.keys()-y.keys()],
                increase=[change(*z) for z in y if y[z]>x.get(z,0)],
                broken=[change(*z) for z in x if x[z]==a['steps'] and x[z]!=y.get(z,0)])
    dump(dest/(n+'.json'),report);print(str(report)[:650],flush=True)
if __name__=='__main__':
    for n in sys.argv[2:]:
        if sys.argv[1]=='make':make(n,read(OUT/'plans.json')[n])
        else:probe(n,int(sys.argv[1]))
