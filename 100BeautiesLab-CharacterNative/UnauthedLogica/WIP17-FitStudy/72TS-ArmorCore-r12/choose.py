from rig import *
from link import against,count
def direct(m):
    k=m.k
    if not (D/"work"/(k+"-direct.npz")).exists():return []
    data=np.load(D/"work"/(k+"-direct.npz"))
    pairs=data["pair"]
    rows=[]
    for name in sorted(m.names0,key=lambda n:(m.parts[pairs[:,0]]==m.index[n]).sum()):
        ids=pairs[m.parts[pairs[:,0]]==m.index[name]]
        if len(ids)==0:continue
        paths=m.world(np.arange(103)[:,None,None],ids)
        lengths=norm(paths[:,:,1]-paths[:,:,0])
        lo,hi=lengths.min(0),lengths.max(0)
        r=1.75
        rank=np.argsort(hi/(lo-6*r)+hi*.008+np.abs(lo-50)*.005)
        for i in rank:
            line=paths[:,i]
            if count(lengths[:,i],r)>20:continue
            if against(rows,np.arange(103),line[:,0],line[:,1],r).all():
                rows.append(dict(plate=name,root=m.names[m.parts[ids[i,1]]],faces=ids[i].tolist(),
                                 points=line.tolist(),radius=r))
                break
    return rows
