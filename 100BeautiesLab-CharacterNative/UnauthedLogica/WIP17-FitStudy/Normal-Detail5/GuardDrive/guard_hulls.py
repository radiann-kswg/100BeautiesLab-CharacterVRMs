"""F1 collision inputs use actual visual tips, independently of the render-time floor correction."""
from guards import *
from supports import basis,poly,cKDTree,moderngl,sample

def geom(n,phi):
    m=V.Rig(V.path(n,OUT/'Sources'))
    sk=m.skin({k:v[:1] for k,v in m.raw.items()})
    pts=[];idx=[]
    for i,p in enumerate(m.parts):
        pts.append(base(p,sk)[:,:3]@basis(phi).T)
        idx.extend([i]*len(p['v']))
    pts=np.vstack(pts)
    k=ConvexHull(pts).vertices
    return m,pts[k],np.array(idx)[k]

def prepare():
    inputs=read(PAD/'Support/hulls.json')['hulls']
    for h in inputs:
        n=h['id'].split('_')[0]
        rig,P,I=geom(n,h['phi'])
        tree=cKDTree(P)
        def name(i):return rig.parts[i]['name']
        for layer in [h]+h['extra']:
            err,ids=tree.query(np.array(layer['xyz']).reshape(-1,3))
            if err.max()>.001:
                v=P[np.unique(ids)]
                layer.update(poly(v[ConvexHull(v).vertices]))
        tips=P[[name(i).startswith('Guard') for i in I]]
        if len(tips)>120:
            keep=tips[:1]
            for _ in range(119):
                keep=np.vstack((keep,tips[cKDTree(keep).query(tips)[0].argmax()]))
            tips=keep
        if np.linalg.matrix_rank(tips-tips.mean(0),tol=.01)<3:
            # Add actual vertices behind a nearly planar edge, never synthetic mass.
            axis=unit(tips.mean(0))
            close=P[(P@axis>135)&(P@axis<(tips@axis).min()-.5)]
            tips=np.vstack((tips,close[cKDTree(close).query(tips)[1]]))
        assert len(tips)>=4
        h['extra'].append(poly(tips[ConvexHull(tips).vertices]))
        h['sourceSha']=rig.sha
        print(h['id'],len(tips),flush=True)
    (RUN/'Support').mkdir(exist_ok=True,parents=True)
    save(RUN/'Support/hulls.json',dict(hulls=inputs))

if __name__=='__main__':prepare()

