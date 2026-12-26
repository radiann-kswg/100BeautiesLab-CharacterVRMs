"""Folding, equal-length bars, pinned in the two inner openings of the belt."""
from route import *
length=104.
def data(p,mode):
    boxes=[];centres=[];basis=[]
    def obb(k,c,r):
        R=p[k][:,:3,:3]
        centres.append((R@c)+p[k][:,:3,3]*1000)
        basis.append(R);boxes.append(r)
    for k,(c,r) in bounds.items():
        if 'Belt' not in k:
            obb(k,c,r)
        else:
            s=sign(k)
            for y,h in [(525,6),(592,16)]:obb(k,[s*150,y,0],[150,h,118])
            for d in (-1,1):obb(k,[s*150,553,d*108],[150,23,12])
    a=np.stack([points(p,'Belt'+k,[s*.010,.553,s*.049])*1000 for k,s in zip('LR',[1,-1])],axis=1)
    c=a.mean(1,keepdims=True)
    b=np.zeros((145,2,7,3))
    for i,s in enumerate((1,-1)):
        k='Belt'+'LR'[i]
        t=ease((frame-36)/42)[:,None]
        r=np.array([0,0,s*43.])
        z=a[:,i]
        # Paired staggered return in the recess.
        u=p[k][:,:3,0]*s
        B=b[:,i]
        for j in range(7):
            B[:,j]=z+(c[:,0]-z)*(j/6)+u*(j%2)*length
        # Bias to the open edge, out of the working volume of the grips.
        route=c[:,0].copy()
        e=ease((frame-55)/38)[:,None]
        route[:,1]-=e[:,0]*227
        if mode=='ToTwin':
            l=z+np.array([-s*151.,-121,s*36.])
            m=route+np.array([s*159.,8,s*130.])
        else:
            l=z+np.array([s*33.,-157.,s*9.])
            m=route+np.array([s*130.,-24.,-5.])
        for j,v in enumerate([z,l,m,route]):
            mid=z+(c[:,0]-z)*(j/3)
            target=mid+(v-mid)*e
            if j:
                B[:,j*2]=(1-t)*B[:,j*2]+t*target
                B[:,j*2-1]=(B[:,j*2]+B[:,j*2-2])*.5+((1-t)*u*length+t*np.array([s*5,38 if j==1 else -24,42*s]))
        if mode=='ToTwin':
            w=ease((frame-120)/14)[:,None]
            for j in range(1,7):
                st=z+u*(length*(j%2))-p[k][:,:3,2]*s*16*j
                B[:,j]=(1-w)*B[:,j]+w*st
    return dict(pos=b,band=np.stack([p['Belt'+k] for k in 'LR'],1),c=np.stack(centres,1),R=np.stack(basis,1),r=np.array(boxes))
def export():
    for mode in modes:np.savez(scratch/(mode+'-input.npz'),**data(reroute(mode),mode))
def result(mode,p):
    q=np.load(scratch/(mode+'-solution.npy'))*.001
    # Keep the inboard pair below the left grip as the two assemblies pass.
    if mode=='ToTwin':
        q[:,0,2:5,1]-=.001*np.interp(frame,[88,90,92,93,94,95],[0,2,6,6,2,0])[:,None]
    result={}
    for i,side in enumerate('LR'):
        for j in range(0,6,2):
            x,y,z=(q[:,i,j+k] for k in range(3))
            ax=unit(z-x)
            d=(z-x)*.5
            guide=y-(x+z)*.5
            n=unit(guide-ax*multiply(guide,ax)[:,None])
            assert norm(d).max()<length*.001,(j,side,norm(d).max())
            m=x+d+n*np.sqrt((length*.001)**2-norm(d)**2)[:,None]
            normal=unit(np.cross(ax,n))
            for l,(a,b) in enumerate(((x,m),(m,z))):
                result['Bridge'+side+str(j+l)]=(a,b,normal,l)
    return result
if __name__=='__main__':export()
