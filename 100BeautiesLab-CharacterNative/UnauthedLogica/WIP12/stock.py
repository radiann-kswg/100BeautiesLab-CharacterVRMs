"""Extract only the robot's functional parts, in mm, and round the castings once."""
from cast import *
import sys,os
def stock(n):
    B,V,F,A,P=load(n)
    data=machine(n)
    tables={};pairs={}
    for k,(v,f,b,t) in data.items():
        m=A[k][0]
        # Retain plate arms, track wheels and metal guides as machined.
        fixed=k.startswith(('Carrier','Arm181','LTI_Arm181')) or n=='181' and re.search('^V2_([LR] |back plate|stay|dock port|hip|breast)',k)
        # Keep functional ground-contact hardware and the plate-wrist components intact.
        if n!='181' and (V[k][:,2].min()<55 or re.search('toe|heel|wheel|shoe|sole|tyre|rollers|stator|rim|landing|lift lamp|hover ring|bit[0-9]',k)) and np.linalg.norm(v,axis=1).max()<174.60:
            fixed=True
        if not fixed:
            v,f=tess(v,f,15.)
            v=roundstock(v,n)
        tables[k]=[v,f,b,t]
    # Re-seat each rigid casting in the standing pose. Preserve the full standing height.
    heights={};rest={}
    for k,(v,f,b,t) in tables.items():
        m=A[k][0]
        rest[k]=(v+[0,0,174.7]-m[:3,3]*1000-t)@m[:3,:3]
    for b in set(g[2] for g in tables.values()):
        ks=[k for k in tables if B[k]==b]
        p=np.vstack([V[k] for k in ks]);q=np.vstack([rest[k] for k in ks])
        shift=np.zeros(3)
        # Match original mating plane on crown and ground-contact parts.
        if b=='Guide001' or any(k.startswith('V2_open frame') for k in ks):shift[2]=p[:,2].max()-q[:,2].max()
        elif p[:,2].min()<40:shift[2]=p[:,2].min()-q[:,2].min()
        else:
            lower=np.vstack([V[k] for k in tables])[:,2].min()
            shift[2]=max(0,lower-q[:,2].min())
        if np.linalg.norm(shift)>.00001:
            heights[b]=shift.tolist()
    folder=Path('series12/7274IS'+n)
    folder.mkdir(exist_ok=True,parents=True)
    (folder/'fit.json').write_text(json.dumps({'offsets':json.loads(Path('pack'+n+'.json').read_text()),'seat':heights},indent=2))
    # Store meshes in folded space for precision slitting
    for k,(v,f,b,t) in tables.items():
        pairs['v'+k]=v
        pairs['f'+k]=f
    pairs['links']=json.dumps({k:d[2] for k,d in tables.items()})
    np.savez(folder/'raw.npz',**pairs)
if __name__=='__main__':
    for n in sys.argv[1:]:stock(n)
