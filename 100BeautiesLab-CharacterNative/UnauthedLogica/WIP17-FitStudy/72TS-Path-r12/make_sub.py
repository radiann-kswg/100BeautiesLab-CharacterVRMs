"""Insert exact support changes and bound linear interpolation between them."""
import csv,io
from roll import *


def extra(k):
    d=Dock(W/'72TS-BodyDock-r11'/k/'dock.glb')
    axis=int(k=='4052')
    at,verts,knots,perimeter=profile(d.tri[CORE],axis)
    route=np.loadtxt(HERE/(k+'-roll.csv'),delimiter=',',skiprows=1)
    times,angles=route[:,0],route[:,1]
    # On any one-vertex portion h''=-h, |h|<175 mm. With a maximum
    # 0.004 rad step the chord error is below 0.00035 mm.
    phase=np.unique(np.r_[knots,angles])
    seq=np.concatenate([np.linspace(a,b,max(1,int(np.ceil((b-a)/.004))),endpoint=False)
                        for a,b in zip(phase,phase[1:])])
    seq=seq[(seq>0)&(seq<2*np.pi)]
    frames=np.interp(seq,angles,times)
    out=io.StringIO()
    wr=csv.writer(out,lineterminator='\n')
    wr.writerow(['frame','advance_mm','center_z_mm'])
    prev=266.
    for f,theta in zip(frames,seq):
        if abs(round(f)-f)<.0001 or f-prev<.0001:continue
        x,z=at(theta)
        wr.writerow([f'{f:.10f}',f'{x:.9f}',f'{z:.9f}'])
        prev=f
    save(k+'-sub.csv',out.getvalue())
    print(k,'support polygon vertices',len(verts),'additional samples',len(out.getvalue().splitlines())-1)


if __name__=='__main__':
    for k in ['4030','4052']:extra(k)
