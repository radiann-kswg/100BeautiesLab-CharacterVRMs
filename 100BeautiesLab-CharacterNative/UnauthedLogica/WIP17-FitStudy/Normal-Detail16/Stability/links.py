"""Use the same integer tolerance as Claude's codex21 check. Keep the original groups for both reads."""
from inspect16 import *
import numpy as np
def rigid(m):
    joints=sorted(set(int(k)for k,_,_ in m.geom.values()),key=lambda j:m.j[j])
    W=m.fk(np.arange(1,89),True)
    while joints:
        i,*joints=joints
        if not joints:break
        relative=np.linalg.inv(W[:,i])[:,None]@W[:,joints]
        d=np.abs(relative-relative[0])
        fixed=(d[:,:,:3,:3].max((0,2,3))<5e-5)&(d[:,:,:3,3].max((0,2))<.02)
        g=[j for j,same in zip(joints,fixed)if same]
        for j in g:yield i,j
        joints=[j for j in joints if j not in g]
def error(W,i,j):
    rel=np.linalg.inv(W[:,i])@W[:,j]
    dv=rel[:,:3,3]
    allkeys=np.linalg.norm(dv-dv[0],axis=1)
    norm=np.linalg.norm(dv-dv[np.arange(len(dv))//8*8],axis=1)
    t=int(norm.argmax())
    return [round(float(norm[t]),7),1+t/8,round(float(allkeys[::8].max()),7)]
def scan(n):
    a=Model(n,parent/'Models')
    b=Model(n,root/'Models')
    assert a.nodes==b.nodes and a.j==b.j
    pairs=list(rigid(a))
    W=a.fk(np.arange(1,88.1,.125),True)
    Y=b.fk(np.arange(1,88.1,.125),True)
    tables=[]
    for i,j in pairs:
        p=error(W,i,j);q=error(Y,i,j)
        tables.append([a.nodes[a.j[i]]['name'],a.nodes[a.j[j]]['name'],p,q])
    folder=root/'PairCheck';folder.mkdir(exist_ok=True)
    save(folder/(n+'.json'),dict(id=n,previous=digest(a.path),sha=digest(b.path),pairs=tables))
    print(n,len(tables),max([r[2][0]for r in tables]or[0]),len([r for r in tables if r[3][2]>.02]),[(x,y)for x,y,p,q in tables if q[2]>.02][:4])
if __name__=='__main__':scan(sys.argv[1])
