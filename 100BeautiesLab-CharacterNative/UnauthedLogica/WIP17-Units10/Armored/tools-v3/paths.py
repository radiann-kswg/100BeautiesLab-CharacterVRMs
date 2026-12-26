"""Read the seven closed cubic contours, in original image coordinates."""
from pathlib import Path
import re,sys,xml.etree.ElementTree as ET
import numpy as np
root = Path(__file__).resolve().parent
master = root.parents[1] / 'logo/LogicheskiyRomantica_Industry.svg'
# No reflected or rescaled variant. Use this same outline for every size.

import shapely as sh

def read(path):
    for el in ET.parse(path).getroot().findall('{*}path'):
        commands = re.findall(r'([MLCZ])([^MLCZ]*)',el.get('d'))
        assert commands[0][0]=='M' and commands[-1][0]=='Z'
        yield el.get('id'),[(code,np.fromstring(values.strip(),sep=' ').reshape(-1,2)) for code,values in commands[:-1]]

def polygon(commands, tol=.22):
    path=[]
    def bez(a,b,c,d):
        # Distance of each handle to the chord. Bound the subdivision error.
        s=d-a
        l=np.linalg.norm(s)
        if l and max(abs((v-a)@[-s[1],s[0]]) for v in (b,c)) <= tol*l:
            path.append(d)
            return
        p,q,r=(a+b)/2,(b+c)/2,(c+d)/2
        x,y=(p+q)/2,(q+r)/2
        m=(x+y)/2
        bez(a,p,x,m)
        bez(m,y,r,d)
    for op,pts in commands:
        if op=='C':
            bez(path[-1],*pts)
        else:
            path.append(pts[0])
    g=sh.Polygon(path)
    assert g.is_valid,sh.is_valid_reason(g)
    return g
def contours(path,tol=.22):
    g=sh.MultiPolygon([polygon(c,tol) for name,c in read(path)])
    assert len(g.geoms)==7 and g.is_valid
    return g

