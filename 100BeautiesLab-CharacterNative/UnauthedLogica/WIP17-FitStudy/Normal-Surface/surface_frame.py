"""Core contact study coordinates. Horizontal azimuth measured from +Z to +X."""
from pathlib import Path
import sys
OUT=Path(__file__).resolve().parent
sys.path.insert(0,str(OUT.parent/'Ground-5'))
from rig import *
from overlap import Probe
import fcl
ANGLES={n:np.deg2rad(phi) for n,phi in zip(IDS,[63.5,72.75,90,79.5,79.5])}
RAD=174.4

def datum(n):
    a=Rig(path(n,HERE/'Models'))
    panel=next(p for p in a.parts if p['name'].startswith('Armour pelvis G'))
    x,z=np.sin(ANGLES[n]),np.cos(ANGLES[n])
    frame=np.array([[x,0,-z,0],[0,1,0,0],[z,0,x,0],[0,0,0,1.]])
    anchor=panel['bone']
    base=a.skin({k:v[:1] for k,v in a.raw.items()})[anchor][0]
    bind=np.linalg.inv(base)@frame
    return a,panel,bind

def rigid(v,m):
    return v @ m[:3,:3].T + m[:3,3]
