from pads import *
from supports import basis,poly,cKDTree,ConvexHull,moderngl,sample
from drive import build as harness
from report import RUN
def geom(n,phi):
    m=V.Rig(V.path(n,OUT/'Sources'))
    sk=m.skin({k:v[:1] for k,v in m.raw.items()})
    allp=[];ids=[]
    for i,p in enumerate(m.parts):
        a=sk[p['bone']][0]
        allp.append((p['v']@a[:3,:3].T*1000+a[:3,3]-V.C)@basis(phi).T)
        ids.extend([i]*len(p['v']))
    P=np.vstack(allp);i=ConvexHull(P).vertices
    return m,P[i],np.array(ids)[i]
if __name__=='__main__':
    dest=RUN/'Support'
    harness(dest)
    data=[]
    for n,folder,num in [('11','Final',2),('273','Damp',11),('280','Damp',21)]:
        src=read(BASE/folder/'hulls.json')['hulls']
        for h in src:
            if not h['id'].startswith(n+'_') or not h['id'].endswith('_'+str(num)):continue
            m,P,I=geom(n,h['phi'])
            tree=cKDTree(P)
            for layer in [h]+h['extra']:
                u=np.array(layer['xyz']).reshape(-1,3)
                err,ids=tree.query(u)
                if err.max()>.001:
                    v=P[np.unique(ids)]
                    layer.update(poly(v[ConvexHull(v).vertices]))
            # One extra layer fitted to the actual support tips. No replacement sphere.
            pads=P[[m.parts[i]['name'].endswith(' shoe') and m.parts[i]['name'].startswith('Pad') for i in I]]
            if len(pads)>120:
                pts=pads[[0]]
                for _ in range(119):
                    nearest=cKDTree(pts).query(pads)[0]
                    pts=np.vstack((pts,pads[nearest.argmax()]))
                pads=pts
            h['extra'].append(poly(pads[ConvexHull(pads).vertices]))
            h['sourceSha']=m.sha
            data.append(h)
            print(h['id'],len(pads),h['forwardCode'],h['reverseCode'],flush=True)
    assert len(data)==6
    save(dest/'hulls.json',dict(hulls=data))
