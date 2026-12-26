"""Measure deployed length, floor contact and seam positions on the emitted VRM."""
import sequence as s
from assembly import out,model,origin,src
from sequence import File,np,json
from scipy.spatial import ConvexHull
from packet import digest
s.m=q=File(out/src.name)
s.ib=q.get(q.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
s.parent={c:i for i,node in enumerate(q.nodes) for c in node.get('children',[])}
def world(p,k):
    return p[k]@np.linalg.inv(s.ib[q.joints.index(q.lut[k])])
def check(mode):
    p=s.pose(mode)
    parts3=[];ground=[];arms={'L':[],'R':[]}
    for k,v,_,ix,mat in s.parts():
        if k in ('Core','BaseRail','Tray','SlideA','SlideB'):continue
        side=k[6] if k.startswith(('Bridge','Barrel')) else k[4] if k.startswith('Fold') else k[-1]
        t=p[k][-1]
        rear=(v@t[:3,:3].T+t[:3,3])[:,2]*1000
        parts3.append((side,k,rear.min(),rear.max()))
        fc=(p[k][:,1,:3]@v[ConvexHull(v,qhull_options='QJ').vertices].T).min(1)+p[k][:,1,3]
        ground.append(fc)
        if not k.startswith(('Bridge','Fold')):arms[side].append(fc)
    extent=[]
    for d in (['L','R'] if mode=='ToTwin' else ['LR']):
        a=[x for x in parts3 if x[0] in d]
        length=float(max(x[3] for x in a)-min(x[2] for x in a))
        assert abs(length-(800 if mode=='ToTwin' else 1100))<.002
        extent.append(round(length,4))
    ends=[];errors=[]
    for side in 'LR':
        bars=[world(p,'Bridge'+side+str(i)) for i in range(sum(k.startswith('Bridge'+side) for k in p))]
        def end(x):return x[:,:3,3]+x[:,:3,2]*.129
        for a,b in zip(bars,bars[1:]):errors.append(np.linalg.norm(end(a)-b[:,:3,3],axis=1))
        ends.append(end(bars[-1]))
    last=120 if mode=='ToTwin' else 145
    gap=np.linalg.norm(ends[0]-ends[1],axis=1)[:last]
    err=max(gap.max(),np.max(errors))*1000
    assert err<.001
    base=np.asarray([np.min(v,axis=0)[:120] for v in arms.values()])
    if mode=='ToGatling':base=np.min(base,axis=0)
    assert abs(base).max()*1000<.002
    core=world(p,'Core')
    grip={k:np.round(world(p,'GunGrip'+k)[-1,:3,3]*1e3,4).tolist() for k in 'LR'}
    assert abs(core[-1,1,3]-.915)<1e-5
    return dict(lengthMm=extent,gripMm=grip,coreMm=(core[-1,:3,3]*1000).round(4).tolist(),axisGapMaxMm=err,
                supportErrorMm=abs(base).max()*1000,minWithLinksMm=np.min(ground)*1000)
if __name__=='__main__':
    data=dict(source=digest(src),output=digest(out/src.name),joints=len(q.joints),materials=len(q.doc['materials']),
              triangles=sum(len(ix)//3 for _,_,_,ix,_ in s.parts()),
              motion={a:check(a) for a in ['ToGatling','ToTwin']})
    assert data['triangles']<=250000 and data['materials']<=40
    (out/'dimensions.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf8')
    print(data)
