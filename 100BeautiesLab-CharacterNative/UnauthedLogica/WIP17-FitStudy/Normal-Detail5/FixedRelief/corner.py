"""Discard the full-height prototype in favour of the lower lip only."""
from rim import *
from focus import localgrid,scope10,test10,check
def change(n):
    a=source(n)
    mods={shoe(s):rim(a,s,3.1,3.5,2.) for s in 'LR'}
    b,r=scan(a,mods,'rim')
    ctx=gpu();gl=ctx.compute_shader(sections.GLSL)
    for s in 'LR':
        k=shoe(s)
        r[k]=dict(gap=gap(b,rod(s,473),k).min())
        for label,m in [('baseline',a.mesh(k)),('candidate',b.mesh(k))]:
            hull=m.convex_hull
            r[k][label]=dict(width=np.ptp(hull.vertices@hull.face_normals.T,axis=0).min(),wall=walls(ctx,gl,m),
                joint_mm3=tm.boolean.intersection([m,a.mesh('Rail rail cross rod '+s+'R')]).volume,
                land_mm3=tm.boolean.intersection([m,a.mesh('Rail door post '+s)]).volume)
        print(s,r[k],flush=True)
    log(HERE/(n+'-rim.json'),r)
    for s in 'LR':
        k=shoe(s)
        assert r[k]['gap']>.15 and min(r[k]['candidate'][c] for c in ('width','wall'))>=r[k]['baseline']['wall']-.0001
    assert r['whole']['extra_samples']==0
    gl.release();ctx.release()
def finite(n):
    a=source(n);b=Source(n,CACHE/n/'rim')
    dst=HERE/(n+'-stress.json')
    d=read(dst)
    archive=HERE/'Trials'/(n+'-full-height.json')
    if 'label' not in d:
        assert d['trial']==sha(path(n,CACHE/n/'shoes/Models'))
        log(archive,d)
        d.update(label='rim',trial=b.r.sha)
        for s in 'LR':
            d['assemblies']['rail'+s]=[]
            for k in (shoe(s),'Rail rail cross rod '+s+'R'):d['probes'].pop(k)
    assert d['trial']==b.r.sha and d['source']==a.r.sha and d['protocol']==sha(HERE/'METHOD.md')
    old=read(archive)
    for s in 'LR':
        F=d['loads'][s]
        keys=[shoe(s),'Rail rail cross rod '+s+'R']
        ref='rail'+s
        rows=d['assemblies'][ref]
        for v,spacing in [(.95,.5),(.76,.36),(.55,.285),(.43,.235)]:
            if len(rows)>=2 and all(d['probes'][k]['test']['convergence'] for k in keys):break
            if any(r.get('spacing')==spacing for r in rows):continue
            row=dict(vol=v,spacing=spacing)
            for model_,tag in [(a,'baseline'),(b,'candidate')]:
                saved=[r for r in old['assemblies'][ref] if r.get('spacing')==spacing]
                if tag=='baseline' and saved:
                    row[tag]=saved[0][tag]
                else:
                    grid=localgrid([model_.mesh(k) for k in keys],s,v,spacing)
                    scope10['mesh']=lambda *args,**kwargs:grid
                    row[tag]=test10(model_,s,F,keys,v,True)
            rows.append(row)
            for k in keys:
                vals=np.array([[r[t]['data'][k]['peak_MPa'] for t in ('baseline','candidate')] for r in rows])
                result=d['probes'][k]=dict(source=ref)
                if len(vals)>=2:result['test']=check(vals)
                print(n,k,spacing,row['candidate']['nodes'],vals[-1].round(4),result.get('test',{}).get('difference_pct'),flush=True)
            log(dst,d)
if __name__=='__main__':
    n=sys.argv[1]
    change(n)
    if n=='27':finite(n)
