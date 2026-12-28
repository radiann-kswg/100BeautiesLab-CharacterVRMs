"""Subtract fixed sweeps and check closed webs. The approved final shoes use an intact inner seat."""
from targets import *
def shoe(s):return 'Shoe rail shoe '+s+'R'
def cutshoe(a,s,trim):
    m=a.mesh(shoe(s)).copy()
    sign=1 if s=='L' else -1
    center=m.bounds[:,0].mean()
    # Preserve the entire inner half (including the crossbar seat).
    dist=np.maximum((m.vertices[:,0]-center)*sign,0)
    m.vertices[:,0]-=sign*trim*(dist/dist.max())**2
    assert m.is_volume and m.body_count==1
    return m
def sweep(a,key,h):
    r=a.relative(key,h)
    bar=a.mesh(key)
    v=bar.vertices@r[:,:3,:3].transpose(0,2,1)+r[:,None,:3,3]
    target=a.mesh(h)
    near=((v.max(1)>=target.bounds[0]-.4)&(v.min(1)<=target.bounds[1]+.4)).all(1)
    assert near.any()
    p=v[near]
    tool=tm.convex.convex_hull(p.reshape(-1,3).round(3))
    q=tm.boolean.difference([target,tool])
    return q,tool
def evaluate(n):
    a=source(n)
    raw,full=reference(a)
    ctx=gpu();gl=ctx.compute_shader(sections.GLSL)
    record=dict(source=a.r.sha,base_local=len(cl.group(raw)),base_whole=len(full),engagement=engagement(a),trials={})
    for pair,times in raw.items():
        k,h=pair.split(' / ')
        if not (k.startswith('Shoe hinge arm') and h.startswith(('Armour core frame','Rail door post')) or 'vent strap' in h):continue
        m=a.mesh(h)
        q,tool=sweep(a,k,h)
        result=dict(before=len(times),initialWall=walls(ctx,gl,m),original_parts=m.body_count,
                   swept_bounds=tool.bounds.tolist(),remaining_bodies=q.body_count,volume_mm3=[m.volume,q.volume],
                   remaining_closed=q.is_volume)
        print(n,pair,m.body_count,q.body_count,flush=True)
        record['trials'][pair]=result
    if n!='11':
        record['other']={}
        for key in raw:
            k,h=key.split(' / ')
            if k.startswith('Rail door rod ') and h.startswith(('Armour','V2_vents')):
                m=a.mesh(h)
                record['other'][h]=dict(closed=m.is_volume,bodies=m.body_count,wall=walls(ctx,gl,m))
        variants={}
        for s in 'LR':
            k=shoe(s)
            old=a.mesh(k)
            other=a.mesh('Rail rail cross rod '+s+'R')
            for trim in (3.15,3.4,3.65,3.85):
                m=cutshoe(a,s,trim)
                d=gap(a,rod(s,473),k,q=m)
                vals=dict(wall=[walls(ctx,gl,x) for x in (old,m)],hits=int((d<=0).sum()),gap_mm=d.min(),
                         crossbar_joint_mm3=[tm.boolean.intersection([x,other]).volume for x in (old,m)])
                record['trials'].setdefault(k,{})[str(trim)]=vals
                print(n,s,trim,vals,flush=True)
                if k not in variants and vals['wall'][1]>=vals['wall'][0]-.0001 and d.min()>=.15:
                    variants[k]=m
                    record.setdefault('selected',{})[k]=trim
    log(HERE/(n+'-routes.json'),record)
    gl.release();ctx.release()
    if n!='11' and variants:
        b,r=scan(a,variants,'shoes')
        log(HERE/(n+'-shoes.json'),r)
if __name__=='__main__':evaluate(sys.argv[1])
