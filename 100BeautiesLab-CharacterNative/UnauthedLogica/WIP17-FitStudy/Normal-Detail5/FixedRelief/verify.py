"""Reuse the ServiceFit/ServiceLite/SeatStrong gates with per-model paths."""
from fixed import *
import verify_fit,sections,raw_pairs,measure
from views import compare
from outline_gpu import algorithm
def gpu_vertices(n,folder):
    srcfile=SS/'gpu_check.py'
    code=srcfile.read_text(encoding='utf8').replace('30-fit.json',n+'-fit.json').replace("'gpu.json'","'"+n+"-gpu.json'")
    scope={'__name__':'fixed_gpu'}
    exec(compile(code,str(srcfile),'exec'),scope)
    scope.update(unit=lambda f=BASE[n]:Source(n,f),HASH=sha(src(n)))
    scope['run'](folder)
def validate(n,folder,diagnostic=False):
    a=source(n);b=Source(n,folder)
    changes=read(folder/f'{n}-fit.json')
    assert changes['source']==a.r.sha and changes['sha']==b.r.sha
    gpu_vertices(n,folder)
    ctx=gpu()
    verify_fit.original=src;verify_fit.edited=lambda key:path(key,folder/'Models');verify_fit.FIT=folder
    verify_fit.verify(n,ctx)
    v=read(folder/f'{n}-verify.json')
    assert v['maxFloorDeltaMm']==0 and v['belowMinus001mm']==[0,0]
    assert all(v[f]['radius'][1]<=v[f]['radius'][0]+1.e-6 for f in ['1','205'])
    gl=ctx.compute_shader(sections.GLSL)
    wall={}
    for k in changes['changes']:
        before,after=a.mesh(k),b.mesh(k)
        if not diagnostic:assert after.is_volume and after.body_count==1
        checks=[sections.thickness(ctx,gl,m) for m in [before,after]]
        wall[k]=dict(checks=checks,closed=after.is_volume,bodies=after.body_count,volume_mm3=[before.volume,after.volume])
        if not diagnostic:assert checks[1]['minWall']>=max(1,checks[0]['minWall']-.0001),(k,checks)
    log(folder/(n+'-walls.json'),wall)
    gl.release();ctx.release()
    shots=compare(a,{'fixed':(b,changes['changes'])},[1,88],folder/(n+'-views.json'),checker=algorithm)
    if not diagnostic:assert all(r['outerPx']==0 for group in shots['variants']['fixed']['poses'].values() for r in group)
    old,now=engagement(a),engagement(b)
    for k,u in old.items():
        assert abs(u['length']-now[k]['length'])<.0001
        for w in ('bore','actual'):
            assert now[k][w]['minimum']>=u[w]['minimum']-.0001 and now[k][w]['F1']>=u[w]['F1']-.0001
    log(folder/(n+'-engagement.json'),dict(before=old,after=now))
    assert set(a.r.d)==set(b.r.d) and len(a.r.joints)==len(b.r.joints)
def contacts(n,folder,run=True,diagnostic=False):
    a=source(n);b=Source(n,folder)
    old,prev=reference(a)
    if run:
        raw=raw_pairs.capture(n,folder/'Models')
        log(folder/'Receivers'/f'{n}-raw.json',dict(sha=b.r.sha,times=raw))
        measure.survey(n,folder/'Models',folder/'After',4,end=205)
    shots=read(folder/'Receivers'/f'{n}-raw.json')
    assert shots['sha']==b.r.sha
    raw=shots['times']
    new=cl.full(read(folder/'After'/f'{n}.json'),b.r)
    assert list(a.p)==list(b.p)
    out=dict(prior=a.r.sha,sha=b.r.sha,local_samples=len(T),whole_samples=817,raw=cl.delta(old,raw),
             local=cl.delta(cl.group(old),cl.group(raw)),whole=cl.delta(prev,new,list(b.p)))
    if run:log(folder/(n+'-contacts.json'),out)
    else:assert out==read(folder/(n+'-contacts.json'))
    for key in ['raw','local','whole']:
        r=out[key];print(n,key,r['before'],r['after'],r['extra_samples'],flush=True)
        if not diagnostic:assert r['new_pairs']==r['increased']==r['extra_samples']==0
    if not diagnostic:assert out['local']['before']>out['local']['after']
    return out
def keycheck(d):
    return d['test']['strength'] and d['test']['convergence']
def select(n):
    d=read(HERE/(n+'-stress.json'))
    assert d['source']==sha(src(n)) and d['protocol']==sha(HERE/'METHOD.md')
    label='caps' if n=='30' else d.get('label','shoes')
    original=CACHE/n/label
    assert d['trial']==sha(path(n,original/'Models'))
    probes=d['probes']
    a=source(n);b=Source(n,original)
    mods={}
    for k in read(original/f'{n}-fit.json')['changes']:
        s=k[-2] if n!='30' else ('L' if ' L' in k else 'R')
        if n=='30':parts=[k,rod(s,490)]
        else:parts=[k,'Rail rail cross rod '+s+'R',rod(s,473),'Shoe hinge arm '+s+' 473','Shoe hinge riser '+s+' 473']
        if all(keycheck(probes[p]) for p in parts):mods[k]=b.mesh(k)
    print('selected',list(mods),flush=True)
    assert mods
    # Copy signed-off geometry byte-for-byte. Reuse original buffers and accessors.
    import shutil
    folder=CACHE/n/'final'
    if set(mods)==set(read(original/f'{n}-fit.json')['changes']):
        shutil.copytree(original/'Models',folder/'Models',dirs_exist_ok=True)
        shutil.copyfile(original/f'{n}-fit.json',folder/f'{n}-fit.json')
    else:
        z=File(src(n));f=File(path(n,original/'Models'))
        for node in z.nodes:
            if 'mesh' in node and node['name'] in mods:
                old,new=[obj.doc['meshes'][node['mesh']]['primitives'][0] for obj in (z,f)]
                def clone(i):
                    desc=f.doc['accessors'][i]
                    return z.put(f.get(i),desc['componentType'],'min' in desc)
                old['attributes']={k:clone(i) for k,i in new['attributes'].items()}
                old['indices']=clone(new['indices'])
        dst=path(n,folder/'Models');dst.parent.mkdir(exist_ok=True,parents=True)
        z.write(dst)
        for p in src(n).parent.glob('*.json'):
            rec=read(p)
            if 'trial' in rec:rec['trial']=sha(dst)
            save(dst.parent/p.name,rec)
        log(folder/f'{n}-fit.json',dict(source=a.r.sha,sha=sha(dst),changes=list(mods)))
    final=Source(n,folder)
    for k in mods:
        assert all(np.array_equal(b.p[k][item],final.p[k][item]) for item in ['v','f','n'])
    return folder
def promote(n):
    folder=select(n)
    validate(n,folder)
    contacts(n,folder)
    import shutil
    for p in folder.rglob('*'):
        if p.is_file():
            dest=HERE/p.relative_to(folder)
            dest.parent.mkdir(exist_ok=True,parents=True)
            if not dest.exists():shutil.copyfile(p,dest)
            assert sha(dest)==sha(p)
    print('approved',n,sha(path(n,HERE/'Models')),flush=True)
if __name__=='__main__':promote(sys.argv[1])
