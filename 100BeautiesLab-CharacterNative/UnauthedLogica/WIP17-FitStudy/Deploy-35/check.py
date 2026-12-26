"""py -3.12 -B check.py  書き出した VRM を読み直し、形・F1・F88 が Normal-35 と同じか、床・往復・コマの間・拡縮なし・F1 の半径を確かめる → checks.json"""
import sys,json,hashlib,numpy as np
from pathlib import Path
from scipy.spatial.transform import Rotation as Q
here=Path(__file__).resolve().parent; sys.path.insert(0,str(here.parent/'CoreCheck-Claude'))
from core import Vrm
C=np.array([0,174.7,0]); H={'82':620,'93':610,'225':620,'280':620}; out={}
def mats(m,f):   # f は小数のコマも可。位置は直線、向きは球面補間
    t=f-1; a=min(int(t),203); u=t-a; memo={}
    def val(i,p,d):
        if (i,p) not in m.anim: return np.array(m.nodes[i].get(p,d),float)
        ys=m.anim[i,p][1].astype(float)
        if len(ys)==1: return ys[0]
        assert len(ys)==205; x,y=ys[a],ys[a+1]
        if p!='rotation': return x*(1-u)+y*u
        y=-y if x@y<0 else y; return x+(y-x)*u   # 1コマの回りは小さいので正規化した直線で足りる
    def w(i):
        if i not in memo:
            M=np.eye(4); M[:3,:3]=Q.from_quat(val(i,'rotation',[0,0,0,1])).as_matrix(); M[:3,3]=val(i,'translation',[0,0,0]); memo[i]=w(m.parent[i])@M if i in m.parent else M
        return memo[i]
    return [w(p['bone'])@p['ibm'] for p in m.parts]
for n in H:
    p=here/f'Models/7274IS{n}/7274IS{n}-WIP.vrm'; m,o=Vrm(p),Vrm(here.parent/f'Normal-35/Models/7274IS{n}/7274IS{n}-WIP.vrm')
    assert not [k for k in m.anim if k[1]=='scale' and not np.allclose(m.anim[k][1],1,atol=1e-5)], '拡縮キー'
    assert [x['name'] for x in m.parts]==[x['name'] for x in o.parts] and all(np.array_equal(x['f'],y['f']) for x,y in zip(m.parts,o.parts))
    pose=lambda v,f:np.vstack([(x['v']@M[:3,:3].T+M[:3,3])*1000 for x,M in zip(v.parts,mats(v,f))])
    same=max(np.abs(pose(m,f)-pose(o,f)).max() for f in (1,88,118,205))
    P=[x['v'][np.r_[x['v'].argmin(0),x['v'].argmax(0)]] for x in m.parts]; lo=[]
    for f in np.arange(1,103.6,.5): lo.append(min((x['v']@M[1,:3]+M[1,3]).min()*1000 for x,M in zip(m.parts,mats(m,f))))
    sym=max(np.abs(np.array(mats(m,f))-np.array(mats(m,206-f)))[:,:3,3].max()*1000 for f in (5,20,44,60,80)); a,b=pose(m,1),pose(m,88)
    out[n]=dict(vrm=hashlib.sha256(p.read_bytes()).hexdigest(),same_as_normal35_mm=round(float(same),3),core_radius=round(float(np.linalg.norm(a-C,axis=1).max()),2),stand_height=round(float(b[:,1].max()),1),floor_min_with_half_frames=round(min(lo),2),round_trip_mm=round(float(sym),3))
    print(n,out[n],flush=True); r=out[n]; assert same<.1 and r['core_radius']<=175 and abs(r['stand_height']-H[n])<.5 and min(lo)>-.6 and sym<.1
(here/'checks.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf8')
