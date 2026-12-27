"""Alternative that preserves the previous rigid groups, including at fractional keys."""
from links import *
from rigid import Rotation,sample
from verify import check
import shutil
dst=root/'Locked'
def write(n,sliding=False):
    source=Model(n,parent/'Models')
    m=Model(n,root/'Models')
    groups=read(root/'PairCheck'/(n+'.json'))
    assert groups['sha']==digest(m.path) and groups['previous']==digest(source.path)
    folder=dst/n;folder.mkdir(parents=True,exist_ok=True)
    lookup={m.nodes[node]['name']:j for j,node in enumerate(m.j)}
    original=source.fk(np.arange(1,206),True)
    dep,roll=m.doc['animations']
    mp=next(m.path.parent.glob('*-motion.json'));data=read(mp)
    rp=next(m.path.parent.glob('*-roll.json'))
    info=read(m.path.parent/'model.json')
    xforms={}
    def bind(i):
        if i not in xforms:
            node=m.nodes[i]
            A=np.eye(4)
            A[:3,:3]=Rotation.from_quat(node.get('rotation',[0,0,0,1])).as_matrix()
            A[:3,3]=node.get('translation',[0,0,0])
            xforms[i]=bind(m.parent[i])@A if i in m.parent else A
        return xforms[i]
    for i in m.j:bind(i)
    fixed=[];undo=[]
    extra=[]
    if sliding and n=='82':
        extra=[('Guide075','Foot side L'),('Guide056','Foot side R')]
    for x,y,old,new in groups['pairs']+[[a,b,None,None]for a,b in extra]:
        if old is not None and old[0]<.01 and new[2]<=.02:continue
        i,j=lookup[x],lookup[y];a,b=m.j[i],m.j[j]
        assert not m.nodes[b].get('children') and (y.startswith('Guide') or (x,y) in extra)
        assert b not in {v['node']for v in m.doc['extensions']['VRMC_vrm']['humanoid']['humanBones'].values()}
        if new is not None and new[2]>.02:undo.append(y)
        # Keep the authored tiny integer variations; remove the unsupported sliding paths.
        if old is None or old[0]>=.01:
            L=np.linalg.inv(original[:,i])@original[:,j]
            L[:,:3,3]*=.001
            A=np.linalg.inv(bind(a))@bind(b)
            oldkids=m.nodes[m.parent[b]]['children'];oldkids.remove(b)
            if not oldkids:del m.nodes[m.parent[b]]['children']
            m.nodes[a].setdefault('children',[]).append(b)
            m.nodes[b].update(translation=A[:3,3].tolist(),rotation=Rotation.from_matrix(A[:3,:3]).as_quat().tolist())
            fixed.append([x,y])
        for k in ('translation','rotation'):
            q=sample(m,dep,b,k);u=sample(m,roll,b,k)
            if not q and old is not None and old[0]<.01:
                assert not u
                continue
            assert q and u
            rot=k=='rotation'
            if old is not None and old[0]<.01:
                o=source.get(sample(source,source.doc['animations'][0],b,k)['output'])
            elif rot:
                o=Rotation.from_matrix(L[:,:3,:3]).as_quat()
                for t in range(1,len(o)):
                    if o[t-1]@o[t]<0:o[t]*=-1
            else:o=L[:,:3,3]
            o=o.astype('<f4')
            q['output']=m.put(o);u['output']=m.put(o[:1])
            track,=[t for t in data['tracks'] if t['bone']==y and t['rotation']==rot]
            track['data']=(o.astype(float)*([1,-1,-1,1]if rot else [-1,1,1])).round(10).ravel().tolist()
    assert undo or fixed
    m.write(folder/m.path.name)
    save(folder/mp.name,data)
    shutil.copyfile(rp,folder/rp.name)
    active=[r for r in info['clearance'] if m.nodes[m.j[m.geom[r[0]][0]]]['name']not in undo]
    info.update(parentStability=groups['sha'],sha256=digest(folder/m.path.name),motion=digest(folder/mp.name),
        linked=fixed,sliding=extra,reverted=undo,clearance=active)
    save(folder/'model.json',info)
    check(folder)
    q=Model(n,dst)
    F=np.arange(1,88.01,.125);Y=q.fk(F,True)
    measure=[(error(Y,lookup[x],lookup[y]),x,y) for x,y,*_ in groups['pairs']]
    assert max(z[2]for z,x,y in measure)<.02
    assert max(z[0]for z,x,y in measure)<.01
    r=Model(n,root/'Models')
    assert q.doc['skins']==r.doc['skins'] and q.doc['meshes']==r.doc['meshes']
    d={str(f):float(np.max(np.linalg.norm(q.points(f)-r.points(f),axis=1)))for f in (1,88,118,205)}
    assert max(d.values())<.0005
    save(folder/'audit.json',dict(id=n,sha=digest(q.path),previous=groups['sha'],deltaMm=d,maxDrift=max(measure),pairs=measure))
    print(n,len(fixed),undo,d,max(measure))
if __name__=='__main__':write(sys.argv[1],'--sliding' in sys.argv)
