"""Codex の 90 度合体（../Dock90-181-182/tools/pitch.py）の前半に、ルッカが歩いて寄る動きをつなぐ。
機構・金具・F44 以降の動きは pitch.py のまま。歩行は ../Dock90-181-182-Boom/tools/dock.py の stance()。
blender -b --factory-startup --python-exit-code 1 -P walk.py -- export | hits [F ...]"""
import sys
from pathlib import Path
import numpy as np
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(HERE.parent/'Dock90-181-182-Boom'/'tools'))
import dock as d                      # 先に読んでおくと、pitch.py の import dock もこれになる
sys.path.insert(0,str(HERE.parent/'Dock90-181-182'/'tools'))
import pitch
from dock import P,T,limb,about,rx,slerp
FAR=460.                              # 歩いて寄る距離
STAND=pitch.STAND-pitch.OFFSET        # 受ける位置（ルッカの原点の z）
d.WALK=(4,44);d.STEP=5;d.WIDE=0.;d.STAND=STAND
def back(f):
    a=min(1,max(0,(f-d.WALK[0])/(d.WALK[1]-d.WALK[0])));a=a*a*(3-2*a)*.5+a*.5
    return STAND-FAR*(1-a)
d.back=back;d.base=lambda f:T([0,0,back(f)])
def skin(f,pose=0):
    S=pitch.skin(f,pose)
    if f>=56:return S
    move=T([0,0,back(f)-STAND])
    for b in d.L.org:S[P+b]=move@S[P+b]
    settle=float(pitch.ease(f,44,56))  # 歩き終わりの姿から、元の立ち姿へ戻す
    for s in(-1,1):
        for t in(1,-1):
            nm,h,k,_=limb(s,t);R,a=d.stance(s,t,min(f,44));R=slerp(R,np.eye(3),settle);a*=1-settle
            S[P+nm[0]]=S[P+nm[1]]=d.base(f)@about(h,R);S[P+nm[2]]=d.base(f)@about(h,R)@about(k,rx(a))
    return S
d.skin=skin;d.HERE=pitch.HERE=HERE;d.OUT=HERE/'7274IS181-182-Docked-WIP.vrm'
def demo():
    """F56 以降は Codex 版と同じ行列、F1 は 460 mm 後ろ、歩く間の足は床の上"""
    for f in(56,100,205):
        a,b=skin(f),pitch.skin(f);assert all(np.allclose(a[k],b[k]) for k in b),f
    assert abs(skin(1)[P+'hips'][2,3]-(STAND-FAR))<1e-6
if __name__=='__main__':
    a=sys.argv[sys.argv.index('--')+1:];demo()
    if a[0]=='hits':d.hits([int(x) for x in a[1:]] or [d.N])
    else:d.export();pitch.arms()
