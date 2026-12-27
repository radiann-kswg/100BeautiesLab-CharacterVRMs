"""Recheck both sets of protected surfaces after the Unity clips have been embedded."""
from guards import *
import importlib.util
spec=importlib.util.spec_from_file_location('previous_audit',PAD/'audit.py')
audit=importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)
from surfaces import gpu,moderngl
if __name__=='__main__':
    ctx=moderngl.create_standalone_context(require=430)
    audit.OUT=OUT
    audit.BASE=PAD
    audit.RUN=RUN
    a=np.arange(90000)+.5
    y=1-2*a/len(a)
    rho=np.sqrt(1-y*y)
    phi=a*2.39996322972865
    dirs=np.c_[rho*np.cos(phi),y,rho*np.sin(phi)]
    np.random.default_rng(73).shuffle(dirs)
    models={}
    for n in ['11','273','280','27','30']:
        models[n]=audit.compute(n,ctx,dirs)
        if n in ('27','30'):continue
        assert read(OUT/(n+'-pairs.json'))['sha']==read(OUT/'bake.json')[n]['source']
        v=gpu(n,ctx,V.Rig(V.path(n,PAD/'Models')),V.Rig(V.path(n,OUT/'Models')))
        assert v==read(OUT/(n+'-gpu.json'))
    save(OUT/'support-check.json',dict(device=ctx.info['GL_RENDERER'],models=models))
    ctx.release()
