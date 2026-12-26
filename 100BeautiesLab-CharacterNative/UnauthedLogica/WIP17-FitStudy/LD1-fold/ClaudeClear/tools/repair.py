"""（下は subframes.py と同じ読み込み）動かしたリンク5本と、ほかの全部の骨との表面の交差を、コマの間（1/8コマ）でも調べる。位置は線形、回転は球面補間。
blender -b --factory-startup --python-exit-code 1 -P subframes.py -- <vrm> <out.json> [リンク名...]"""
from pathlib import Path
import sys,json
import numpy as np
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path('/d/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs'.replace('/d/','D:/',1))/'100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Armed-27/Tools'))
from packet import File,digest
N=8;src,out,clipname,*only=sys.argv[sys.argv.index('--')+1:];src=Path(src);m=File(src)
moved=only or [f'Fold{k}' for k in('L3','L4','R0','R2','R3')]
def rot(q):
    x,y,z,w=(q/np.linalg.norm(q,axis=1,keepdims=True)).T
    return np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1).reshape(-1,3,3)
def fine(v,quat):
    t=np.arange(N)[None,:,None]/N;a,b=v[:-1,None],v[1:,None]
    if quat:
        d=(a*b).sum(-1,keepdims=True);b=np.where(d<0,-b,b);p=np.arccos(np.minimum(abs(d),1.));s=np.sinc(p/np.pi)
        r=(a*(1-t)*np.sinc((1-t)*p/np.pi)+b*t*np.sinc(t*p/np.pi))/s
    else:r=a+(b-a)*t
    return np.vstack((r.reshape(-1,v.shape[-1]),v[-1:]))
inv=m.get(m.skin['inverseBindMatrices']).astype(float).reshape(-1,4,4).transpose(0,2,1);up={c:i for i,n in enumerate(m.nodes) for c in n.get('children',[])};part={}
for n in m.nodes:
    if 'mesh' not in n:continue
    for p in m.doc['meshes'][n['mesh']]['primitives']:
        v=m.get(p['attributes']['POSITION']).astype(float)*1000;j=m.get(p['attributes']['JOINTS_0'])[:,0];f=m.get(p['indices']).astype(int).reshape(-1,3)
        for k in np.unique(j):part.setdefault(k,[]).append(v[f[j[f[:,0]]==k]])
geo={};
for j,a in part.items():
    t=np.vstack(a);v,i=np.unique(t.reshape(-1,3).round(4),axis=0,return_inverse=True);f=i.reshape(-1,3);geo[m.nodes[m.joints[j]]['name']]=(j,v,f,BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True),v.min(0),v.max(0))

PATHS='.cache/ld1clear/paths-cur.json';SPAN=30;STEP=3

fold,=moved;A,B=fold+'_0',fold+'_1';prev=json.loads(Path(out).read_text()) if Path(out).exists() else {}
an,=[a for a in m.doc['animations'] if a['name']==clipname]
raw={(c['target']['node'],c['target']['path']):m.get(an['samplers'][c['sampler']]['output']).astype(float) for c in an['channels']};tr={k:fine(v,k[1]=='rotation') for k,v in raw.items()};M=144*N+1;W={}
def world(i):
    if i not in W:
        x=m.nodes[i];a=np.tile(np.eye(4),(M,1,1));a[:,:3,:3]=rot(tr.get((i,'rotation'),np.array([x.get('rotation',(0,0,0,1))],float)));a[:,:3,3]=tr.get((i,'translation'),np.array([x.get('translation',(0,0,0))],float));W[i]=world(up[i])@a if i in up else a
    return W[i]
