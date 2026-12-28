"""Refine near the two re-entrant joints. Keep the predeclared cutoffs."""
from quadratic import *
def localgrid(members,s,v,spacing):
    # A local lattice around the transition from shaft to seat, on the loaded
    # side and the free side. Clip seeds to the interior of the original seat.
    base,bar=members
    x0=abs(base.bounds[:,0]).min()
    y,z=bar.bounds.mean(0)[1:]
    sign=1 if s=='L' else -1
    pts=[]
    for j in [-1,1]:
        a=np.arange(.12,1.32,spacing)
        b=np.arange(-1.2,.7,spacing) if j==-1 else np.arange(-1.2,.09,spacing)
        c=np.arange(-1.8,1.81,spacing)
        block=np.stack(np.meshgrid(a,b,c),-1).reshape(-1,3)
        block[:,0]=(block[:,0]+x0)*sign
        block[:,1]=y+j*(block[:,1]+bar.extents[1]/2+1.5)
        block[:,2]+=z
        pts.append(block)
    q=np.vstack(pts)
    seed=q[inside(base,q)]
    return mesh(members,v,seed,ratio=1.85,limit=28000)
def run_focus(n):
    root=CACHE/n/'shoes'
    a,b=source(n),Source(n,root)
    dst,d=start(n,root)
    assert d['method'].startswith('T10')
    for s in 'LR':
        F=d['loads'][s]
        keys=[shoe(s),'Rail rail cross rod '+s+'R']
        ref='rail'+s
        rows=d['assemblies'][ref]
        for v,spacing in [(.95,.5),(.76,.36),(.55,.285),(.43,.235)]:
            if len([r for r in rows if 'spacing' in r])>=2 and all(d['probes'][k]['test']['convergence'] for k in keys):break
            if any(r.get('spacing')==spacing for r in rows):continue
            row=dict(vol=v,spacing=spacing)
            for model_,tag in [(a,'baseline'),(b,'candidate')]:
                grid=localgrid([model_.mesh(k) for k in keys],s,v,spacing)
                scope10['mesh']=lambda *args,**kwargs:grid
                row[tag]=test10(model_,s,F,keys,v,True)
            rows.append(row)
            for k in keys:
                vals=np.array([[r[t]['data'][k]['peak_MPa'] for t in ('baseline','candidate')] for r in rows])
                result=d['probes'][k]=dict(source=ref,test=check(vals))
                print(n,k,spacing,row['baseline']['nodes'],vals[-1].round(4),result['test']['difference_pct'],flush=True)
            log(dst,d)
if __name__=='__main__':run_focus(sys.argv[1])
