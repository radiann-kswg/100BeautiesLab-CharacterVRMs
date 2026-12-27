"""Local strokes (glTF, millimetres). Never move an emblem or light on its own."""
from sweep import weight
from measure import *
EARLY=[6,20,40,58]
MID=[20,37,58,78]
LATE=[33,48,62,82]
SPECS={
'11':[('Lid %s',EARLY,[-4,0,0]),('Collar %sH',[3,10,32,50],[0,-9,0]),('Door A %s',MID,[0,0,-1.5]),('Gate %s',MID,[4,0,0])],
'273':[('Lid %s2',[7,20,40,58],[4,0,0]),('Hand slide %s',[1,8,15,22],[4,0,0]),('Gate %s',MID,[4,0,0])],
'30':[('Lid %s',MID,[0,0,4]),('Fore in %s',[52,59,70,76],[-8,-8,0])],
'27':[('Skirt shoe %s',LATE,[-4,0,0]),('Lid %s',EARLY,[0,0,-1.5]),('Gate %s',MID,[4,0,0]),('Door A %s',MID,[0,0,-1.5]),('Fore in %s',MID,[0,-4,0])],
'280':[('Skirt shoe %s',[20,37,56,67],[-1.5,0,0]),('Skirt car %s',[20,37,56,67],[-1.5,0,0]),('Skirt arm %s',[20,37,56,67],[-1.5,0,0]),('Fore in %s',MID,[0,-4,0]),('Gate %s',LATE,[4,0,0]),('Lid %s',EARLY,[0,0,-1.5])]}
def motions(n):
    for tag,keys,v in SPECS[n]:
        for side,sign in [('L',1),('R',-1)]:
            yield tag%side,keys,np.array(v)*[sign,1,1]
def make(n):
    src=path(n,MODELS);dst=path(n,WORK/'Models')
    dst.parent.mkdir(exist_ok=True,parents=True)
    def aux(s):return src.with_name('7274IS'+n+'-'+s+'.json')
    g=File(src);j=read(aux('motion'))
    clip=next(c for c in g.doc['animations'] if c['name']=='CoreDeploy')
    ids={}
    for bone,t,v in motions(n):
        target=g.lut[bone]
        channel=next(c for c in clip['channels'] if c['target']==dict(node=target,path='translation'))
        sampler=clip['samplers'][channel['sampler']]
        assert sampler.get('interpolation','LINEAR')=='LINEAR'
        pos=g.get(sampler['output'])
        assert pos.shape==(205,3)
        tr=next(x for x in j['tracks'] if x['bone']==bone and not x['rotation'])
        assert np.max(abs(np.reshape(tr['data'],(-1,3))-pos*[-1,1,1]))<1e-6
        w=weight(np.arange(1,206),t)
        updated=(pos+w[:,None]*v*.001).astype('<f4')
        assert np.array_equal(updated[w==0],pos[w==0])
        sampler['output']=g.put(updated)
        tr['data']=(updated.astype(float)*[-1,1,1]).round(10).ravel().tolist()
        ids[bone]=dict(keys=t,localMm=v.tolist())
    g.write(dst)
    sha=digest(dst)
    dump(dst.parent/aux('motion').name,j)
    for section in ['surface','balance','rest']:
        info=read(aux(section))
        if 'trial' in info:
            assert info['trial']==digest(src)
            info['trial']=sha
        dump(dst.parent/aux(section).name,info)
    m=Rig(dst);orig=Rig(src)
    for k,b in m.raw.items():
        if not np.array_equal(b,orig.raw[k]):
            assert k[1]=='translation' and m.nodes[k[0]]['name'] in ids
            assert np.array_equal(b[87:118],orig.raw[k][87:118])
            assert np.array_equal(b[[0,-1]],orig.raw[k][[0,-1]])
    print(n,sha[:12],len(ids),flush=True)
    dump(WORK/'Changes'/(n+'.json'),dict(source=digest(src),trial=sha,strokes=ids))
if __name__=='__main__':
    for n in sys.argv[1:] or IDS:make(n)