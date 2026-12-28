"""Build only in the scratch tree, then re-read and test the exact VRM before promotion."""
from lite import *
import contacts_lite as collision
from screen import final_stress
from adjust import doorname,variant,replace,gaps
import verify_fit,outside,sections,moderngl
def root(n):return WORK/'qualified'/n

def build(n,names,depth=None):
    folder=root(n)
    dst=write(n,names,folder)
    if depth is not None:
        assert n=='30' and doorname('R') in names
        a=Source(n,DRIVE);f=File(dst)
        replace(f,a,doorname('R'),variant(a,depth))
        f.write(dst)
        rec=read(folder/'30-fit.json')
        rec.update(sha=sha(dst),upperRightZ=depth)
        log(folder/'30-fit.json',rec)
        for p in dst.parent.glob('*.json'):
            data=read(p)
            if 'trial' in data:
                data['trial']=rec['sha'];save(p,data)
    return dst

def outline(n,folder):
    ctx=moderngl.create_standalone_context(require=430)
    for mod in [verify_fit,outside]:
        mod.original=drive;mod.edited=lambda n:target(n,folder);mod.FIT=folder
    verify_fit.verify(n,ctx)
    outside.compare_views(n,ctx)
    v=read(folder/f'{n}-verify.json')
    assert v['maxFloorDeltaMm']<=.0001 and v['belowMinus001mm']==[0,0]
    assert max(v[k]['radius'][1] for k in ('1','205'))<=175
    assert max(v[k]['maxSupportDeltaMm'] for k in ('1','88','118','205'))<=.001
    views=read(folder/f'{n}-views.json')['views']
    assert max(view['filledOutline'] for f in views.values() for view in f.values())==0
    gl=ctx.compute_shader(sections.GLSL)
    a=Source(n,DRIVE);b=Source(n,folder)
    walls={}
    for k in v['changed']:
        old,new=[sections.thickness(ctx,gl,u.mesh(k)) for u in [a,b]]
        assert new['minWall']>=old['minWall']-.0001
        walls[k]=dict(before=old,after=new)
    log(folder/f'{n}-walls.json',walls)
    gl.release();ctx.release()

def qualify(n,names,depth=None):
    folder=root(n)
    build(n,names,depth)
    assert collision.compare(n,folder,True)['pass']
    outline(n,folder)
    r,e,f=final_stress(n,folder)
    log(folder/f'{n}-stress.json',dict(changes=names,part_stress=r,engagement=e,loads=f))
    assert max(row['ratio'] for row in r)<=1.05
    print('verified',n,names,flush=True)
if __name__=='__main__':
    for n in sys.argv[1:] or ['11','27','280']:
        assert n!='30'
        screen=read(WORK/f'screen-{n}.json')
        log(OUT/'Trials'/f'{n}-screen.json',screen)
        attempt=read(OUT/'Trials'/f'{n}-first.json')
        assert attempt['tried']==screen['candidates']
        if attempt['pass']:qualify(n,screen['candidates'])
        else:print('unchanged',n)
