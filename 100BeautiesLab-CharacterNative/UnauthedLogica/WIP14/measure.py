"""Reconstruct the articulated supports from the VRM inverse binds and animated nodes."""
import sys,json
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'WIP13'))
from capture import Capture,decode

def measure(d):
    x=Capture(d)
    doc,fetch=decode(d/(d.name+'-WIP.vrm'))
    assert not any(n.get('scale') for n in doc['nodes'])
    assert not any(p.get('targets') for m in doc['meshes'] for p in m['primitives'])
    assert {c['target']['path'] for c in doc['animations'][0]['channels']}=={'translation','rotation'}
    audit=json.loads((d/'audit.json').read_text(encoding='utf8'))
    I=list(x.mats(0))
    N={x.nodes[i]['name']:j for j,i in enumerate(I)}
    T=np.array(x.conversion)
    M=T@np.array([[m[i] for i in I] for m in (x.mats(t/4) for t in range(817))])@T.T
    M[:,:,:3,3]*=1000
    def at(k,v):
        return (M[:,N[k]]@np.r_[v,1])[:,:3]
    def dist(a,b):return np.linalg.norm(a-b,axis=1)
    R=M[:,:,:3,:3]
    tolerance=float(np.max(abs(R.swapaxes(-2,-1)@R-np.eye(3))))
    assert tolerance<.00001 and np.linalg.det(R).min()>.99999
    joints={}
    for name,r in audit['linkage'].items():
        a,c=r['root_mm'],r['socket_mm']
        A=at(r['parent'],a)
        B=at(r['tip'],c)
        chain=[name+'.'+str(j) for j in range(r['stages'])]
        assert all(x.parent[I[N[q]]]==p for p,q in zip([r['parent']]+chain,chain))
        # Coincident centres in rest space must still coincide in all discrete poses.
        proximal=dist(A,at(chain[0],a))
        distal=dist(B,at(chain[-1],c))
        lengths=dist(A,B)
        norm=(np.array(c)-a)/np.linalg.norm(np.array(c)-a)
        overlaps=[]
        for i in range(len(chain)-1):
            pitch=(np.linalg.norm(np.array(c)-a)-sum(r['radii'])-.22-r['barrel_mm'])/(len(chain)-1)
            start=np.array(a)+norm*(r['radii'][0]+.11+i*pitch)
            end=start+r['barrel_mm']*norm
            entry=start+pitch*norm
            # Signed engagement along the moving barrel axis.
            p=at(chain[i],end)
            v=at(chain[i+1],entry)
            axis=R[:,N[chain[i]]]@norm
            axial=((p-v)*axis).sum(1)
            assert np.max(np.linalg.norm(p-v-axial[:,None]*axis,axis=1))<.002
            overlaps.append(axial.min())
        joints[name]=dict(stages=len(chain),minimum_overlap_mm=float(min(overlaps)),range_mm=[float(min(lengths)),float(max(lengths))],
            fixed_center_error_mm=float(proximal.max()),moving_center_error_keys_mm=float(distal[::4].max()),
            moving_center_error_quarter_samples_mm=float(distal.max()),peak_frame=float(distal.argmax()/4+1))
        assert proximal.max()<.002 and distal[::4].max()<.002 and min(overlaps)>1,(name,joints[name])
    record=dict(sha256=x.source,orthogonality_error=tolerance,joints=joints)
    if d.name.endswith('181'):
        p=at('Guide028',[0,91,39.8])
        q=at('Stay181.Rocker',[0,118,20])
        k=at('Stay181.Rocker',[0,91,39.8])
        assert all(x.nodes[x.bind[h]]['name']=='Stay181.Rocker' for h in x.bind if h.startswith(('V2_stay1 ','V2_stay-1 ')))
        record['rocker']=dict(pin_drift_mm=float(dist(p,k).max()),arm_length_mm=float(dist(p,q)[0]),length_change_mm=float(np.ptp(dist(p,q))))
        assert dist(p,k).max()<.001 and np.ptp(dist(p,q))<.001
    print(d.name,len(joints),max(j['moving_center_error_keys_mm'] for j in joints.values()),max(j['moving_center_error_quarter_samples_mm'] for j in joints.values()),flush=True)
    (d/'joint-check.json').write_text(json.dumps(record,indent=2)+'\n')
for d in map(Path,sys.argv[sys.argv.index('--')+1:]):measure(d)
