"""Audit the companion surface of 30's metal cheeks independently."""
from targets import *
from views import compare
from outline_gpu import algorithm
def test():
    a=source('30')
    raw,_=reference(a)
    ctx=gpu();gl=ctx.compute_shader(sections.GLSL)
    records={};cases={}
    for s in 'LR':
        k=next(p.split(' / ')[1] for p in raw if ' / Cheek '+s+' |' in p)
        m=a.mesh(k)
        w=walls(ctx,gl,m)
        r=records[k]=dict(volume=m.is_volume,wall=w,bodies=m.body_count)
        if m.is_volume and w>=1:
            q=passage(a,k,rod(s,490))
            r.update(cut_bodies=q.body_count,cut_wall=walls(ctx,gl,q),closed=q.is_volume)
            if q.is_volume and q.body_count==1:
                b=build(a,{k:q},CACHE/'30'/('skin'+s))
                cases[s]=(b,[k])
    print(records,flush=True)
    log(HERE/'30-skin.json',records)
    gl.release();ctx.release()
    if cases:compare(a,cases,[1,88],HERE/'30-skin-views.json',checker=algorithm)
if __name__=='__main__':test()
