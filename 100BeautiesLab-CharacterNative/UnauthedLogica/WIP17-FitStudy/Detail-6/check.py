"""py -3.12 -B check.py <機番>  書き出した VRM を読み直し、元の採用版と比べる → check-<機番>.json
足した部品のほかは F1・F88 の形が同じか、半径・身長・拡縮なし・往復・半コマ刻みの床と浮き・いちばん下の部品・底の転がり方を測る"""
import sys,json,hashlib,importlib.util,numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent; sys.path.insert(0,str(here.parent/'CoreCheck-Claude')); from core import Vrm,turn,C,vrm
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation as Q
H={'00':740,'07':770,'14':740,'20':760,'112':620,'225':620}; n=sys.argv[1]; new=here/f'Models/7274IS{n}/7274IS{n}-WIP.vrm'; m,o=Vrm(new),Vrm(vrm/f'7274Automatons/Normal/7274IS{n}/7274IS{n}-WIP.vrm')
def mats(m,f):   # 小数のコマは、位置は直線、向きは正規化した直線で補う
    t=f-1; a=min(int(t),203); u=t-a; memo={}
    def val(i,p,d):
        if (i,p) not in m.anim: return np.array(m.nodes[i].get(p,d),float)
        ys=m.anim[i,p][1].astype(float)
        if len(ys)==1: return ys[0]
        x,y=ys[a],ys[a+1]; y=-y if p=='rotation' and x@y<0 else y; return x+(y-x)*u
    def w(i):
        if i not in memo:
            M=np.eye(4); M[:3,:3]=Q.from_quat(val(i,'rotation',[0,0,0,1])).as_matrix(); M[:3,3]=val(i,'translation',[0,0,0]); memo[i]=w(m.parent[i])@M if i in m.parent else M
        return memo[i]
    return [w(p['bone'])@p['ibm'] for p in m.parts]
assert not [k for k in m.anim if k[1]=='scale' and not np.allclose(m.anim[k][1],1,atol=1e-5)],'拡縮キー'
at=lambda v,f:{p['name']:(p['v']@M[:3,:3].T+M[:3,3])*1000 for p,M in zip(v.parts,mats(v,f))}
a,b=({f:at(v,f) for f in (1,88,118,205)} for v in (m,o)); added=sorted(set(a[1])-set(b[1])); assert not set(b[1])-set(a[1])
size=[k for k in b[1] if len(a[1][k])!=len(b[1][k])]
from scipy.spatial import cKDTree
dy=max(cKDTree(np.vstack(list(a[f].values()))).query(np.vstack([b[f][k] for k in b[f] if ' sole' not in k]))[0].max() for f in (1,88))   # 元の全頂点が、新しい形の同じ所にあるか
sole=max([np.abs(a[88][k]-b[88][k]).max() for k in b[1] if ' sole' in k and k not in size] or [0])
def floor(v):
    V=[p['v'][ConvexHull(p['v'],qhull_options='QJ').vertices]*1000 for p in v.parts]; F=np.arange(1,88.1,.5); L=[]
    for f in F: y=np.array([(x@M[1,:3]).min()+M[1,3]*1000 for x,M in zip(V,mats(v,f))]); L.append((y.min(),v.parts[y.argmin()]['name']))
    y=np.array([x[0] for x in L]); down=np.flatnonzero(y<1)[0]; seq=[]
    for f,(q,k) in zip(F,L):
        if not seq or seq[-1][0]!=k: seq.append([k,float(f)])
    return dict(floor_min=round(float(y.min()),2),lift_after_landing=round(float(y[down:].max()),2),lowest=seq)
sym=max(np.abs(np.array(mats(m,f))-np.array(mats(m,206-f)))[:,:3,3].max()*1000 for f in (5,20,44,60,80)); roll=lambda P,ax: [round(float(np.ptp(turn(P,ax))),2),round(float(np.ptp(turn(P,ax)[np.r_[:80,640:720]])),2)]
P,O=(np.vstack(list(x[1].values()))-C for x in (a,b)); st=np.vstack(list(a[88].values()))
r=dict(vrm=hashlib.sha256(new.read_bytes()).hexdigest(),base=o.sha,added=added,same_shape_mm=round(float(dy),3),sole_moved_mm=round(float(sole),2),resampled=size,core_radius=round(float(np.linalg.norm(P,axis=1).max()),2),core_floor=[round(float(x[:,1].min()+C[1]),2) for x in (O,P)],stand=round(float(np.ptp(st[:,1])),2),stand_floor=round(float(st[:,1].min()),3),round_trip_mm=round(float(sym),3),
 roll_side=[roll(O,'z'),roll(P,'z')],roll_forward=[roll(O,'x'),roll(P,'x')],before=floor(o),after=floor(m),triangles=[sum(len(p['f']) for p in v.parts) for v in (o,m)])
(here/f'check-{n}.json').write_text(json.dumps(r,ensure_ascii=False,indent=1),encoding='utf8')
print(n,{k:v for k,v in r.items() if k not in('vrm','base','added','before','after')},'\n 前',r['before'],'\n 後',r['after'],flush=True)
assert dy<.1 and r['core_radius']<=175 and abs(r['stand']-H[n])<.5 and r['after']['floor_min']>-.6 and sym<.1
