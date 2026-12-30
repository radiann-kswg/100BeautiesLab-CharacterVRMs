"""Roll the closed payload on its projected convex polygon, in mm, Z up."""
from pathlib import Path
import sys,csv,io,json
import numpy as np
from scipy.spatial import ConvexHull

sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
W=HERE.parent
sys.path.insert(0,str(W/'72TS-Path-r11'))
from dock_read import Dock,CORE,h


def save(name,text):
    path=HERE/name
    if not path.exists():
        with path.open('xb') as stream:stream.write(text.encode())
    assert path.read_bytes()==text.encode(),path


def profile(tri,axis):
    # A turn in +X uses a positive angle around Y. A turn in +Y uses -X.
    v=tri.reshape(-1,3)[:,[axis,2]]
    hull=ConvexHull(v)
    points=v[hull.vertices]
    # The outward normal at each polygon edge gives the angle where
    # gravity projected into body space changes from one vertex to the next.
    edge=np.roll(points,-1,axis=0)-points
    knots=np.unique(np.r_[0.,np.mod(np.arctan2(edge[:,1],edge[:,0]),2*np.pi),2*np.pi])
    def height(angle):return (np.sin(angle)*points[:,0]-np.cos(angle)*points[:,1]).max()
    def interval(a,b):
        j=(a+b)*.5
        u,z=points[np.argmax(np.sin(j)*points[:,0]-np.cos(j)*points[:,1])]
        return u*(np.cos(a)-np.cos(b))-z*(np.sin(b)-np.sin(a))
    # Exact horizontal advance is the integral of the support height.
    steps=np.r_[0.,np.cumsum([interval(a,b) for a,b in zip(knots,knots[1:])])]
    assert abs(steps[-1]-hull.area)<.00001
    def stance(theta):
        i=np.searchsorted(knots,theta,'right')-1
        return steps[i]+interval(knots[i],theta),height(theta)
    return stance,points,knots,hull.area


def build(k):
    dock=Dock(W/'72TS-BodyDock-r11'/k/'dock.glb')
    axis=0 if k=='4030' else 1
    stance,points,knots,length=profile(dock.tri[CORE],axis)
    assert np.allclose(dock.R[CORE][300],np.eye(3),atol=1.e-6)
    assert abs(stance(0)[1]-174.7)<.001
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(['frame','turn_radians','advance_mm','center_z_mm'])
    for j in range(31):
        u=j/30
        angle=2*np.pi*(3*u*u-2*u*u*u)
        x,z=stance(angle)
        w.writerow([266+j,f'{angle:.12f}',f'{x:.9f}',f'{z:.9f}'])
    save(k+'-roll.csv',out.getvalue())
    print(k,len(points),length,stance(2*np.pi))


if __name__=='__main__':
    for k in ['4030','4052']:build(k)
