"""Exploratory heading scan with the same reduced collider rotated around vertical.
Do not treat these as a test on a newly reduced hull, or as a new VRM."""
from pathlib import Path
import numpy as np, sys,json
WORK=Path(__file__).resolve().parent
def rotate(row,phi):
    out=dict(row)
    d=np.deg2rad(phi-row['phi'])
    c,s=np.cos(d),np.sin(d)
    # D(phi+d)=cos(d)D(phi)-sin(d)A(phi)
    for key in ['xyz','cg']:
        out[key]=(np.reshape(row[key],(-1,3))@np.array([[c,0,s],[0,1,0],[-s,0,c]])).ravel().tolist()
    out.update(id=row['id']+'_scan'+str(phi),phi=phi)
    return out
if __name__=='__main__':
    dest=Path(sys.argv[1]);dest.mkdir(exist_ok=True,parents=True)
    scans=[rotate(h,p) for h in json.loads((WORK/'Physics/hulls.json').read_text())['hulls']
           if h['budget']==120 and h['id'] in ['11','30','27'] for p in range(0,180,15)]
    (dest/'scan.json').write_text(json.dumps(dict(hulls=scans)))