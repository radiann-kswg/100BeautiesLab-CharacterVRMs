"""Bound the 4052 rear rotor sweep without sampling angle. No changes to H."""
from path import W,HERE,min_radius,sha
from check import Clip
import json
import numpy as np


def bound():
    src=W/'72TS-Check-Detail-r07/4052/72TS4052-H-Detail-r07.glb'
    h=Clip(src)
    rotor={}
    shell={}
    for n in h.hw:
        if not n.startswith('4052_') or 'Door_' in n:continue
        assert not {'translation','rotation'}.intersection(h.node[n])
        t=h.tri[n]
        if n=='4052_Blade_3':
            rotor[n]=t
        elif n=='4052_TS_leaf_2':
            rear=t[:,:,1]>t[:,:,0]
            assert (rear==rear[:,:1]).all()
            rotor['Rear']=t[rear[:,0]]
            shell['Side']=t[~rear[:,0]]
        else:
            shell[n]=t
    bands=[(-337,-239),(255,353)]
    a,b=np.radians([73,152])
    normals=np.array([[-np.sin(a),np.cos(a)],[np.sin(b),-np.cos(b)]])
    def in_band(t,lo,hi):
        return (t[:,:,2].min(1)>=lo)&(t[:,:,2].max(1)<=hi)
    t=np.vstack(list(rotor.values()))
    assert np.logical_or.reduce([in_band(t,*band) for band in bands]).all()
    angles=np.degrees(np.arctan2(t[:,:,1],t[:,:,0]))
    lo,hi=float(angles.min()),float(angles.max()+45.)
    assert 73<lo<hi<152
    zones=[]
    for low,high in bands:
        bounds={}
        for n,v in shell.items():
            # Reject only if every vertex lies outside the same halfspace.
            keep=(v[:,:,2].max(1)>=low)&(v[:,:,2].min(1)<=high)
            keep&=((v[:,:,:2]@normals.T).max(1)>=0).all(1)
            if keep.any():
                bounds[n]=float(np.linalg.norm(v[keep,:,:2],axis=2).max())
        assert max(bounds.values())<348
        w=t[in_band(t,low,high),:,2]
        zones.append(dict(bounds=bounds,z=[float(w.min()),float(w.max())],test_z=[low,high]))
    blade=min_radius(rotor['4052_Blade_3'],[0,0])
    assert blade>=349.99
    return dict(source=sha(src),azimuth=[lo,hi],test_azimuth=[73,152],zones=zones,
                blade_min=blade,proposed_fixed_max=348,proposed_moving_min=349)


if __name__=='__main__':
    data=(json.dumps(bound(),indent=2,allow_nan=False)+'\n').encode()
    dst=HERE/'sector.json'
    if not dst.exists():
        with dst.open('xb') as f:
            f.write(data)
    assert dst.read_bytes()==data
