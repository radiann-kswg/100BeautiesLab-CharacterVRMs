"""Locate six colour changes using the F281 orthographic view, without rendering."""
from verify import W,U,F,L,d,np,json,static,matrix,norm,read
from visual import pixels

def trace(ball,projection,uv):
    objects=[]
    for name,node in ball.nodes.items():
        if 'mesh' not in node:continue
        trans=np.array(node.get('translation',[0,0,0]))*1000-[0,0,174.7]
        R=matrix(np.array(node.get('rotation',[0,0,0,1])))
        v=(ball.vertices(name)@R.T+trans)@projection
        if np.any(v[:,:2].min(0)>uv.max(0)) or np.any(v[:,:2].max(0)<uv.min(0)):continue
        from anchors import faces
        triangles=(faces(ball,name)@R.T+trans)@projection
        low,high=triangles.min(1)[:,:2],triangles.max(1)[:,:2]
        for ix,p in enumerate(uv):
            use=np.where(((low<=p)&(high>=p)).all(1))[0]
            if not len(use):continue
            a,b,c=triangles[use].transpose(1,0,2)
            ab=b-a
            ac=c-a
            z=p-a[:,:2]
            def cross(u,v):return u[:,0]*v[:,1]-u[:,1]*v[:,0]
            den=cross(ab,ac)
            ok=abs(den)>1e-10
            den=np.where(ok,den,1.)
            l,m=cross(z,ac)/den,cross(ab,z)/den
            for j in np.flatnonzero(ok&(l>=0)&(m>=0)&(l+m<=1)):
                depth=a[j,2]+l[j]*ab[j,2]+m[j]*ac[j,2]
                objects.append((ix,float(depth),name,int(use[j])))
    hits=[]
    for i in range(len(uv)):
        seq=sorted((x for x in objects if x[0]==i),reverse=True)
        hits.append(None if not seq else dict(node=seq[0][2],face=seq[0][3],depth_mm=seq[0][1]))
    return hits

def run():
    key='4030-281-dock.png'
    a,b=[pixels(U/r/key) for r in ('smooth','lite')]
    changes=np.any(a!=[186,201,217],axis=2)&np.all(b==[186,201,217],axis=2)
    iy,ix=np.nonzero(changes)
    assert len(iy)==6
    xy=np.c_[ix,iy]
    taps=np.array([[0.,0.],[-.25,-.25],[.25,.25],[-.25,.25],[.25,-.25]])
    uv=((xy[:,None,:]+.5+taps-[840,630])*[1,-1]*(640/1260)).reshape(-1,2)
    def unit(x):return x/norm(x)
    eye=unit(np.array([.24,.36,-1.]))
    right=unit(np.cross([0,1,0],-eye))
    up=np.cross(-eye,right)
    basis=np.stack([right,up,eye],axis=1)
    loc=np.array([[-1,0,0],[0,0,-1],[0,1,0]])
    out={}
    for folder in [F,L]:
        src=folder/'4030'
        dock=d.load(src/'dock.glb')
        spin=d.world(dock,d.core)[1][281]
        ball=static(W/read(src/'build.json')['ballSource'])
        out[folder.name]=trace(ball,spin.T@loc.T@basis,uv)
    marks={}
    for k in ('4030','4052'):
        left,right=[pixels(U/r/(k+'-402-core.png'))[350:465,700:950] for r in ('smooth','lite')]
        marks[k]=int(np.any(left!=right,axis=2).sum())
    return dict(frame=281,taps=taps.tolist(),frame402_plate_window_changed_pixels=marks,
        points=[dict(x=int(x),y=int(y),full=a[y,x].tolist(),
        **{key:values[5*i:5*i+5] for key,values in out.items()}) for i,(x,y) in enumerate(xy)])
if __name__=='__main__':print(json.dumps(run(),indent=2))
