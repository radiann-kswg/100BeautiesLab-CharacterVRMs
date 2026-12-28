"""Count element intersections on the existing physical minimum-wall witness segments."""
from analysis import *
from run import cases

def layers(x,t,line):
    a,b=np.asarray(line)
    mask=((x[t].min(1)<=np.maximum(a,b)+1e-8)&(x[t].max(1)>=np.minimum(a,b)-1e-8)).all(1)
    V=x[t[mask]]
    if not len(V):return 0,0.,0.
    inv=np.linalg.inv(V[:,1:]-V[:,:1])
    z=(np.array([a,b])[None]-V[:,:1])@inv
    z=np.concatenate([1-z.sum(2,keepdims=True),z],axis=2)
    # Clip the witness segment in barycentric coordinates.
    d=z[:,1]-z[:,0]
    cut=-z[:,0]/np.where(abs(d)>1.e-11,d,1)
    lo=np.maximum(0.,np.where(d>1.e-11,cut,-1).max(1))
    hi=np.minimum(1.,np.where(d< -1.e-11,cut,2).min(1))
    ok=(hi-lo>1.e-7)&~np.any((abs(d)<=1.e-11)&(z[:,0]<-1.e-9),1)
    spans=sorted(zip(lo[ok],hi[ok]))
    # Only count disjoint intervals, without duplicate tetra on a shared face.
    end=total=maxspan=0.;count=0
    for p,q in spans:
        if q<=end+1e-7:continue
        count+=1;total+=q-max(end,p);end=q;maxspan=max(maxspan,q-p)
    return count,total,maxspan

def meshes(a,s,g):
    if g=='column':
        with np.load(CACHE/f'{a.tag()}-{s}.npz') as f:yield group_a(a,s),f['x'],f['t']
    elif g in ['shell','shoe']:
        keys=[a.shell(s)] if g=='shell' else ['Shoe rail shoe '+s+'R','Rail rail cross rod '+s+'R']
        x,t,*_=get_mesh(a,s,g,keys,True,18. if g=='shell' else .12)
        yield keys,x,t
    else:
        tag=s+' '+g
        r='Rail door rod '+tag
        sock='Shoe rod sleeve '+tag
        keys=[r] if a.n=='30' else [r,'Shoe hinge arm '+tag,'Shoe hinge riser '+tag]
        if a.n=='30':
            with (HERE/'bearings.csv').open(encoding='utf-8-sig') as f:
                b=next(r for r in csv.DictReader(f) if r['unit']==a.n and r['edition']==a.ed and r['side']==s and r['level']==g)
            i=np.searchsorted(T,float(b['minF']))
            bar=a.mesh(r).copy().apply_translation([0,0,a.relative(r,sock)[i,2,3]])
            x,t,_=mesh([bar],.094)
        else:x,t,*_=get_mesh(a,s,g,keys,True,.12)
        yield keys,x,t
        keys=[sock,'Shoe door sleeve '+tag]
        x,t,*_=get_mesh(a,s,g,keys,True,.155)
        yield keys,x,t

def check(a):
    rows=[]
    for s in 'LR':
        for g in cases(a.n):
            st=read(CACHE/f'{a.tag()}-{s}-{g}.json')
            for keys,x,t in meshes(a,s,g):
                for k in keys:
                    match=next(r for r in st if r['part']==k and r['mesh']=='fine')
                    assert len(t)==match['tetra'] and len(x)==match['n_nodes'],(k,len(t),match['tetra'])
                    if k not in a.sections:continue
                    z=a.sections[k]['after' if a.ed=='ServiceFit' else 'before']
                    count,cover,span=layers(x,t,z['witness'])
                    rows.append(dict(**a.label,part=k,changed=k in a.changed,wall_mm=z['minWall'],
                                     segments=count,covered_fraction=cover,longest_fraction=span,
                                     witness_four=cover>.98 and count>=4))
    assert {r['part'] for r in rows}==set(a.sections)
    return rows
if __name__=='__main__':
    rows=[]
    for n in UNITS:
        for ed in ['ServiceFit','ServiceDrive']:
            a=Unit(n,ed)
            dest=CACHE/(a.tag()+'-layers.json')
            if '--resume' not in sys.argv or not dest.exists():save(dest,check(a))
            vals=read(dest); rows+=vals
            print(a.tag(),len(vals),sum(r['witness_four'] for r in vals),flush=True)
    table(HERE/'resolution.csv',rows)
