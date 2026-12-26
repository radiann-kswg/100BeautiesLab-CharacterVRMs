"""Compact A bridge. Keep the receiver's final sockets, close the arms for pickup."""
from assembly import *
def transfer(mode):
    p=prepare(mode)
    # Reduce the travel of the carriage. Receiver takes the load and moves
    # the tray/core up and back; the host itself is not part of this file.
    a=ease((frame-1)/35)
    pull=ease((frame-52)/31)
    for k in ('BaseRail','SlideA','SlideB','Tray','Core'):
        col(p,k)[:,2]=.440*a+.534*pull
    if mode=='ToTwin':
        close=ease((frame-58)/53)*(1-ease((frame-135)/10))
        for k in cloud:
            if not body(k):continue
            sign=1 if k.rstrip('1234').endswith('L') else -1
            col(p,k)[:,0]-=sign*.232*close
            col(p,k)[:,2]-=.047*close
    return p
def compact(mode,p):
    twin=mode=='ToTwin'
    roots=[];brace={}
    for side,r in zip('LR',[(.284,.585,-.159),(-.016,.585,.159)]):
        key='Belt'+side
        c=points(p,key,r)
        roots.append(c)
        # Land the short support on an actual point on the band, not on its legend.
        bindpoint=cloud[key][np.argmin(np.linalg.norm(cloud[key]-r,axis=1))]
        a=points(p,key,bindpoint)
        normal=row(np.cross(c-a,p[key][:,:3,0]))
        brace['Seat'+side]=(a,c,normal,0)
    centre=np.mean(roots,axis=0)
    t=ease((frame-88)/23)[:,None]
    release_amount=ease((frame-120)/14)[:,None] if twin else np.zeros_like(t)
    rails4={}
    for j,side in enumerate('LR'):
        root=roots[j]
        end=centre+(root-centre)*release_amount
        direction=row(centre-root)
        # Two V pairs. In single mode put the middle joint above the grip,
        # using the point symmetric location on the other half.
        sign=1 if not j else -1
        mid=(root+end)*.5
        if not twin:mid+=sign*t*np.array([.015,0,.076])
        for k,(a,b) in enumerate(((root,mid),(mid,end))):
            v=.5*(b-a)
            d=np.linalg.norm(v,axis=1)
            assert d.max()<.129,(mode,side,k,d.max())
            e=row(np.where(d[:,None]>.000001,v,direction))
            if twin:
                u=np.array([0.,-1,0])
            else:
                u=np.array([-1.,0,0.]) if k==0 else np.array([0.,0.,1])
                mix=ease((frame-36)/48)[:,None]
                u=u*sign*mix+np.array([0.,-1,0])*(1-mix)
            axis=row(np.cross(e,u))
            offset=np.cross(axis,e)*np.sqrt(.129**2-d*d)[:,None]
            elbow=a+v+offset
            for m,(x,y) in enumerate(((a,elbow),(elbow,b))):
                z=2*k+m
                rails4['Bridge'+side+str(z)]=(x,y,axis,z+1)
    rails4.update(brace)
    return rails4
if __name__=='__main__':build(transfer,lambda paths:rails(paths,compact))
