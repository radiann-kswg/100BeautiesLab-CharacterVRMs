"""Elbow-centre clearance on three initially conflicting 4030 joints (mm)."""
from anchors import *
def clearance(q,t):
    d=t-q
    e=np.roll(d,-1,axis=1)-d
    part=np.clip(-(d*e).sum(-1)/np.maximum((e*e).sum(-1),1e-20),0,1)
    edge=norm(d+part[:,:,None]*e).min()
    h=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
    h=h/np.maximum(1e-12,norm(h))[:,None]
    proj=np.einsum('ij,ij->i',-d[:,0],h)
    mask=np.all((np.cross(d,np.roll(d,-1,axis=1))*h[:,None,:]).sum(-1)>=-1e-8,axis=1)
    return min(edge,np.min(np.where(mask,abs(proj),np.inf)))

def test(root):
    a=Model(W/'72TS-ArmorCore-r11/4030/CoreDeploy.glb')
    a.audit(True)
    rows={r['plate'][7:]:r for r in read(root)}
    results={}
    for n,body in [('Instep0_2','X1__boot'),('Instep2_2','X3__toe-1-0'),('Scissor0_0','Head__TS head')]:
        row=rows[n]
        p=np.asarray(row['points'])
        t=faces(a,body)
        r,x=phases(a,body)
        gaps=[clearance((p[j,1]-x[j])@r[j],t)-row['radius'] for j in range(103)]
        results[n]=dict(part=body,first_three=gaps[:3],radius=row['radius'],minimum=min(gaps),frame=int(np.argmin(gaps)))
    return dict(route_sha=hashlib.sha256(root.read_bytes()).hexdigest(),elbows=results)
if __name__=='__main__':
    print(json.dumps(test(W/'72TS-ArmorCore-r12/4030/mounts.json'),indent=2))
