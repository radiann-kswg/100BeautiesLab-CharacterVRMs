"""r07 の中身から旧半球と細い渦板を除き、14本の腕・張り出し・伸びる支柱を加える。plan.npz と make.py の共通部。"""
import sys,re
sys.dont_write_bytecode=True
from pathlib import Path
import numpy as np
from math import *
from shape import *
F=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(F/"72TS-NormalVRM-r06")]
import build,verify
from scipy.spatial.transform import Rotation as Ro
SRC=verify.File(F/"72TS4060-Pivot-r07/72TS4060-Pivot-r07.glb"); MO=SRC.motion()
DROP=re.compile(r"Shell|Fairing|Coil__\d+__(panel|arm|stage|Q)")
KEEP=[n for n in SRC.nodes[1:] if not DROP.match(n["name"])]
TC=np.unique(np.concatenate([MO["Coil__0__stage","translation"][0],MO["Coil__spindle","translation"][0]]))   # 渦の時計（秒）
def held(name,kind,t,default):
    if (name,kind) not in MO: return np.tile(default,(len(t),1))
    a,x=MO[name,kind]; return x[np.maximum(0,np.searchsorted(a,t+1e-7,"right")-1)]
_h=held("Coil__spindle","translation",TC,None)*1000; HUB=HUB0+(_h-_h[0])          # 軸の中心
_s=held("Coil__0__stage","translation",TC,None)*1000; EXT=(_s[:,2]-HUB[:,2]-39)/((_s[:,2]-HUB[:,2]-39).max())
EXT=EXT.clip(0,1); HUB1=HUB[len(TC)//2].copy(); assert abs(HUB1[2]-421.696)<.01
def spokes():
    """[(名前, Mesh原点系の(v,f), 位置(len(TC),3), 回転3x3)]"""
    out=[]
    for k in range(14):
        ph=radians(-50+20*k); d=np.array([0,cos(ph),sin(ph)]); R=np.array([[1,0,0],[0,sin(ph),cos(ph)],[0,-cos(ph),sin(ph)]])    # 局所 +Z を d へ
        ri=sqrt(RI**2-41**2); o=HUB1-CC; b=o@d; w=min(-(o@d+s*6.5*0)+sqrt((o@d)**2-(o@o-ri*ri)) for s in(1,)); y=np.cross([1,0,0],d)
        top=min(-(p@d)+sqrt((p@d)**2-(p@p-ri*ri)) for p in(o+y*6.5,o-y*6.5))-.05; rs=top-6; p=(rs-13-22.7)/9; assert 0<p<21.5,p
        def tr(r0,r1,dx=0): return HUB+np.outer(r0+(r1-r0)*EXT,d)+np.outer(EXT*dx,[1,0,0])
        for s in(-1,1):
            for j in range(10):
                M=Mesh(); x=s*(28.5-3*j); box(M,(x-1.45,-1.95,-11),(x+1.45,1.95,11),MI if j%2 else ST,.3); out.append((f"Coil__{k}__spoke{'LR'[s>0]}{j}",M.done(),tr(23+.33*j,22.7+p*j),R))
        M=Mesh(); box(M,(-22,-6.4,-1.95),(22,6.4,1.95),ST); out.append((f"Coil__{k}__seat",M.done(),tr(39,rs),R))
        for s in(-1,1):
            M=Mesh(); a,b=sorted((0.15*s,22*s)); box(M,(a,-6.4,-1.95),(b,6.4,1.95),MI)
            a,b=sorted((22.2*s,28*s)); cyl(M,(a,0,-4.1),(b,0,-4.1),4.2,RE,16,.7); e=28*s; cyl(M,(e,0,-4.1),(e+.8*s,0,-4.1),2,GO,12,.2)
            out.append((f"Coil__{k}__tap{'LR'[s>0]}",M.done(),tr(43.1,rs+4.1,19*s),R))
    return out
# 支柱: 船形の板に付いた棚に立つ、4段の入れ子。棚の根元は板の内側
STR=[(2,80,28,78),(3,76.5,112,96)]          # 板番号, 立ち姿の x, y, 上端の y
def tube(M,z0,z1,r,m,n=16):
    cyl(M,(0,0,z0),(0,0,z1),r,m,n,.5)
LEN=54.; SZ=172.; TR=[6.2,5.6,5.,4.4,3.8,3.2]
def strut(sx,i):
    """(棚のMesh[球の座標], 節[(Mesh, 半径)], 根元[球の座標], 上端[立ち姿])"""
    k,x,y,ty=STR[i]; y-=18; X=x+(52 if k==2 else 42); B=np.array([sx*X,y,SZ-4.]); r=sqrt(RI**2-(y+(9 if i==0 else 9))**2-10**2)-1.2
    M=Mesh(); a,b=sorted((sx*(X-10),sx*r)); box(M,(a,y-8,SZ-4-7),(b,y+8,SZ-4),ST,1.2); box(M,(min(sx*(X-14),sx*(X+14)),y-11,SZ-4-3),(max(sx*(X-14),sx*(X+14)),y+11,SZ-4-.5),MI,1)
    return M,B,np.array([sx*49.,ty,HUB1[2]])
