"""Check the 30 upper-right notch depth against the full-length rods."""
from door import *
from fitlib import surface
import fcl
def variant(a,z):
    k=doorname('R')
    q=tm.boolean.difference([a.mesh(k),cutter('R',z)])
    assert q.is_volume and q.body_count==1
    for h in a.same('Pin hinge pin R'):
        diff=abs(tm.boolean.intersection([q,a.mesh(h)]).volume-tm.boolean.intersection([a.mesh(k),a.mesh(h)]).volume)
        assert diff<.01,(z,h,diff)
    return q
def replace(f,a,k,q):
    node=next(x for x in f.nodes if x['name']==k)
    prim=f.doc['meshes'][node['mesh']]['primitives'][0]
    M=a.sk[a.bone(k)][0]
    v=surface(q).reshape(-1,6)
    p=(v[:,:3]+C-M[:3,3])@M[:3,:3]*.001
    joint=f.joints.index(a.bone(k))
    vals,idx=np.unique(np.c_[p,v[:,3:]@M[:3,:3]].astype('f4'),axis=0,return_inverse=True)
    prim['attributes'].update(POSITION=f.put(vals[:,:3],bounds=True),NORMAL=f.put(vals[:,3:]),
        JOINTS_0=f.put(np.tile([joint,0,0,0],(len(vals),1)),5123),WEIGHTS_0=f.put(np.tile([1,0,0,0],(len(vals),1))))
    prim['indices']=f.put(idx.ravel(),5125)
def gaps(a,s,door):
    obj=fcl.CollisionObject(tm.collision.mesh_to_BVH(door))
    result={}
    for lv in a.levels:
        for k in ['Rail door rod '+s+' '+lv,'EdgeRod'+s+lv+' plate']:
            b=fcl.CollisionObject(tm.collision.mesh_to_BVH(a.mesh(k)))
            sep=[]
            for M in a.relative(k,doorname(s)):
                b.setTransform(fcl.Transform(M[:3,:3],M[:3,3]))
                sep.append(fcl.distance(obj,b,fcl.DistanceRequest(),fcl.DistanceResult()))
            result[k]=[min(sep),T[np.argmin(sep)]]
    return result
def test(z):
    a=Source('30',DRIVE)
    b=Source('30',BRAKE)
    q=variant(a,z);dest=WORK/('adjust-'+str(z))
    dst=write('30',list(origins('30')),dest)
    f=File(dst);replace(f,a,doorname('R'),q);f.write(dst)
    b=Source('30',dest)
    g=gaps(a,'R',b.mesh(doorname('R')))
    print(z,g,flush=True)
    data=[]
    if min(r[0] for r in g.values())>0:
        for fine,check in [(False,False),(True,False),(True,True)]:
            rr=compare(a,b,'R',fine,check,z)
            data+=rr
            ratio=max(new['MPa']/old['MPa'] for old,new in zip(rr[:6],rr[6:]) if old['zone']=='member')
            print('RATIO',z,fine,check,ratio,flush=True)
            if ratio>1.05:break
    log(WORK/f'right-{z}.json',dict(depth=z,gaps=g,results=data))
if __name__=='__main__':
    for z in sys.argv[1:]:test(float(z))
