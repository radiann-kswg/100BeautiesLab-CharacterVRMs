"""72TS4060. Millimetres, +Y rear, Z from ground. No changes to the dock."""
import csv
import io
from math import asin, atan2, sin, cos, pi, sqrt, degrees
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
A=asin(205/350)
FULL=pi/2+A
PIVOT=np.array([0.,268,219])
SEAT=np.array([0.,40,395])
DN=np.array([0.,cos(A),-sin(A)])
N=np.array([0.,sin(A),cos(A)])
TARGET=268+350*cos(A)+235

def rx(a):
    return np.array([[1,0,0],[0,cos(a),-sin(a)],[0,sin(a),cos(a)]])


def route(r=175.,x=117.,start=11.,end=343.,height=62.5):
    # Continuous path along the sharp inner edge. Arc about the first rail corner.
    rho=sqrt(r*r-x*x)
    top=PIVOT+height*N+start*DN
    arc=np.linspace(0,A,73)
    curve=top+rho*np.column_stack([arc*0,np.sin(arc),np.cos(arc)])
    last=(219+(rho+height)*cos(A)-r)/sin(A)
    assert last<end
    down=PIVOT+last*DN+(rho+height)*N
    assert abs(down[2]-r)<1.e-9
    spans=[
        ('feed',np.linspace(SEAT,curve[0],121)),
        ('crest',curve),
        ('rails',np.linspace(curve[-1],down,161)),
        ('ground',np.linspace(down,[0,TARGET,r],65))]
    points=np.vstack([v[:-1] for n,v in spans]+[spans[-1][1][-1:]])
    phases=[n for n,v in spans for _ in v[:-1]]+['ground']
    sag=rho*(1-cos(A/144))
    # signed radial gap at the closest point on each finite sharp edge
    s=np.clip((points-PIVOT)@DN,start,end)
    dist=np.linalg.norm(points-(PIVOT+height*N+s[:,None]*DN+[x,0,0]),axis=1)
    assert abs(dist[120:-64]-r).max()<1.e-9 and min(dist)>=r-1.e-9
    assert points[:,2].min()>=r-1.e-9
    assert np.all(np.diff(points[:,1])>0)
    info=dict(radius=r,edge_x=x,normal_height=rho+height,crest=top.tolist(),
              above_crest=curve[0].tolist(),slope_begin=curve[-1].tolist(),
              s_floor=last,ground_begin=down.tolist(),ground_end=points[-1].tolist(),
              arc_sag=sag,steps=len(points),edge_end_margin=end-last)
    return points,phases,dist-r,info


def write_once(name,data):
    dest=HERE/name
    if not dest.exists():
        with dest.open('xb') as f:f.write(data)
    if dest.read_bytes()!=data:raise FileExistsError(dest)


def table(r=175.,end=343.,name='4060-route.csv'):
    pts,phase,gaps,info=route(r,end=end)
    s=io.StringIO()
    out=csv.writer(s,lineterminator='\n')
    out.writerow(['step','direction','phase','y_ground','z_ground','y_local','z_local','left_right_gap','ground_gap'])
    both=np.r_[0:len(pts),len(pts)-2:-1:-1]
    assert np.array_equal(pts[both],pts[both[::-1]])
    for i,j in enumerate(both):
        p=pts[j]
        vals=[*p[1:],*(p-SEAT)[1:],gaps[j],p[2]-r]
        out.writerow([i,'out' if i<len(pts) else 'back',phase[j],*[f'{v:.7f}' for v in vals]])
    write_once(name,s.getvalue().encode())


if __name__=='__main__':
    table()
    table(174.9,344,'4060-r11.csv')
    print(route(174.9,end=344)[-1])

