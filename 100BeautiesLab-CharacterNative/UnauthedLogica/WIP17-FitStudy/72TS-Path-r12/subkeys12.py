"""Supplement only the Translation keys of Transfer__Core. Keep original integers intact."""
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent


def refine(k,t,v):
    """Return new seconds and XYZ metres for the existing 601-key glTF local track."""
    k=str(k)
    t=np.asarray(t,dtype='<f4').ravel()
    v=np.asarray(v,dtype='<f4')
    assert k in ('4030','4052') and v.shape==(601,3)
    assert np.array_equal(t,(np.arange(601)/24).astype('<f4'))
    assert np.array_equal(v,v[::-1])
    axis=0 if k=='4030' else 1
    data=np.loadtxt(HERE/(k+'-sub.csv'),delimiter=',',skiprows=1)
    frame,x,z=data.T
    assert frame[0]>266 and frame[-1]<296
    z=z-174.700006843
    front=np.r_[np.arange(301),frame]
    xyz=np.tile(v[266].astype(float),(len(frame),1))
    xyz[:,axis]+=x*.001
    xyz[:,2]+=z*.001
    vals=np.vstack([v[:301],xyz]).astype('<f4')
    index=np.argsort(front)
    front=front[index]
    idx=np.r_[index,index[-2::-1]]
    f=np.r_[front,600-front[-2::-1]]
    seconds=np.interp(f,np.arange(601),t).astype('<f4')
    assert np.all(np.diff(seconds)>0)
    new=vals[idx]
    j=np.searchsorted(seconds,t)
    assert np.array_equal(seconds[j],t) and np.array_equal(new[j],v)
    assert np.array_equal(new,new[::-1])
    return seconds,new

