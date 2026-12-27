from guards import *
from control import OUT,BASE,RUN
from guard_hulls import sample,moderngl,basis,cKDTree,poly
from surfaces import xyz
from stats5 import read as rows

def risk(n,k):
    if n=='273':return k.startswith(('V2_visor','V2_eye','Seat eye'))
    return k.startswith(('Shoe hinge arm','Rail door rod')) and k[-3:] in (('400','490') if n=='30' else ('383','473'))
def geom(n,phi):
    m=V.Rig(V.path(n,OUT/'Sources'))
    parts=xyz(m,1)
    pos=np.vstack(list(parts.values()))
    idx=np.repeat(np.arange(len(parts)),[len(x) for x in parts.values()])
    I=ConvexHull(pos).vertices
    return m,pos[I]@basis(phi).T,idx[I]
def compare(n,ctx):
    a=np.arange(120000)+.5;y=1-2*a/len(a);q=a*2.39996322972865;r=np.sqrt(1-y*y)
    d=np.c_[r*np.cos(q),y,r*np.sin(q)]
    def height(pts,d):
        return 4*sample(ctx,pts[ConvexHull(pts).vertices]/4,d)[0]
    result={}
    normals=[];closed=[]
    for tag,src in [('before',BASE/'Models'),('after',OUT/'Sources')]:
        model=V.Rig(V.path(n,src));v=xyz(model,1)
        t,u=[np.vstack([x for k,x in v.items() if risk(n,k)==f]) for f in (True,False)]
        full=np.vstack([t,u])
        normal=np.vstack(list(xyz(model,88).values()))
        normals.append(height(normal,d))
        closed.append(height(full,d))
        gaps=height(u,d)-height(t,d)
        result[tag]=dict(min=float(gaps.min()),hits=int((gaps<=.001).sum()),radius=float(np.linalg.norm(full,axis=1).max()),sha=model.sha)
        if n=='273':
            eyes=np.vstack([p for k,p in v.items() if k.startswith(('Seat eye','V2_eye'))])
            result[tag]['eyeGap']=float((height(u,d)-height(eyes,d)).min())
    result.update(normalDelta=float(abs(normals[1]-normals[0]).max()),closedDelta=float(abs(closed[1]-closed[0]).max()),count=len(d))
    print(n,result,flush=True)
    save(OUT/(n+'-edge.json'),result)
def prepare():
    hs=read(BASE/'Support/hulls.json')['hulls']
    for h in hs:
        n=h['id'].split('_')[0]
        m,p,idx=geom(n,h['phi'])
        h['sourceSha']=m.sha
        tree=cKDTree(p)
        for layer in [h]+h['extra']:
            err,j=tree.query(np.array(layer['xyz']).reshape(-1,3))
            if err.max()>.001:
                v=p[np.unique(j)]
                layer.update(poly(v[ConvexHull(v).vertices]))
        if n=='273':
            G=p[[m.parts[i]['name'].startswith('Edge') for i in idx]]
            assert len(G)>4
            keep=G[:1]
            for _ in range(min(120,len(G))-1):
                keep=np.vstack((keep,G[cKDTree(keep).query(G)[0].argmax()]))
            h['extra'].append(poly(keep[ConvexHull(keep).vertices]))
        print(h['id'],len(p),flush=True)
    save(RUN/'Pads/hulls.json',dict(hulls=hs))
if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    for n in sys.argv[1:]:compare(n,ctx)
    ctx.release()
    if not sys.argv[1:]:prepare()
