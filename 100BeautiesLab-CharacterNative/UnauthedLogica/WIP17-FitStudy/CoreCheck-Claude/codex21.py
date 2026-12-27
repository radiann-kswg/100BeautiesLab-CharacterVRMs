"""py -3.12 -B codex21.py  Codex の通常21機の試作(Normal-Detail16/Stability・Normal-Detail5/Mechanics)を、Claude 側の読み方で別検査する → codex21.json
VRM の内蔵 CoreDeploy を読み、F1・F205 のコア(半径・閉じ)、F88・F118 の立ち姿が採用版と同じ形か(全頂点の最近点)、身長、
コマの間(1/8 刻み)の床と一緒に動く部品のずれを測る。合否は付けない。転動・降下の別動作と Unity の表示は見ていない。"""
import sys,json,numpy as np
from pathlib import Path
from scipy.spatial import cKDTree
here=Path(__file__).resolve().parent; sys.path[:0]=[str(here),str(here.parent/'Deploy-35')]
from core import Vrm,vrm,C
from between import measure,world
S=here.parent; U={n:(S/f'Normal-Detail16/Stability/Models/{n}/7274IS{n}-Detail16-WIP.vrm',vrm/f'7274Automatons/Normal/7274IS{n}/7274IS{n}-WIP.vrm') for n in '05 06 82 89 93 124 181 182 189 381 382'.split()}
U|={n:(S/f'Normal-Detail16/Stability/Models/{n}/755IU-{n}-Detail16-WIP.vrm',vrm/f'755IUAutomatons/Normal/755IU-{n}/755IU-{n}-WIP.vrm') for n in 'ID1 LD1 LE2 LR1 LR3'.split()}
U|={n:(S/f'Normal-Detail5/Mechanics/Models/7274IS{n}/7274IS{n}-WIP.vrm',vrm/f'7274Automatons/Normal/7274IS{n}/7274IS{n}-WIP.vrm') for n in '11 27 30 273 280'.split()}
def pose(m,f):
    """整数コマ f の全頂点 mm"""
    def val(i,p,d):
        if (i,p) not in m.anim: return np.array(m.nodes[i].get(p,d),float)
        y=m.anim[i,p][1]; return y[0 if len(y)==1 else f-1].astype(float)
    from scipy.spatial.transform import Rotation as Q
    memo={}
    def w(i):
        if i not in memo:
            M=np.eye(4); M[:3,:3]=Q.from_quat(val(i,'rotation',[0,0,0,1])).as_matrix(); M[:3,3]=val(i,'translation',[0,0,0]); memo[i]=w(m.parent[i])@M if i in m.parent else M
        return memo[i]
    return np.vstack([(p['v']@(w(p['bone'])@p['ibm'])[:3,:3].T+(w(p['bone'])@p['ibm'])[:3,3])*1000 for p in m.parts])
out={}
for n,(new,old) in U.items():
    a,b=Vrm(new),Vrm(old); A={f:pose(a,f) for f in (1,88,118,205)}; B={f:pose(b,f) for f in (1,88,118)}; near=lambda x,y: float(max(cKDTree(x).query(y)[0].max(),cKDTree(y).query(x)[0].max()))
    r=dict(sha=a.sha[:12],adopted=b.sha[:12],core_radius=round(float(np.linalg.norm(A[1]-C,axis=1).max()),3),close_F1_F205_mm=round(float(np.abs(A[1]-A[205]).max()),5),hold_F88_F118_mm=round(float(np.abs(A[88]-A[118]).max()),5),
           core_vs_adopted_mm=round(near(A[1],B[1]),3),stand_vs_adopted_mm=round(near(A[88],B[88]),3),stand_height=[round(float(np.ptp(x[88][:,1])),2) for x in (B,A)],verts=[len(B[1]),len(A[1])])
    q=measure(new); r|=dict(floor_min_mm=q['floor_min_mm'],floor_at=q['floor_at'],drift_max_mm=q['drift_max_mm'],drift_at=q['drift_at']); out[n]=r; print(n,r,flush=True)
(here/'codex21.json').write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding='utf8')
