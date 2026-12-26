"""ID1 B tank study: fixed saddle engagement and static track clearance, mm."""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
import json
import hashlib
import numpy as np
from scipy.spatial import ConvexHull
from tracks import model, hardware, links

root = Path(__file__).resolve().parent


def triangles(items, name):
    return np.concatenate([v[t] for n,_,_,v,_,t,_ in items if n == name])


def heights(tri, x, z):
    """Intersections of an upward ray with mesh triangles, ignoring vertical faces."""
    a,b,c = np.swapaxes(tri.astype(float),0,1)
    u,v = b-a,c-a
    det = u[:,0]*v[:,2]-u[:,2]*v[:,0]
    dx,dz = x-a[:,0],z-a[:,2]
    use = abs(det)>1.e-7
    s = (dx*v[:,2]-dz*v[:,0])[use]/det[use]
    t = (dz*u[:,0]-dx*u[:,2])[use]/det[use]
    inside = (s>=-1.e-7)&(t>=-1.e-7)&(s+t<=1.0000001)
    return np.unique((a[use,1]+s*u[use,1]+t*v[use,1])[inside].round(5))


def upper(tri,x,z):
    return heights(tri,x,z)[-1]


def bearing_sweep(band, x):
    """Inner band polygon at a shared X. Validate its convexity before using half-planes."""
    t = band.reshape(-1,3)
    a = np.unique(t[np.isclose(t[:,0],x)][:,[2,1]],axis=0)
    # Every section has two loops. The outer loop is exactly the convex hull.
    outside = ConvexHull(a)
    a = np.delete(a,outside.vertices,axis=0)
    inside = ConvexHull(a)
    assert len(inside.vertices)==len(a)
    return inside.equations


def run(side, sign, items, hull, base):
    band = triangles(items,side+'Band')
    shoes = triangles(items,side+'Tread')
    pins = triangles(items,side+'Pin')
    saddle = triangles(items,side+'Saddle')
    carrier = triangles(items,side+'Chassis')
    x0 = np.min(band[:,:,0]*sign)
    x1 = np.max(band[:,:,0]*sign)
    raised = np.max(saddle[saddle[:,:,1]>382.001][:,0]*sign)
    track = np.vstack([band,shoes,pins]).reshape(-1,3)
    seat = []
    for z in [-825,945]:
        # Measure actual floors (the underside is bevelled near the corners).
        floor = heights(hull,sign*480,z)[0]
        top = upper(saddle,sign*480,z)
        ceiling = min(y for y in heights(band,sign*620,z) if y>300)
        low = upper(saddle,sign*620,z)
        connection = upper(carrier,sign*620,z) - heights(saddle,sign*620,z)[0]
        assert top>floor and connection>0 and low<ceiling
        seat.append(dict(z=z, hullAt480=float(floor), raisedTop=float(top),
                         hullEngagement=float(top-floor), carrierEngagementAt620=float(connection),
                         beltAt620=float(ceiling), saddleTopAt620=float(low), returnGap=float(ceiling-low)))

    # The band is prismatic along X. All vertices of the interior fixed parts
    # must lie inside its inner loop. The saddle is split at the inboard step.
    half = bearing_sweep(band, sign*x0)
    gaps = {}
    for key in ('Saddle','Chassis','Bearer','Roller','Guide','End'):
        t = triangles(items,side+key)
        t = t[((t[:,:,0]*sign).max(1)>=x0)&((t[:,:,0]*sign).min(1)<=x1)]
        p = np.unique(t.reshape(-1,3)[:,[2,1]],axis=0)
        gap = -np.max(p@half[:,:2].T+half[:,2])
        gaps[key] = round(float(gap),4)
        assert gap>=-.001, (key,gap)

    # Conservative guard/deck bounds include tread cleats and pin heads.
    high = track[:,1].max()
    inside_x = (track[:,0]*sign).min()
    overhead = {}
    for k in ('Guard','Lip','Front','Rear'):
        overhead[k] = round(float(triangles(items,side+k)[:,:,1].min()-high),4)
    floor = []
    for k,_,_,v,_,f,_ in base:
        t = v[f]
        overlap = (t[:,:,0]*sign).max(1) >= inside_x
        if np.any(overlap):
            floor.append(float(t[overlap,:,1].min()))
    overhead['deck'] = round(min(floor)-float(high),4)
    assert min(overhead.values())>0 and raised<inside_x

    # Compare the actual shoe corners along each successive pin-to-pin line.
    foot = [v[t] for n,_,c,v,_,t,_ in items if n==side+'Tread' and c==0][0]
    corners = foot.reshape(links,-1,3)[:,:,[2,1]]
    p = corners.mean(1)
    u = np.roll(p,-1,axis=0)-p
    u /= np.linalg.norm(u,axis=1)[:,None]
    front = np.einsum('ijk,ik->ij',corners,u).max(1)
    rear = np.einsum('ijk,ik->ij',np.roll(corners,-1,axis=0),u).min(1)
    assert (rear>front).all()
    return dict(seat=seat, innerBandGap=gaps, topBounds=overhead,
                raisedToBandX=float(x0-raised),raisedToShoeX=float(inside_x-raised),
                shoeToShoeAxisGap=round(float((rear-front).min()),4))


if __name__ == '__main__':
    fixed = [q for q in model('Track') if not q[0].startswith(('Port','Starboard'))]
    gear = list(hardware())
    hull = triangles(fixed,'chest Hull Ivory')
    report = dict(units='mm',tracksSha256=hashlib.sha256((root/'tracks.py').read_bytes()).hexdigest(),
                  scope='Static mesh. Inner loop half-planes and vertical rays. No rolling interpolation.')
    for prefix,sign in [('Port',1),('Starboard',-1)]:
        report[prefix] = run(prefix,sign,gear,hull,fixed)
    (root/'seat.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8')
    print(report['Port'])