S={}
for k,g in geo.items():s=world(m.joints[g[0]])@inv[g[0]];s[:,:3,3]*=1000;S[k]=s
Si={k:np.linalg.inv(v) for k,v in S.items()}
idx={k:m.joints[geo[k][0]] for k in(A,B)};P=world(up[idx[A]]) if idx[A] in up else np.tile(np.eye(4),(M,1,1));assert np.ptp(P,axis=0).max()<1e-9
a0=world(idx[A])[::N,:3,3];e0=world(idx[B])[::N,:3,3];zB=world(idx[B])[::N,:3,2]
paths=json.loads(Path(PATHS).read_bytes())[fold]
e_=paths['end'];Y=(world(m.lut[e_['bone']])@inv[m.joints.index(m.lut[e_['bone']])]@np.r_[np.array(e_['point'])*.001,1])[::N,:3]
ax=(Y-a0)/np.linalg.norm(Y-a0,axis=1)[:,None]
def qmul(q,r):
    x,y,z,w=q;X,Y_,Z,W_=r;return np.array([w*X+x*W_+y*Z-z*Y_,w*Y_-x*Z+y*W_+z*X,w*Z+x*Y_-y*X+z*W_,w*W_-x*X-y*Y_-z*Z])
def pose(k,f,deg):
    # 両端の軸を結ぶ線のまわりに deg だけ回した、整数コマの姿勢（親は動かない）
    h=np.radians(deg)/2;r=np.r_[ax[f]*np.sin(h),np.cos(h)];R=rot(r[None])[0];Pi=np.linalg.inv(P[0]);o=(P[0]@np.r_[raw[idx[k],'translation'][f],1])[:3]
    qw=qmul(r,raw[idx[k],'rotation'][f]);assert np.allclose(P[0][:3,:3],np.eye(3)),P[0];return R@(o-a0[f])+a0[f],qw
others=[k for k in geo if k[:-2]!=fold]
def hits(f,u,w):
    n=0
    for k in(A,B):
        j,v,fc,_,lo0,hi0=geo[k];ta,qa=pose(k,f,u);tb,qb=pose(k,f+1,w);t=fine(np.array([ta,tb]),False);q=fine(np.array([qa,qb]),True)
        T=np.tile(np.eye(4),(N+1,1,1));T[:,:3,:3]=rot(q);T[:,:3,3]=t;T=T@inv[j];T[:,:3,3]*=1000;c=(lo0+hi0)/2;rad=np.linalg.norm(v-c,axis=1).max()
        for o in others:
            _,_,_,tree,lo,hi=geo[o];R=Si[o][f*N:f*N+N+1]@T;p=R[:,:3,:3]@c+R[:,:3,3]
            for i in np.flatnonzero((np.maximum(np.maximum(lo-p,p-hi),0)**2).sum(1)<rad*rad):
                g=v@R[i,:3,:3].T+R[i,:3,3]
                if (g.max(0)<lo).any() or (g.min(0)>hi).any():continue
                n+=bool(tree.overlap(BVHTree.FromPolygons(g.tolist(),fc.tolist(),all_triangles=True)))
    return n
base=[hits(f,0,0) for f in range(35,144)];bad=[f+35 for f,n in enumerate(base) if n];print('SUB 当たる区間',fold,clipname,[(f+1,base[f-35]) for f in bad],flush=True)
trim={};i=0
while i<len(bad):
    j=i
    while j+1<len(bad) and bad[j+1]-bad[j]<=8:j+=1
    lo,hi=max(35,bad[i]-4),min(144,bad[j]+5);off=np.arange(-SPAN,SPAN+1,STEP);z=len(off)//2;D=np.full(len(off),1e9);D[z]=0;back=[]
    for f in range(lo,hi):
        E=np.full(len(off),1e9);K=np.zeros(len(off),int)
        for b,w in enumerate(off):
            if f+1==hi and b!=z:continue
            for a,u in enumerate(off):
                if D[a]>=1e8 or abs(u-w)>30:continue
                c=D[a]+(u-w)**2/400+w*w/4000
                if c>=E[b]:continue
                c+=100*hits(f,u,w)
                if c<E[b]:E[b],K[b]=c,a
        D=E;back.append(K)
    b=z;seq=[0]
    for K in back[::-1]:b=K[b];seq.append(int(off[b]))
    for f,v in zip(range(lo,hi+1),seq[::-1]):
        if v:trim[str(f+1)]=v
    print('SUB 直し',fold,clipname,lo+1,hi+1,'残り',D[z],seq[::-1],flush=True);i=j+1
prev.setdefault(clipname,{}).update(trim);Path(out).write_text(json.dumps(prev),encoding='utf8')
