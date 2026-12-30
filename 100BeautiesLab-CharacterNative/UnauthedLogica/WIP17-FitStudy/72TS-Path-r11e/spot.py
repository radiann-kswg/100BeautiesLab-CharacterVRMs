"""Double precision check at the four critical samples per side in the GPU report."""
import json,sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'72TS-Path-r11'))
from dock_read import Dock,h,CORE,W
from route import rx

def clip(poly,i,sign,bound):
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        if (a[i]-bound)*sign>=0:out.append(a)
        if (a[i]-bound)*(b[i]-bound)<0:
            out.append(a+(b-a)*((bound-a[i])/(b[i]-a[i])))
    return out


def run():
    report=json.loads((HERE/'4060-52e41a21.json').read_bytes())
    d=Dock(W/'72TS4060-BodyDock-r11d/4060/dock.glb')
    path=W/'72TS4060-BodyDock-r11e/4060/dock.glb'
    assert d.sha==report['base'] and h.sha(path)==report['sha']
    clips=[h.paths(*h.unpack(p)) for p in (d.source,path)]
    angles=np.unwrap(np.arctan2(-d.R[CORE][:,1,2],d.R[CORE][:,2,2]))
    seconds=clips[0][CORE,'rotation'][0].astype(float)
    l='Ramp__Leaf'
    out={}
    for side in (-1,1):
        part=f'Support__{side}'
        lo,hi=d.tri[part].min((0,1)),d.tri[part].max((0,1))
        t=d.tri[CORE]
        t=t[(-t[:,:,0].max(1)<=hi[0])&(-t[:,:,0].min(1)>=lo[0])]
        for block,source in [('previous_grid',clips[0]),('all_points',clips[1])]:
            times,values,_=source[part,'translation']
            for label in ('low','high'):
                frame,expected=report['sides'][str(side)][block][label]
                f=np.interp(frame/24,seconds,np.arange(601))
                j=int(f)
                a=rx((angles[j+1]-angles[j])*(f-j))@d.R[CORE][j]
                p=d.xyz[j]+(d.xyz[j+1]-d.xyz[j])*(f-j)
                v=(t@a.T+p-d.p[l][151])@d.R[l][151]
                v=v[(v[:,:,1].max(1)>-64)&(v[:,:,2].max(1)>=lo[2])&(v[:,:,2].min(1)<=hi[2])]
                high=-np.inf
                for tri in v:
                    poly=list(tri)
                    for i in (0,2):
                        poly=clip(clip(poly,i,1,lo[i]),i,-1,hi[i])
                    if poly:high=max(high,max(k[1] for k in poly))
                actual=lo[1]-high+np.interp(frame/24,times,values[:,1])*1000
                assert abs(actual-expected)<.0001,(actual,expected)
                out[part+'_'+block+'_'+label]=[frame,actual,expected]
    print(json.dumps(out,indent=2,allow_nan=False))


if __name__=='__main__':run()
