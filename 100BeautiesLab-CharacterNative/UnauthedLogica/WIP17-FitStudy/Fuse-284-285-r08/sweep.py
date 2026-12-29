"""Check continuous separation between units on actual exported VRM1 triangles and keys.
Requires ranges.py. Assumes 1 rigid weight, constant scale, linear translation and quaternion slerp.
"""
from pathlib import Path
import json,struct,collections,numpy as np
from scipy.spatial.transform import Rotation
home=Path(__file__).resolve().parent
def load(p):return json.loads((home/p).read_text('utf8'))
mapping=load('ranges.json')
base='7274IS284-285-FuseR08-'
b=(home/(base+'WIP.vrm')).read_bytes()
n=struct.unpack_from('<I',b,12)[0]
d=json.loads(b[20:20+n])
def acc(i):
    a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
    assert 'byteStride' not in v
    return np.frombuffer(b,dtype={5126:'<f4',5123:'<u2',5125:'<u4'}[a['componentType']],
        count=a['count']*{'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']],
        offset=28+n+v.get('byteOffset',0)).reshape(a['count'],-1)
def mm(v):return np.asarray(v,dtype=float)[...,[0,2,1]]*[1000,-1000,1000]
nodes=d['nodes']; root=mm(nodes[0]['translation'])
assert d['skins'][0]['joints']==list(range(len(d['skins'][0]['joints'])))
inv=acc(d['skins'][0]['inverseBindMatrices']).reshape(-1,4,4).transpose((0,2,1))
assert np.allclose(inv[:,:3,:3],np.eye(3))
anim,=d['animations']
clip=load(base+'motion.json')
channels={}
for ch,tr in zip(anim['channels'],clip['tracks'],strict=True):
    i=ch['target']['node'];p=ch['target']['path']
    assert nodes[i]['name']==tr['bone'] and (p=='rotation')==tr['rotation']
    sm=anim['samplers'][ch['sampler']]
    assert sm['interpolation']=='LINEAR'
    assert np.allclose(acc(sm['input']).ravel(),np.arange(601)/24)
    val=acc(sm['output']).astype(float)
    assert np.array_equal(val,val[::-1])
    signs=[1,-1,-1,1] if tr['rotation'] else [-1,1,1]
    assert abs(np.asarray(tr['data']).reshape(val.shape)-val*signs).max()<1e-8
    channels[i,p]=val[:301]
V={};rot=[];piv=[];pos=[];faces={};order=[];part_joints=[]
for mesh in d['meshes']:
    pr,=mesh['primitives']
    at=pr['attributes']
    xyz=mm(acc(at['POSITION']))
    J=acc(at['JOINTS_0'])
    i=int(J[0,0])
    assert np.all(J[:,0]==i) and np.all(acc(at['WEIGHTS_0'])==[1,0,0,0])
    assert i in nodes[0]['children']
    idx=acc(pr['indices']).reshape(-1,3)
    for label,start,count in mapping[mesh['name']]:
        sel=idx[start:start+count]
        order.append(label);part_joints.append(i)
        V[label]=xyz[np.unique(sel)]
        faces[label]=xyz[sel]
        piv.append(-mm(inv[i,:3,3]))
        rot.append(Rotation.from_quat(channels[i,'rotation'][:,[0,2,1,3]]*[1,-1,1,1]).as_matrix())
        pos.append(mm(channels[i,'translation'])+root)
assert len(V)==len(order)>369
R=np.array(rot).transpose(1,0,2,3);P=np.array(pos).transpose(1,0,2)
pivot=np.array(piv)
lo=np.array([v.min(0) for v in V.values()]); hi=np.array([v.max(0) for v in V.values()])
C=(lo+hi)/2-pivot;H=(hi-lo)/2
center=np.einsum('tnij,nj->tni',R,C)+P
half=np.einsum('tnij,nj->tni',abs(R),H)
radius=np.linalg.norm(abs(C)+H,axis=1)
def arc(A):
    # Compute angle from endpoints. All intervals use a shortest arc.
    angle=np.arccos(np.clip((np.einsum('tnij,tnij->tn',A[:-1],A[1:])-1)*.5,-1,1))
    return (radius*angle**2/8)[:,:,None]
