"""Independent check of the requested 30 reverse profiles with the Relay30 F1 vertices."""
from pathlib import Path
import sys, csv, json, hashlib
here=Path(__file__).resolve().parent
models=here.parent.parent
sys.path.insert(0,str(models/'Contact5'))
import supports as s
import numpy as np

def compare(name,ctx):
    folder=Path('.cache/relay30')/name
    assert 'ServiceDrive complete' in (folder/'test.log').read_text(errors='replace')
    rows=list(csv.DictReader((folder/'trials.csv').open()))
    frames=np.fromfile(folder/'poses.bin','<f4').reshape(-1,9)
    assert (folder/'hulls.json').read_bytes()==(models/'ServiceDrive/Calibrate/hulls.json').read_bytes()
    assert len(rows)==(dict(Launch=324,Main=216,Extra=216,Blind=216,Replay=288)[name]) and np.isfinite(frames).all()
    hs=[h for h in s.read(folder/'hulls.json')['hulls'] if h['id'].startswith('30_')]
    rig=s.V.Rig(s.V.path('30',here.parent/'Models'))
    sk=rig.skin({k:v[:1] for k,v in rig.raw.items()})
    pos=np.vstack([p['v']@sk[p['bone']][0,:3,:3].T*1000+sk[p['bone']][0,:3,3] for p in rig.parts])-s.V.C
    assert len({h['phi'] for h in hs})==1
    points=pos[s.ConvexHull(pos).vertices]@s.basis(hs[0]['phi']).T
    floor=frames[:,0]*1000
    for i in range(0,len(frames),45000):
        section=slice(i,i+45000)
        axis=-s.R.from_quat(frames[section,1:5]).as_matrix()[:,1,:]
        if ctx is not None:
            floor[section]-=s.sample(ctx,points,axis)[0]
        else:
            floor[section]-=np.concatenate([(part@points.T).max(1) for part in np.array_split(axis,50)])
    values={};start=0
    for r in rows:
        hz=int(r['hz']);end=start+8*hz+1
        t=frames[start:end]
        p=t[:,5:7]*1000
        assert abs(float(r['maxZ'])*1000-abs(p[:,1]).max())<.002
        key=(r['id'],round(float(r['friction']),3),hz)
        value=dict(reach=float(-p[5*hz,0]),side=float(abs(p[:,1]).max()),speed=float(np.linalg.norm(t[-hz:,7:9],axis=1).max()*1000),
                   error=float(np.linalg.norm(p[-1]+[1040,0])),over=max(0.,float(abs(p[:5*hz+1,0]).max())-1040),
                   drift=float(np.linalg.norm(p[5*hz:]-p[5*hz],axis=1).max()),below=float(-floor[start:end].min()))
        assert key not in values.setdefault(r['profile'],{})
        values[r['profile']][key]=value;start=end
    assert start==len(frames)
    ref=values['1100000002']
    (here/name).mkdir(exist_ok=True)
    with (here/name/'paired.csv').open('w',newline='') as h:
        w=csv.writer(h); w.writerow(['profile','shape','mu','hz',*next(iter(ref.values()))])
        for code,V in values.items():
            for k,m in V.items():w.writerow([code,*k,*m.values()])
    metrics={}
    for code,V in values.items():
        assert V.keys()==ref.keys() and len(V)*len(values)==len(rows)
        v=lambda k:np.array([t[k] for t in V.values()])
        metrics[code]=dict(n=len(V),reach=int((v('reach')>=500).sum()),short=min(v('reach')),side=max(v('side')),mean=v('error').mean(),
                           over=max(v('over')),slow=int((v('speed')<=30).sum()),speed=max(v('speed')),drift=max(v('drift')),below=max(v('below')),
                           stallKeys=[k for k in V if V[k]['reach']<500],meanSide=v('side').mean(),peakError=max(v('error')),meanDrift=v('drift').mean(),reverseMax=max(float(r['reverse'])*1000 for r in rows if r['profile']==code),sideWorse=sum(V[k]['side']>ref[k]['side']+.001 for k in ref),worstKey=max(V,key=lambda k:V[k]['side']))
    out=dict(device=ctx.info['GL_RENDERER'] if ctx else 'CPU NumPy',sha=rig.sha,poses=len(frames),trials=len(rows),metrics=metrics)
    dest=here/name;dest.mkdir(exist_ok=True,parents=True)
    (dest/'stats.json').write_text(json.dumps(out,indent=2)+'\n')
    print(name,len(frames))
    for k,m in metrics.items():print(k,*(round(m[x],2) for x in ['reach','short','side','mean','over','slow','speed','drift','below']))
if __name__=='__main__':
    ctx=None if '--cpu' in sys.argv else s.moderngl.create_standalone_context(require=430)
    for name in sys.argv[1:]:
        if name!='--cpu':compare(name,ctx)
    if ctx:ctx.release()
