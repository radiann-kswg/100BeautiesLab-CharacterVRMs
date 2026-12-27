"""Add current 27/30 sources to the support trial, preserving the control comparison shapes."""
from edge_geometry import *
def prepare_final():
    hs=[h for h in read(RUN/'Pads/hulls.json')['hulls'] if h['id'].split('_')[0] not in ['27','30']]
    select={(n,direction):new for n,direction,old,new in read(OUT/'selection.json')}
    for h in read(BASE/'Steer/hulls.json')['hulls']:
        n=h['id'].split('_')[0]
        m,p,idx=geom(n,h['phi'])
        h.update(specified=True,forwardCode=select[n,1],reverseCode=select[n,-1],sourceSha=m.sha)
        # No change in the set of exterior contacts for 27 or 30.
        for layer in [h]+h.get('extra',[]):
            assert cKDTree(p).query(np.array(layer['xyz']).reshape(-1,3))[0].max()<.001
        hs.append(h)
    assert len(hs)==10
    for h in hs:
        n=h['id'].split('_')[0]
        assert h['sourceSha']==V.digest(V.path(n,OUT/'Sources'))
    save(RUN/'Pads/hulls.json',dict(hulls=hs))
if __name__=='__main__':prepare_final()
