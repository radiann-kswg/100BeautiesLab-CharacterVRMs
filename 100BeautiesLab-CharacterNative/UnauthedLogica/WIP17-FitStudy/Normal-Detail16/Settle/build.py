"""Build on the selected Stability variant, preserving its fixed relationships and outer poses."""
from source import *
import revise,upgrade,time
from verify import check
models=folder/'Models'
def build(n,choose=False):
    m=original(n)
    paths=read(folder/('Select' if choose else 'Paths')/(n+'.json'))
    guarded=protect(m)
    upgrade.src=source(n)
    upgrade.out=models
    # validate() reads the original skin and reopens the revision with the same axis convention.
    revise.base=source(n)
    revise.out=models
    js={k:j for k,(j,_,_)in m.geom.items()}
    start=time.time()
    while paths:
        for k,a,b,c,d,p in paths:
            node=m.nodes[m.j[js[k]]]
            assert not node.get('children') and node['name']not in guarded
        proof=revise.write(original(n),n,paths)
        key=models/n/'model.json'
        meta=read(key)
        previous=read(source(n)/n/'model.json')
        meta.update(parentDetail16=previous['parentDetail16'],parentPreferred=previous['sha256'],
            stabilityPaths=previous['clearance'],clearance=paths)
        save(key,meta)
        q=upgrade.validate(n,paths,32)
        print(n,len(paths),q['before'],q['after'],q['longer'][:3],q['minY'],round(time.time()-start,1),flush=True)
        if not q['longer'] and q['minY']>=0:
            assert not q['new'] and q['after'][1]<q['before'][1]
            q.update(guarded=sorted(guarded),clipCheck=proof,source=units[n]['folder'])
            save(models/n/'audit.json',q)
            if choose:
                (folder/'Paths').mkdir(exist_ok=True)
                save(folder/'Paths'/(n+'.json'),paths)
            return
        assert choose
        exclude={js[k]for a,b,*_ in q['longer']for k in (a,b)}
        exclude.update(js[k]for k,y in q['minimum'].items()if y<0)
        paths=[p for p in paths if js[p[0]] not in exclude]
    raise ValueError('No safe path '+n)
if __name__=='__main__':build(sys.argv[1],'--choose'in sys.argv)
