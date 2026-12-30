"""Continuous floor bounds over a fixed-axis SLERP and piecewise-linear center motion."""
import numpy as np


def polygon(tri,axis):
    v=tri.reshape(-1,3)[:,[axis,2]]
    # Discard inner points only if the reconstructed polygon contains
    # their entire disk. This is checked below for each actual input.
    pts=np.unique(v[(v*v).sum(1)>=172**2],axis=0).tolist()
    def scan(points):
        half=[]
        for x,y in points:
            while len(half)>1:
                a,b=half[-2]
                u,z=half[-1]
                if (u-a)*(y-b)>(z-b)*(x-a):break
                half.pop()
            half.append((x,y))
        return half[:-1]
    hull=np.array(scan(pts)+scan(reversed(pts)))
    edges=np.roll(hull,-1,axis=0)-hull
    normals=np.column_stack([edges[:,1],-edges[:,0]])/np.linalg.norm(edges,axis=1)[:,None]
    assert (hull*normals).sum(1).min()>172.
    angles=np.mod(np.arctan2(edges[:,1],edges[:,0]),np.pi*2)
    return hull,angles


def certify(d,translations):
    name='Transfer__Core'
    t,v,interp=translations
    assert interp=='LINEAR'
    t=t.astype(float)
    v=v.astype(float)*1000
    times=d.orig[name,'rotation'][0].astype(float)
    assert d.orig[name,'rotation'][2]=='LINEAR'
    r=d.r[name]
    angles=np.unwrap(np.arctan2(r[:,d.axis,2],r[:,2,2]))
    points,changes=polygon(d.tri[name],d.axis)
    result={}
    # At the turn the accumulated orientation need not be 0 mod 2 pi.
    for label,a,b in [('out',266,296),('back',304,334)]:
        sl=slice(a,b+1)
        sign=1 if a==266 else -1
        theta=angles[sl]-angles[a]
        assert abs(abs(theta[-1])-2*np.pi)<1.e-6
        assert np.all(np.diff(theta)*sign>0)
        assert abs(r[sl,1-d.axis,1-d.axis]-1.).max()<1.e-7
        knots=np.mod(sign*changes,2*np.pi)
        switches=np.interp(knots,theta*sign,times[sl])
        inside=t[(t>=times[a])&(t<=times[b])]
        ts=np.unique(np.r_[inside,times[sl],switches])
        angle=np.interp(ts,times[sl],theta)
        z=np.interp(ts,t,v[:,2])+d.center[a,2]-np.interp(times[a],t,v[:,2])
        height=(np.column_stack([np.sin(angle),-np.cos(angle)])@points.T).max(1)
        gap=z-height
        # On fixed-contact intervals the gap is convex. For any vertex
        # the max departure from its chord is bounded by R delta^2 / 8.
        sag=d.radius*np.diff(angle)**2/8
        lower=np.minimum(gap[:-1],gap[1:])-sag
        chord=np.column_stack([np.interp(ts,times[sl],d.center[sl,i]) for i in range(3)])
        pos=np.column_stack([np.interp(ts,t,v[:,i]) for i in range(3)])
        distance=np.linalg.norm((pos-pos[0])-(chord-chord[0]),axis=1)
        result[label]=dict(samples=len(inside),intervals=len(angles[sl])-1,max_sag=float(sag.max()),
          sample_min=float(gap.min()),continuous_lower=float(lower.min()),continuous_upper=float(gap.max()),
          center_chord_error=float(distance.max()))
    return result

