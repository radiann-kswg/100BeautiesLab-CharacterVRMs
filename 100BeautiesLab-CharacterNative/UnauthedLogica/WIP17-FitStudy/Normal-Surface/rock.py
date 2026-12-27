"""Closed-assembly rolling test. One table per trial, in 0.05-degree steps."""
from surface_frame import *

def bake(n):
    src=path(n,OUT/'Models')
    m=Rig(src)
    # Use a small yaw offset if this gives more bilateral contacts.
    az={'11':63.5,'273':67.5,'30':81,'27':88.25,'280':94.25}[n]
    angle=np.deg2rad(az)
    alpha=15 if n=='30' else 10
    k=alpha*20
    t=np.arange(-k,k+1)*np.pi/3600
    v=m.hull(m.skin({b:p[:1] for b,p in m.raw.items()}),0)-C
    x,y,z=v.T
    u=x*np.sin(angle)+z*np.cos(angle)
    lateral=-x*np.cos(angle)+z*np.sin(angle)
    plane=np.c_[u,-y]
    h=plane[ConvexHull(plane).vertices]@np.stack([np.sin(t),np.cos(t)])
    floor=h.max(0)
    arc=np.r_[0,np.cumsum((floor[1:]+floor[:-1])*np.pi/7200)]
    arc-=arc[k]
    # Test lateral coverage of the centre in a 0.1 mm contact band.
    ids=np.flatnonzero(np.linalg.norm(plane,axis=1)>=floor.min()-.101)
    bad=[]
    for j in range(0,len(t),64):
        th=t[j:j+64]
        low=plane[ids]@np.stack([np.sin(th),np.cos(th)])>=floor[None,j:j+64]-.1
        bad.extend(np.flatnonzero(~((low[lateral[ids]>=0].any(0))&(low[lateral[ids]<=0].any(0))))+j)
    data=dict(model='7274IS'+n,trial=m.sha,azimuth=float(az),degrees=alpha,
              spanMm=np.ptp(floor),outside=int(len(bad)),heightMm=floor.round(7).tolist(),
              alongMm=arc.round(7).tolist())
    assert abs(floor[k]-json.loads(next(src.parent.glob('*-rest.json')).read_bytes())['offsetMm'][-1]-174.7)<.0002
    (src.parent/f'7274IS{n}-rock.json').write_text(json.dumps(data,separators=(',',':'))+'\n')
    print(n,az,np.ptp(floor),len(bad),flush=True)

if __name__=='__main__':
    for n in sys.argv[1:] or IDS:bake(n)
