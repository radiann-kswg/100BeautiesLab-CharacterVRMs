"""Evaluate fixed alternatives in the coordinate system of each struck part."""
from fixed import *
import sections
def walls(ctx,gl,m):
    if not m.is_volume:return None
    return sections.thickness(ctx,gl,m)['minWall']
def scan(a,mods,label,full=True):
    n=a.n
    folder=CACHE/n/label
    b=build(a,mods,folder)
    raw,whole=reference(a)
    out=dict(source=a.r.sha,trial=b.r.sha,changes=list(mods),engagement=engagement(b))
    if full:
        new=cl.partial(b.r,mods,whole)
        q=cl.delta(whole,new,list(a.p))
        out['whole']=q
        print(label,'whole',q['before'],q['after'],q['extra_samples'],[(k,len(d['extra'])) for k,d in q['changes'].items() if d['extra']][:4],flush=True)
    return b,out
def rad(ctx,m):
    # Actual vertex radius at F1, also a lower bound on the complete model radius.
    from gpu_check import shader
    prog=ctx.compute_shader(shader)
    v=np.c_[m.vertices,np.zeros(len(m.vertices))].astype('f4')
    bufs=[ctx.buffer(v.tobytes()),ctx.buffer(np.eye(4,dtype='f4')[:3].tobytes()),ctx.buffer(reserve=v.nbytes)]
    for i,buf in enumerate(bufs):buf.bind_to_storage_buffer(i)
    prog['count'].value=len(v);prog['centre'].value=(0.,0.,0.)
    prog.run((len(v)+127)//128);ctx.memory_barrier()
    hi=float(np.frombuffer(bufs[-1].read(),dtype='f4').reshape(-1,4)[:,3].max())
    for x in bufs:x.release()
    prog.release()
    return hi
def cradle():
    a=source('30')
    raw,full=reference(a)
    results=dict(source=a.r.sha,baseline=engagement(a),cases={})
    ctx=gpu()
    for name,dr,ds,dd in [('bracket',0,4.05,3.35),('paired',1.20,1.20,1.20),('back',16.77,16.77,16.77)]:
        mods={}
        for s in 'LR':
            for k,v in [('Rail door rod ',dr),('Shoe rod sleeve ',ds),('Shoe door sleeve ',dd)]:
                part=k+s+' 490'
                if v:mods[part]=a.mesh(part).copy().apply_translation([0,0,-v])
        b,r=scan(a,mods,name)
        r['shift_mm']=[dr,ds,dd]
        r['upper_rod_radius_mm']={s:rad(ctx,b.mesh(rod(s,490))) for s in 'LR'}
        r['prior_pairs']={}
        for key,t in raw.items():
            i,j=key.split(' / ')
            if i.endswith('490'):r['prior_pairs'][key]=[len(t),int((gap(b,i,j)<=0).sum())]
        results['cases'][name]=r
        print(name,r['upper_rod_radius_mm'],r['prior_pairs'],flush=True)
        log(HERE/'30-placement.json',results)
    ctx.release()

def passage(a,k,r,tools=False):
    # Subtract a conservative envelope of all swept bar poses near the part.
    # Use a convex hull by short time interval to avoid a single oversized hull.
    from scipy.spatial import ConvexHull
    u=a.mesh(k); bar=a.mesh(r)
    mats=a.relative(r,k)[:len(T)//2+1]
    v=bar.vertices@mats[:,:3,:3].transpose(0,2,1)+mats[:,None,:3,3]
    active=((v.max(1)>=u.bounds[0]-.5)&(v.min(1)<=u.bounds[1]+.5)).all(1)
    v=v[active]
    # Offset the faceted rod radially and axially by 0.28 mm.
    off=bar.vertices-bar.bounds.mean(0)
    off[:,:2]*=.28/2.8;off[:,2]=np.sign(off[:,2])*.28
    v+=off@mats[active,:3,:3].transpose(0,2,1)
    cutters=[]
    for i in range(0,len(v),20):
        p=v[i:i+21].reshape(-1,3)
        q=tm.convex.convex_hull(np.unique(p.round(4),axis=0))
        if not q.is_volume:
            q=tm.convex.convex_hull(np.unique(p.round(2),axis=0))
        assert q.is_volume
        cutters.append(q)
    if tools:return tm.boolean.union(cutters)
    return tm.boolean.difference([u,*cutters])
def captrial():
    a=source('30')
    ctx=gpu();gl=ctx.compute_shader(sections.GLSL)
    results={}
    mods={}
    for s,cap in [('L','Armour L facet cap G035'),('R','Armour R facet cap G020')]:
        for k in [cap,'Armour octagon helmet A Cheek '+s]:
            q=passage(a,k,rod(s,490));m=a.mesh(k)
            results[k]=dict(volume_mm3=[m.volume,q.volume],closed=q.is_volume,bodies=q.body_count,
                wall_mm=[walls(ctx,gl,x) for x in (m,q)],hits=int((gap(a,rod(s,490),k,q=q)<=0).sum()))
            print(k,results[k],flush=True)
            log(HERE/'30-cut.json',results)
            if q.is_volume:mods[k]=q
    gl.release();ctx.release()
    b,r=scan(a,mods,'caps')
    log(HERE/'30-caps.json',r)
    from views import compare
    from outline_gpu import algorithm
    compare(a,{k:(b,[k]) for k in mods},[1,88],HERE/'30-screen.json',checker=algorithm)
if __name__=='__main__':
    if 'cuts' not in sys.argv:cradle()
    captrial()
