"""Read back every original motion and the two new bearing tracks."""
import os
import sys
for name in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[name]='1'
if os.name=='nt':
    import ctypes as ct
    api=ct.WinDLL('kernel32',use_last_error=True)
    h=ct.c_void_p(-1)
    mask=ct.c_size_t()
    system=ct.c_size_t()
    if not api.GetProcessAffinityMask(h,ct.byref(mask),ct.byref(system)):
        raise ct.WinError(ct.get_last_error())
    first=mask.value & -mask.value
    rest=mask.value ^ first
    limited=first | (rest & -rest)
    if not api.SetProcessAffinityMask(h,ct.c_size_t(limited)):
        raise ct.WinError(ct.get_last_error())
    if not api.SetPriorityClass(h,0x4000):
        raise ct.WinError(ct.get_last_error())
from build30 import *
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'ServiceFit'))
from verify_fit import sample, xyz, ConvexHull
p=V.Rig(V.path('30',ROOT.parent/'Bridge30/Models')); path=V.path('30',ROOT/'Models'); r=V.Rig(path)
assert p.d['materials']==r.d['materials'] and 'VRMC_vrm' in r.d['extensions']
assert len(r.d['animations'])==len(p.d['animations'])==5
clips={}
for c,b in zip(r.d['animations'],p.d['animations']):
    assert c['name']==b['name'] and c['channels'][:-2]==b['channels']
    for j in b['channels']:
        for key in ['input','output']:
            idx=b['samplers'][j['sampler']][key]
            a0=p.acc(idx);a1=r.acc(c['samplers'][j['sampler']][key])
            if j['target']['node'] in (r.parts[372]['bone'],r.parts[373]['bone']) and key=='output' and c['name']=='CoreDeploy':
                assert np.allclose(a1,a1[::-1]) and np.array_equal(a0[:21],a1[:21])
                assert abs(np.linalg.norm(a1-a0,axis=1).max()-.0002)<1e-7
            else:assert np.array_equal(a0,a1)
    for j in c['channels'][-2:]:
        v=r.acc(c['samplers'][j['sampler']]['output'])
        assert np.all(np.isfinite(v))
        if c['name']=='CoreDeploy':
            assert len(v)==205 and np.allclose(v,v[::-1]) and np.allclose(v[87:118],v[87]) and not v[0].any()
        else:assert np.allclose(v,v[0])
    clips[c['name']]=len(c['channels'])
T=np.linspace(1,205,817)
sk=r.skin(r.interpolate(T))
out=dict(sha=r.sha,prior=p.sha,clips=clips,mesh=len(r.parts),joints=len(r.joints),minimumY=float(r.floor(sk).min()))
for side in 'LR':
    rod,sleeve=[next(k for k in r.parts if k['name']==s+side+' 490') for s in ['Rail door rod ','Shoe rod sleeve ']]
    a=sk[rod['bone']];b=sk[sleeve['bone']];rel=b[0]@np.linalg.inv(b)@a
    q=rod['v']*1000@rel[:,:3,:3].transpose(0,2,1)+rel[:,None,:3,3]-V.C
    z=base(sleeve,sk)[:,2]
    out[side+'AxialOverlapMm']=float((np.minimum(q[:,:,2].max(1),z.max())-np.maximum(q[:,:,2].min(1),z.min())).min())

ctx=None if '--cpu' in sys.argv else moderngl.create_standalone_context(require=430)
out['support']=ctx.info['GL_RENDERER'] if ctx else 'CPU double precision'
t=np.arange(120000)+.5;y=1-2*t/len(t);a=t*2.39996322972865;rad=np.sqrt(1-y*y)
d=np.c_[rad*np.cos(a),y,rad*np.sin(a)]
def height(v):
    H=v[ConvexHull(v).vertices]
    if ctx:
        return 4*sample(ctx,H/4,d)[0]
    return np.concatenate([(a@H.T).max(1) for a in np.array_split(d,120)])
for F in [1,88,118,205]:
    x,z=[np.vstack(list(xyz(m,F).values())) for m in (p,r)]
    delta=height(x)-height(z)
    out[str(F)]=dict(maxSupportDeltaMm=float(abs(delta).max()),changedAbove001mm=int((abs(delta)>.001).sum()),radius=float(np.linalg.norm(z,axis=1).max()))

if ctx:
    ctx.release()
    assert read(ROOT/'After/30.json')['sha']==r.sha
    assert all(out[str(t)]['maxSupportDeltaMm']<=.001 for t in (1,88,118,205))
    print(out['support'], [out[str(t)]['maxSupportDeltaMm'] for t in (1,88,118,205)])
    save(ROOT/'support-gpu.json',out)
    sys.exit()
print(out)
save(ROOT/'check.json',out)
