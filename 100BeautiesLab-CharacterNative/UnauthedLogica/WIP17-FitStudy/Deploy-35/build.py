"""blender -b --factory-startup --python-exit-code 1 -P build.py -- dump|write <機番>...
変形の動きだけを直す。形・F1・F88 は ../Normal-35 のまま。
 dump  扉の逃げと肩リンクを直した動きを .cache/detail/<機番>.npz へ出す(このあと timing.py が時刻配分を決める)
 write timing.py の出した全コマの姿勢 .cache/detail/<機番>-out.npy を姿勢キーに書く"""
import sys,numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent; sys.path.insert(0,str(here.parent/'Normal-35')); import build as B
sys.path.insert(0,str(here)); import fuse
cache=here.parents[3]/'.cache/detail'; hom=B.hom
DOOR={'93':(6,(12,19),(69,76)),'225':(8,(10,16),(61,68)),'280':(6,(12,19),(69,76))}   # 背中の扉を側板から離す量 mm と出入りのコマ
def fix(m):
    t=np.arange(205.); half=np.minimum(t,204-t).clip(0,87)
    if m.n in DOOR:
        a,i,o=DOOR[m.n]; m.move([f'Door {x} {s}' for x in ('A','B','hinge','carriage') for s in 'LR'],np.array([0,0,-a])*(B.ramp(*i)*(1-B.ramp(*o)))[:,None])
    if m.n=='82':   # 肩リンクの肘が F41〜42 で裏返るのをやめ、両端の玉を結ぶ軸のまわりに F28〜60 をかけて回す
        for s in 'LR':
            c=lambda k: hom_mid(m,f'Pin shoulder {s} {k}'); a,b,e=c('ball a'),c('ball b'),c('elbow'); x=b-a; x/=np.linalg.norm(x,axis=1)[:,None]
            d=e-a; d-=(d*x).sum(1)[:,None]*x; d/=np.linalg.norm(d,axis=1)[:,None]; r=[d[0]]
            for k in range(1,88): v=r[-1]-(r[-1]@x[k])*x[k]; r.append(v/np.linalg.norm(v))
            r=np.array([r[int(k)] for k in half])
            ang=lambda p,q: np.arctan2((np.cross(p,q)*x).sum(1),(p*q).sum(1)); now=ang(r,d); end=now[87]; delta=end*B.ramp(28,60)-now; delta=(delta+np.pi)%(2*np.pi)-np.pi
            print('82 肩',s,'もとの回り',np.degrees(now[28:60:4]).round(),'→',np.degrees(end*B.ramp(28,60)[28:60:4]).round())
            K=np.zeros((205,3,3)); K[:,0,1],K[:,0,2],K[:,1,0],K[:,1,2],K[:,2,0],K[:,2,1]=-x[:,2],x[:,1],x[:,2],-x[:,0],-x[:,1],x[:,0]
            Q=np.tile(np.eye(4),(205,1,1)); Q[:,:3,:3]+=np.sin(delta)[:,None,None]*K+(1-np.cos(delta))[:,None,None]*(K@K); Q[:,:3,3]=a-np.einsum('tij,tj->ti',Q[:,:3,:3],a)
            for k in m.under(f'Link shoulder {s} upper'): m.D[:,k]=Q@m.D[:,k]
def hom_mid(m,o): v=m.V[o]; p=(v.min(0)+v.max(0))/2; D=m.D[:,m.ob[o]]; return D[:,:3,:3]@p+D[:,:3,3]
if __name__=='__main__':
    mode,*ns=sys.argv[sys.argv.index('--')+1:]
    for n in ns:
        m=B.Model(n,1.,here.parent/'Normal-35',here); old=m.D.copy()
        if mode=='write': new=np.load(cache/f'{n}-out.npy'); assert max(np.abs(new[k]-old[k]).max() for k in (0,87,117,204))<1e-3; fuse.apply(m,fuse.plan(m.bones,m.par,old)); m.D=new; m.write(); continue
        fix(m); assert np.abs(m.D[[0,87,117,204]]-old[[0,87,117,204]]).max()<1e-3
        T=[B.tris(o) for o in m.ob]; off=np.cumsum([0]+[len(m.V[o]) for o in m.ob])
        np.savez(cache/f'{n}.npz',bones=m.bones,par=m.par,par2=fuse.plan(m.bones,m.par,m.D),D=m.D,R=m.R,ob=list(m.ob),own=list(m.ob.values()),V=np.vstack(list(m.V.values())),off=off,F=np.vstack([f+o for f,o in zip(T,off)]),fc=[len(f) for f in T],floor=m.floor()); print('DUMP',n,flush=True)
