"""Rebuild the two F1 support meshes from the revised VRMs and match the selected and alternate samples."""
from scan16 import *
from bank import reduce
from scipy.spatial import cKDTree
def check():
    revisions=[]
    sample=read(before/'Paired/hulls.json')['hulls']
    locked={x['id']:x for x in read(prev/'Locked/Drive/hulls.json')['hulls']}
    for spec in read(base/'rollCheck.json'):
        n=spec['id']
        if n not in ('06','189'):continue
        m=Model(n,current(n))
        c,=reduce(m,spec)
        assert c['sha']==read(current(n)/n/'model.json')['sha256']
        for key in ['xyz','tri','cg','phi','mass']:assert c[key]==locked[n][key]
        angle=np.deg2rad(c['phi'])
        B=np.array([[np.sin(angle),0,np.cos(angle)],[0,1,0],[-np.cos(angle),0,np.sin(angle)]])
        tree=cKDTree((m.points(1)-[0,174.7,0])@B.T)
        src=[r for r in sample if r['id']==n]
        assert len(src)==2
        for h in src:
            delta=tree.query(np.asarray(h['xyz']).reshape(-1,3))[0].max()
            print(n,h['sha'][:10],delta,'mm',np.max(abs(np.array(h['cg'])-c['cg'])))
            assert delta<.001 and h['phi']==c['phi'] and h['mass']==c['mass']
        old,=[x for x in src if not 'model'in x]
        for key in ['xyz','tri','cg','phi','mass']:assert c[key]==old[key]
        revisions.append(dict(c,reference=old['sha']))
        alt,=[r for r in read(prev/'Alt/hulls.json')['hulls'] if r['id']==n]
        # Retain alternate support ordering and preserve its origin for provenance.
        revisions.append(dict(alt,model=c['sha']))
    assert len(revisions)==4
    path=folder/'Trials'
    path.mkdir(exist_ok=True)
    save(path/'hulls.json',dict(hulls=revisions))
if __name__=='__main__':check()
