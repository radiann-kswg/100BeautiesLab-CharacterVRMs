"""Kinematic suggestions only. Fixed end faces, same min/max length and closed/standing poses."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from anchors import W,read,np,norm,json
def unit(x):
    return x/np.maximum(norm(x)[...,None],1e-12)
def steps(v):
    return np.degrees(np.arccos(np.clip(np.sum(unit(v[1:])*unit(v[:-1]),-1),-1,1)))
def solve(row):
    raw=np.array(row['points'])
    roots=raw[:,[0,2]]
    v=raw[:,1,None]-roots
    t=steps(v)
    i,j=np.unravel_index(t.argmax(),t.shape)
    i=int(i)+1
    j=int(j)
    if t.max()<14:return None
    begin=max(0,i-5)
    end=min(102,i+6)
    lengths=norm(v)
    mn,mx=lengths.min(0),lengths.max(0)
    xy=roots[begin:end+1]
    old=raw[begin:end+1,1]
    elbow=np.broadcast_to(old,(8,len(xy),3)).copy()
    # Fit the two ideal direction changes, favouring the shorter link.
    weights=np.array([.1,.25,.5,.75,.9,.25,.5,.75])[:,None,None]
    preserve=np.array([0,0,0,0,0,.8,.8,.8])[:,None,None]
    best=t.max()
    result=None
    for loop in range(1,22):
        delta=elbow[:,:,None]-xy
        radii=norm(delta)
        near=(radii[:,:-2]+radii[:,2:])*.5
        target=preserve*radii[:,1:-1]+(1-preserve)*near
        u=unit(delta)
        preferred=xy[1:-1]+unit(u[:,:-2]+u[:,2:])*target[...,None]
        goal=weights*preferred[:,:,j]+(1-weights)*preferred[:,:,1-j]
        shift=goal-old[1:-1]
        goal=old[1:-1]+shift*np.minimum(1,10./np.maximum(norm(shift),1.e-8))[...,None]
        for _ in range(5):
            for m in [1-j,j]:
                origin=xy[1:-1,m]
                r=goal-origin
                goal=origin+unit(r)*np.clip(norm(r),mn[m],mx[m])[...,None]
        elbow[:,1:-1]=goal
        delta=elbow[:,:,None]-xy
        valid=((norm(delta)>=mn-1e-6)&(norm(delta)<=mx+1e-6)).all((1,2))
        valid&=(np.sum(unit(delta[:,:,0])*unit(delta[:,:,1]),-1)<.705).all(1)
        valid&=(elbow[:,:,2]>row['radius']+.5).all(1)
        for option in np.flatnonzero(valid):
            diff=v.copy()
            diff[begin:end+1]=delta[option]
            peak=steps(diff).max()
            if peak<best-.001:
                result=dict(link=j,peak_to=i,prior_deg=t.max(),trial_deg=peak,
                     start=begin,end=end,iterations=loop,option=int(option),
                     shift_mm=norm(elbow[option]-old).max(),elbows=elbow[option].tolist())
                best=peak
    return result
if __name__=='__main__':
    output={}
    for k in ('4030','4052'):
        rows=read(W/'72TS-ArmorCore-r12'/k/'mounts.json')
        output[k]={}
        for row in rows:
            if len(row['points'][0])!=3: continue
            result=solve(row)
            if result:output[k][row['plate']]=result
    print(json.dumps(output,indent=2))
