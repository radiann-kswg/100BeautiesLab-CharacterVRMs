"""Limit the relief to the corner reached by the bar. Keep the upper bearing face."""
from curve import *
def rim(a,s,depth,rise,power):
    m=a.mesh(shoe(s))
    low=m.vertices[m.vertices[:,1]<m.bounds.mean(0)[1]]
    upper=m.vertices[m.vertices[:,1]>m.bounds.mean(0)[1]]
    c=m.bounds.mean(0)[0]
    sign=1 if s=='L' else -1
    t=np.maximum(0,(low[:,0]-c)*sign)
    p=low.copy()
    p[:,0]-=sign*depth*(t/t.max())**power
    # Chamfer between the two ring profiles. Keep the full circumference above the blend.
    q=tm.convex.convex_hull(np.vstack((p,low+[0,rise,0],upper)))
    assert q.is_volume and q.body_count==1
    return q
def screen(n):
    a=source(n)
    ctx=gpu();gl=ctx.compute_shader(sections.GLSL)
    s='L';k=shoe(s);before=a.mesh(k);post=a.mesh('Rail door post '+s)
    ref=walls(ctx,gl,before)
    out=[]
    for rise in [2.5,3.5,4.5,5.5,7.,9.]:
        for amt in [2.8,3.1,3.4,3.7]:
            m=rim(a,s,amt,rise,2.)
            wall=walls(ctx,gl,m)
            r=dict(depth=amt,rise=rise,wall=wall,width=np.ptp(m.vertices@m.face_normals.T,axis=0).min())
            out.append(r)
            r['clearance']=gap(a,rod(s,473),k,q=m).min()
            if r['clearance']<.1 or min(r['width'],wall)<ref-.0001:continue
            land=tm.boolean.intersection([m,post])
            t=m.subdivide().subdivide().subdivide().subdivide()
            lo,hi=land.bounds
            p=t.triangles_center
            active=np.linalg.norm(np.maximum(0,np.maximum(lo-p,p-hi)),axis=1)<=.15
            r['centre']=np.average(p[active,0],weights=t.area_faces[active])
            r['post']=land.volume
            print('corner',rise,amt,*[round(r[i],4) for i in ['wall','width','clearance','centre','post']],flush=True)
    log(HERE/f'{n}-corner.json',out)
    gl.release();ctx.release()
if __name__=='__main__':screen(sys.argv[1])
