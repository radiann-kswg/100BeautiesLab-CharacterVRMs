"""Compare fixed profiles, only changing the outer edge. Keep the 10 mm seat depth."""
from routes import *
def profile(a,s,amount,power):
    m=a.mesh(shoe(s)).copy()
    center=m.bounds[:,0].mean()
    sign=1 if s=='L' else -1
    u=np.maximum(0,(m.vertices[:,0]-center)*sign)
    m.vertices[:,0]-=sign*amount*(u/u.max())**power
    return m
def compare_profiles(n):
    a=source(n)
    ctx=gpu();gl=ctx.compute_shader(sections.GLSL)
    s='L';k=shoe(s)
    before=a.mesh(k)
    post=a.mesh('Rail door post '+s)
    bar=a.mesh('Rail rail cross rod '+s+'R')
    ref=walls(ctx,gl,before)
    out=[]
    for power in [1.,1.25,1.5,1.75,2.]:
        for amt in [2.72,3.15,3.4,3.55,3.65,3.75,3.85,3.95]:
            m=profile(a,s,amt,power)
            wall=walls(ctx,gl,m)
            # An independent lower bound on width using convex support planes.
            hull=m.convex_hull
            width=np.ptp(hull.vertices@hull.face_normals.T,axis=0).min()
            r=dict(amt=amt,power=power,mm=wall,width=width)
            out.append(r)
            if min(width,wall)<ref-.0001:continue
            r['clearance']=gap(a,rod(s,473),k,q=m).min()
            land=tm.boolean.intersection([m,post])
            r['post']=land.volume
            r['joint']=tm.boolean.intersection([m,bar]).volume
            # Quadrature proxy for the first moment of the existing transfer patch.
            t=m.subdivide().subdivide().subdivide().subdivide()
            lo,hi=land.bounds
            p=t.triangles_center
            inside=np.linalg.norm(np.maximum(0,np.maximum(lo-p,p-hi)),axis=1)<=.15
            r['centre']=np.average(p[inside,0],weights=t.area_faces[inside])
            print(power,amt,*[round(r[i],4) for i in ['mm','width','clearance','centre','post']],flush=True)
    log(HERE/f'{n}-profiles.json',out)
    gl.release();ctx.release()
if __name__=='__main__':compare_profiles(sys.argv[1])
