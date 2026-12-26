"""Rigid contact-line comparisons. All distances in mm. No writes to VRMs."""
from pathlib import Path
import sys, os
for var in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[var]='1'
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'PairReview'))
from scipy.spatial import ConvexHull
from pairs import *
def unit(n):
 path=json.loads((dest/(n+'.json')).read_bytes())['normal']
 m=File(repo/path['source'])
 assert digest(repo/path['source'])==path['sha256']
 clips=poses(m,m.doc['animations'][0])
 parts=[]
 for i,node in enumerate(m.nodes):
    if 'mesh' not in node:continue
    p,=m.doc['meshes'][node['mesh']]['primitives']
    a=p['attributes']
    j,=np.unique(m.get(a['JOINTS_0'])[:,0])
    v=m.get(a['POSITION']).astype(float)
    f=m.get(p['indices']).reshape(-1,3).astype(int)
    parts.append((node['name'],int(j),v,f))
 return m,clips,parts
def xyz(v,t):return (v@t[:3,:3].T+t[:3,3])*1000

C=np.array([0.,174.7,0.])
R=174.96

def original(parts,t,idx=0):
    pos=[xyz(v,t[idx,j])-C for _,j,v,_ in parts]
    return np.vstack(pos),np.repeat([n for n,*_ in parts],list(map(len,pos)))

def targets(which):
    # Contact design targets on individual rims, not a wraparound mesh.
    # -3.5..0 degrees is the open dock notch. No segment spans it.
    for theta in sorted(set(range(0,357,2))|{356.5}):
        pole=min(theta,360-theta)
        hub=abs(90-pole)
        side='L' if theta<=180 else 'R'
        # The crest shifts off the bit lamps and around the open hub.
        z0=10. if which=='B' else 5*(1+np.cos(np.pi*np.clip((hub-38)/16,0,1)))
        z=z0+15.25*(1+np.cos(np.pi*min(hub/26,1)))/2
        rad=np.sqrt(R*R-z*z)
        th=np.deg2rad(theta)
        x,y=rad*np.sin(th),-rad*np.cos(th)
        for sign in ([1] if which=='A' else [1,-1]):
            zz=sign*z
            if pole<=18: name='V2_pelvis A'
            elif pole>=150: name='V2_helmet '+('A' if zz>6.9 else 'B')
            elif hub>=60: name='V2_'+side+' tyre'
            elif hub<=10: name='V2_'+side+' hub rim'
            else: name='V2_'+side+' wheel cap'
            yield name,theta,[x,y,zz]

def core(n):
    m,t,p=unit(n)
    names={nm:m.nodes[m.joints[j]]['name'] for nm,j,v,f in p}
    P,L=original(p,t)
    ids=ConvexHull(P).vertices
    assert np.linalg.norm(P,axis=1).max()<175
    doc=dict(source=json.loads((dest/(n+'.json')).read_bytes())['normal'],center_mm=C.tolist(),
        coordinates='glTF F1 relative to center, x=sin theta, y=-cos theta, axis +Z. Add each proposal separately to baseline. No surface across dock notch.',
        fields=['sourceMesh','bone','theta_deg_or_null','x_mm','y_mm','z_mm'],
        base=[[L[i],names[L[i]],None,*P[i].round(7)] for i in ids])
    for key in 'AB':
        doc[key]=[[name,names[name],deg,*np.round(pt,7)] for name,deg,pt in targets(key)]
    (here/(n+'.json')).write_text(json.dumps(doc,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8')
    print(n,[(k,len(doc[k])) for k in ['base','A','B']])
    return doc

if __name__=='__main__':
    for n in ['181','381']:core(n)
