"""Map r11 fixed pivots through quadrant symmetries. Proposals for GPU verification."""
from anchors import W,Model,np,faces,phases,norm,suffix,read,hashlib,json

def scan():
    k='4030'
    source=W/'72TS-ArmorCore-r11'/k
    a=Model(source/'CoreDeploy.glb')
    assert hashlib.sha256(a.raw).hexdigest()==read(source/'study.json')['sha256']
    a.audit(True)
    names=list(a.nodes)[1:]
    start=np.cumsum([0]+[sum(a.g['accessors'][x['indices']]['count']//3 for x in a.g['meshes'][n['mesh']]['primitives']) for n in a.g['nodes'][1:]])
    cache={}
    def data(n):
        if n not in cache:
            t=faces(a,n)
            r,x=phases(a,n)
            v=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
            v/=np.maximum(norm(v)[:,None],1.e-9)
            c=t.mean(1)
            cache[n]=(c@r[0].T+x[0],v@r[0].T,r@r[0].T,x)
        return cache[n]
    options={}
    # Direct seeds from first GPU search in 72TS-ArmorCore-r12/work/4030-direct.npz.
    for plate,host in [(109093,30720),(147707,8928),(147698,8933),(147629,8932)]:
        ip,ih=np.searchsorted(start,[plate,host],'right')-1
        src,body=names[ip],names[ih]
        sector=int(next(x for x in src if x.isdigit()))
        for dest in range(4):
            for swap in ([0,1] if 'Scissor' in src else [0]):
                n=f'Armor__Scissor{dest}_{1+swap}' if 'Scissor' in src else f'Armor__Shoulder{dest}'
                target='Original__TS hip cover'+suffix(dest*2+1-swap) if 'Scissor' in src else body
                turn=np.array([[0.,-1.,0],[1.,0.,0.],[0.,0.,1.]])
                mirror=np.eye(3)[[1,0,2]] if swap else np.eye(3)
                R=np.linalg.matrix_power(turn,dest)@mirror@np.linalg.matrix_power(turn,-sector)
                def map_face(old,index,new):
                    old_p,old_n,_,_=data(old)
                    p,v,r,x=data(new)
                    score=norm(p-R@old_p[index])+12*norm(v-R@old_n[index])
                    ix=int(np.argmin(score))
                    pt=r@(p[ix]-x[0])+x
                    return int(start[names.index(new)]+ix),pt,r@v[ix],float(score[ix])
                i,p,u,e1=map_face(src,plate-start[ip],n)
                j,q,v,e2=map_face(body,host-start[ih],target)
                length=norm(q-p)
                d=(q-p)/length[:,None]
                dot=min((u*d).sum(1).min(),-(v*d).sum(1).max())
                if dot>.335 and length.min()>=17:
                    options.setdefault(n,[]).append(dict(plate_id=i,body_id=j,root=target,cos=dot,
                       lo=length.min(),hi=length.max(),seed=[plate,host],map_cost=e1+e2))
    return options

if __name__=='__main__':
    print(json.dumps(scan(),indent=2))
