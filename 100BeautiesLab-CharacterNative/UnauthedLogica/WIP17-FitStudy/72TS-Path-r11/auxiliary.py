"""4060. Additional checks for ram, moving frame and feed against the leaf."""
import sys,json
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motion import Dock,gpu,collisions,write_once
from route import rx,FULL
from swing import prove
from measure import query
from dock_read import CORE


def retreat(d,feed):
    out={}
    for n in feed:
        if not n.endswith('_3'):continue
        p=d.relative(n)[151:301]
        gap=query(d.tri[n],np.stack([p,p],1))
        j=int(np.argmin(gap))+151
        hit=gpu.crossing({n:d.world(n,j)},{CORE:d.world(CORE,j)},np.zeros(3),np.zeros(3))
        # Test a suggested stroke in the fully open leaf's fixed coordinate frame.
        p=p.copy()
        assert abs(d.R[n]-np.eye(3)).max()<1.e-6
        p[:,1]+=30*np.minimum(1.,np.arange(len(p))/54.)
        corrected=query(d.tri[n],np.stack([p[:-1],p[1:]],1))
        out[n]=dict(closest_frame=j,distance=float(gap.min()),actual_surface=hit,
                    extra_retreat_30_min=float(corrected.min()))
        print(n,j,hit['pairs'],float(corrected.min()),flush=True)
    return out


def sweep(d,moving,obstacles,a,b):
    # Constant translation of each rigid assembly. Require all intermediate
    # keys to lie on the same segments before accepting the swept result.
    shift={n:d.p[n][b]-d.p[n][a] for n in moving}
    for n in moving+obstacles:
        assert abs(d.R[n][a:b+1]-d.R[n][a]).max()<1.e-6
        p=d.p[n][a:b+1]-d.p[n][a]
        v=shift.get(n,np.zeros(3))
        s=np.clip(p@v/max(1.e-9,v@v),0,1)
        assert abs(p-v*s[:,None]).max()<.001
    return gpu.crossing({n:d.world(n,a) for n in moving},{n:d.world(n,a) for n in obstacles},
                        np.zeros(3),shift)


def validate(d):
    h=[n for n in d.tri if n.startswith(('4060_','Pocket'))]
    ram=[n for n in d.tri if n.startswith('Ram__')]
    feed=[n for n in d.tri if n.startswith('Feed__')]
    leaf=[n for n in d.tri if n=='Ramp__Leaf' or n.startswith('Witness__')]
    slide=['Ramp__Slide']
    pivot=d.p[leaf[0]][22]
    assert abs(pivot-[0,273,219]).max()<.001
    assert abs(d.R[leaf[0]][83]-rx(-FULL)).max()<1.e-6
    assert feed and ram and h
    result={}
    if d.sha.startswith('9a9ddc1d'):
        result.update(hypothesis(d,feed,ram,slide,h))
    elif not d.sha.startswith('5aa9f33c'):
        result['withdraw']=sweep(d,feed,h+leaf+slide+['Dock__Frame'],151,205)
    return inspect(d,result,feed,h,ram,slide,leaf,pivot)


def hypothesis(d,feed,ram,slide,h):
    result={'retreat':retreat(d,feed)}
    # Lateral trial. Translate separate parts only, no changes to the GLB.
    import copy
    trial=copy.copy(d)
    trial.p=dict(d.p)
    trial.tri=dict(d.tri)
    for n in ram:
        trial.p[n]=d.p[n]-[np.sign(d.p[n][0,0])*51,0,0]
    for n in slide+['Dock__Frame']:
        t=d.tri[n].copy()
        t[:,:,0]-=np.sign(t[:,:,0])*51
        trial.tri[n]=t
    result['inward_51']=collisions(trial,ram+slide+['Dock__Frame'],h)
    print('inward',list(result['inward_51']['pairs']),flush=True)
    result['ram_to_core_51_min']=min(float(query(trial.tri[n],
        np.repeat(trial.relative(n)[:301,None,:],2,axis=1)).min()) for n in ram+slide+['Dock__Frame'])
    print('inward core',result['ram_to_core_51_min'],flush=True)
    return result


def inspect(d,result,feed,h,ram,slide,leaf,pivot):
    for key,m,obs,a,b in [
        ('feed',feed,h+leaf+slide+['Dock__Frame'],84,151),
        ('slide',leaf+slide+ram,h,0,22)]:
        result[key]=sweep(d,m,obs,a,b)
        print(key,result[key]['pairs'],[(q['part'],q['obstacle'],round(q['first'],4))
                                         for q in result[key]['events']],flush=True)
    for key,m,obs in [('ram',ram,h),('mount',['Dock__Frame'],h)]:
        result[key]=collisions(d,m,obs)
        print(key,list(result[key]['pairs']),flush=True)
    # Only include parts co-rotating with the leaf. Indicator flags may rotate separately.
    n=leaf[0]
    result['swing']=prove({n:d.tri[n]},{k:d.world(k,0) for k in h},pivot)
    print('swing',min(result['swing']['capped_axis_bounds'].values()),flush=True)
    return result


if __name__=='__main__':
    assert '5060 Ti' in gpu.dev
    root=sys.argv[sys.argv.index('--')+1]
    d=Dock(Path(root)/'4060'/'dock.glb')
    result=dict(sha=d.sha,device=gpu.dev,tests=validate(d))
    write_once('4060-'+d.sha[:8]+'-aux.json',(json.dumps(result,indent=2,allow_nan=False)+'\n').encode())
