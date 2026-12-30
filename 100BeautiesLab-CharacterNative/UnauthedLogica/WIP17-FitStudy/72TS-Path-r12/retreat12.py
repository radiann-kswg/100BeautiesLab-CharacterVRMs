"""Hook for 72TS-BodyDock-r12. Call once after assembling all parts, before Scene.finish()."""
from pathlib import Path
import numpy as np
from hashlib import sha256

HERE=Path(__file__).resolve().parent
CORE='Transfer__Core'
T=np.minimum(np.arange(601),600-np.arange(601))
BALL={'4030':'49e076aac96a97dc388efc60d19511fff19fc8d7509f80e41f05b0fcfd43ab79',
      '4052':'9c996847e9b1d39949e060f7023f0835548d1ae4bb1cfdfdda16dab29f5de368'}


def apply(S):
    k=str(S.k)
    assert S.inputs['ball']==BALL[k], 'Check the new closed surface before rolling it.'
    assert 'retreat' not in S.inputs
    control=HERE/(k+'-roll.csv')
    route=np.loadtxt(control,skiprows=1,delimiter=',')
    assert np.array_equal(route[:,0],np.arange(266,297))
    assert abs(route[-1,1]-2*np.pi)<1.e-9 and np.all(np.diff(route[:,2])>0)
    assert np.max(abs(route[[0,-1],3]-174.7))<.001
    tracks=S.tracks
    # Keep the original handover. Only empty-seat translations are accelerated.
    for key,(a,mode) in list(tracks.items()):
        if len(a)!=601:
            assert key[0].startswith(('LowerKeeper','UpperKeeper'))
            continue
        if abs(a[246:355]-a[246]).max()<1.e-10:continue
        assert key[0]!=CORE and key[1]=='translation' and mode=='LINEAR',key
        assert np.allclose(a,a[::-1],atol=1.e-7,rtol=0)
        assert abs(a[294:307]-a[300]).max()<1.e-8
        target=a.astype(float).copy()
        mask=T>=246
        time=246+48*np.minimum((T[mask]-246)/20,1)
        target[mask]=np.column_stack([np.interp(time,np.arange(601),c) for c in a.T])
        tracks[key]=(target,mode)
    p,mp=tracks[CORE,'translation']
    r,mr=tracks[CORE,'rotation']
    assert mp==mr=='LINEAR'
    assert abs(r[300]-[0,0,0,1]).max()<1.e-6
    assert abs(p[246:355]-p[300]).max()<1.e-7 and abs(r[246:355]-r[300]).max()<1.e-7
    p,r=p.astype(float).copy(),r.astype(float).copy()
    axis=0 if k=='4030' else 1
    mask=T>=266
    angle,advance,height=route[np.minimum(T[mask]-266,30),1:].T
    p[mask,axis]+=advance*.001
    p[mask,2]+=(height-route[0,3])*.001
    r[mask]=0.
    r[mask,1-axis]=(1 if axis==0 else -1)*np.sin(angle/2)
    r[mask,3]=np.cos(angle/2)
    r[T>=296]=[0.,0.,0.,-1.]
    tracks[CORE,'translation']=(p,mp)
    tracks[CORE,'rotation']=(r,mr)
    S.inputs['retreat']=sha256(control.read_bytes()).hexdigest()
    S.inputs['retreatScript']=sha256(Path(__file__).read_bytes()).hexdigest()