err=arc(R)
mn=np.minimum((center-half)[1:],(center-half)[:-1])-err
mx=np.maximum((center+half)[1:],(center+half)[:-1])+err
L=np.array([i for i,k in enumerate(order) if k[:3]=='285'])
U=np.array([i for i,k in enumerate(order) if k[:3]=='284'])
suspect=collections.defaultdict(list)
tol=.005
for k in range(300):
    c=np.ones((len(L),len(U)),dtype=bool)
    for axis in (2,0,1):
        c&=(mx[k,L,None,axis]+tol>=mn[k,U,axis][None,:])&(mx[k,U,axis][None,:]+tol>=mn[k,L,None,axis])
    for i,j in zip(*np.nonzero(c)):suspect[L[i],U[j]].append(k)
def bounds(i,k,f):
    assert abs(R[k,i]-R[k+1,i]).max()<1.e-6
    q=(V[order[i]]-pivot[i])@R[k,i].T+(1-f)*P[k,i]+f*P[k+1,i]
    return q
def bore_distance(label,sgn):
    # Clip the pelvis triangles to the pin's deepest 10 mm of wall. Project the
    # clipped polygons to YZ, and measure distance to the axis including their interiors.
    best=1e6
    for triangle in faces[label]:
        pts=[]
        for a,b in zip(triangle,np.roll(triangle,-1,axis=0)):
            da=a[0]*sgn-240;db=b[0]*sgn-240
            if da>=0:pts.append(a)
            if (da>=0)!=(db>=0):pts.append(a+(b-a)*da/(da-db))
        if len(pts)<2:continue
        q=np.array(pts)[:,1:]-[148,911];q1=np.roll(q,-1,axis=0)
        cross=q[:,0]*q1[:,1]-q[:,1]*q1[:,0]
        if cross.min()>1e-8 or cross.max()<-1e-8:return 0
        edge=q1-q
        u=np.clip(-(q*edge).sum(1)/np.maximum((edge*edge).sum(1),1.e-15),0,1)
        best=min(best,float(np.linalg.norm(q+u[:,None]*edge,axis=1).min()))
    return best
print('Narrow candidates',[(order[i],order[j]) for (i,j) in suspect],flush=True)
results=[]
for (i,j),ks in suspect.items():
    a,b=order[i],order[j]
    eps=float(err[ks,i].max()+err[ks,j].max())
    assert eps<1e-7,(a,b,eps)
    if 'Waist lock' in b and 'Pelvis' in a:
        sgn=np.sign(pivot[j,0])
        x=1e8;r=0
        for k in ks:
            for t in (0,1):
                pin=bounds(j,k,t)-P[k,i]+pivot[i]
                x=min(x,min(pin[:,0]*sgn))
                r=max(r,np.linalg.norm(pin[:,1:]-[148,911],axis=1).max())
        gap=bore_distance(a,sgn)-r
        mode='socket'
        assert x>240 and gap>1.98,(x,gap)
    elif 'Thigh clamp' in b:
        axis=np.array([np.sign(pivot[j,0])*285,0,107]);axis/=np.linalg.norm(axis)
        gap=min((bounds(j,k,t)@axis).min()-(bounds(i,k,t)@axis).max() for k in ks for t in (0,1))
        mode='inclined'
        assert gap>tol
    elif 'Deck' in a and 'Sole' in b:
        # Changing separating axis during approach. Both boxes translate in this interval.
        gap=1.e6
        for k in ks:
            for u in range(64):
                v,w=[np.vstack([bounds(z,k,f/64) for f in (u,u+1)]) for z in (i,j)]
                gap=min(gap,max((v.min(0)-w.max(0)).max(),(w.min(0)-v.max(0)).max()))
        mode='subdivision'
        assert gap>tol
    else:
        gap=min(bounds(j,k,t)[:,2].min()-bounds(i,k,t)[:,2].max() for k in ks for t in (0,1))
        mode='seated'
        assert ('Knee shelf' in a and 'Sole' in b or 'Deck' in a and 'Pelvis' in b) and abs(gap)<tol
    results.append([a,b,mode,round(float(gap),6),min(ks),max(ks)])
print('Narrow phase:',results)
assert sum(x[2]=='seated' for x in results)==5
report=dict(toleranceMm=tol,parts=len(V),pairs=len(L)*len(U),intervals=300,exactReverse=True,channels=len(channels),
    maxChordBoundMm=float(err.max()),details=results)
(home/'sweep.json').write_text(json.dumps(report,indent=2)+'\n','utf8')
