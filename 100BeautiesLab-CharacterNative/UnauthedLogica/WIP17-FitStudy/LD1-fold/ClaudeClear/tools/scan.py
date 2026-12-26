"""リンク1本を、両端の軸を結ぶ線のまわりに回したときの当たり表を作る。blender -b -P scan.py -- <vrm> <clip> <fold> <out.npz> [step_deg]"""
import sys,json,time
import numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
argv=sys.argv[sys.argv.index('--')+1:]
src,clip,fold,out=(argv+['']*4)[:4];step=float(argv[4]) if len(argv)>4 else 5.
sys.path.insert(0,'D:/Unity UserFile/Claude Cowork Projects/100BeautiesLab-CharacterVRMs/100BeautiesLab-CharacterNative/UnauthedLogica/WIP17-FitStudy/Armed-27/Tools')
sys.dont_write_bytecode=True
from packet import File
def rot(q):
    x,y,z,w=(q/np.linalg.norm(q,axis=1,keepdims=True)).T
    return np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1).reshape(-1,3,3)
def load(src,clip):
    m=File(Path(src));n=m.nodes;par={c:i for i,x in enumerate(n) for c in x.get('children',[])}
    inv=m.get(m.skin['inverseBindMatrices']).astype(float).reshape(-1,4,4).transpose(0,2,1)
    an,=[a for a in m.doc['animations'] if a['name']==clip]
    tr={(c['target']['node'],c['target']['path']):m.get(an['samplers'][c['sampler']]['output']).astype(float) for c in an['channels']}
    N=max(map(len,tr.values()));W={}
    def world(i):
        if i not in W:
            x=n[i];a=np.tile(np.eye(4),(N,1,1))
            a[:,:3,:3]=rot(tr.get((i,'rotation'),np.array([x.get('rotation',(0,0,0,1))],float)));a[:,:3,3]=tr.get((i,'translation'),np.array([x.get('translation',(0,0,0))],float))
            W[i]=world(par[i])@a if i in par else a
        return W[i]
    parts={}
    for x in n:
        if 'mesh' not in x:continue
        for p in m.doc['meshes'][x['mesh']]['primitives']:
            a=p['attributes'];v=m.get(a['POSITION']).astype(float)*1000;f=m.get(p['indices']).astype(int).reshape(-1,3)
            J=m.get(a['JOINTS_0'])[:,0]
            for j in np.unique(J):
                fj=f[J[f[:,0]]==j]
                parts.setdefault(n[m.joints[j]]['name'],[]).append((v,fj))
    S={};bone={}
    for j,i in enumerate(m.joints):
        k=n[i]['name'];w=world(i);s=w@inv[j];s=s.copy();s[:,:3,3]*=1000;w=w.copy();w[:,:3,3]*=1000;S[k]=s;bone[k]=w
    g={}
    for k,arr in parts.items():
        o=np.cumsum([0]+[len(a[0]) for a in arr]);v=np.vstack([a[0] for a in arr]);f=np.vstack([a[1]+s for a,s in zip(arr,o)])
        u,b=np.unique(v[np.unique(f)].round(4),axis=0,return_inverse=True);lut=np.full(len(v),-1);lut[np.unique(f)]=b.ravel();g[k]=(u,lut[f])
    return m,g,S,bone,par
def rodr(ax,t):
    K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]);return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def main():
    t0=time.time();m,g,S,bone,par=load(src,clip)
    A,B=fold+'_0',fold+'_1'
    a=bone[A][:,:3,3];e=bone[B][:,:3,3];z=bone[B][:,:3,2]
    best=None
    for k in g:
        if k.startswith(('Fold','Bridge','Clevis')):continue
        Ri=bone[k][:,:3,:3].transpose(0,2,1);p=np.einsum('nij,nj->ni',Ri,e-bone[k][:,:3,3]);q=np.einsum('nij,nj->ni',Ri,z)
        dp,dq=p-p.mean(0),q-q.mean(0);l=-(dp*dq).sum()/max((dq*dq).sum(),1e-12);r=abs(dp+l*dq).max()
        if best is None or r<best[0]:best=(r,k,l)
    r,parent,L1=best;y=e+z*L1;assert r<.05,best
    ch=y-a;ax=ch/np.linalg.norm(ch,axis=1)[:,None]
    d=e-a-((e-a)*ax).sum(1)[:,None]*ax;d/=np.linalg.norm(d,axis=1)[:,None]
    rad=np.empty_like(ax);v=np.cross(ax[0],[.358,.08,1.]);rad[0]=v/np.linalg.norm(v)
    for f in range(1,len(ax)):
        v=rad[f-1]-ax[f]*(rad[f-1]@ax[f]);rad[f]=v/np.linalg.norm(v)
    theta=np.degrees(np.unwrap(np.arctan2((d*np.cross(ax,rad)).sum(1),(d*rad).sum(1))))
    phis=np.arange(0,360,step);N=len(ax);hit=np.zeros((N,len(phis)),np.int32);who={}
    obs=[k for k in g if k not in (A,B)]
    trees={k:(BVHTree.FromPolygons(g[k][0].tolist(),g[k][1].tolist(),all_triangles=True),g[k][0].min(0),g[k][0].max(0)) for k in obs}
    inv={k:np.linalg.inv(S[k]) for k in obs}
    for f in range(36,N):
        for i,p in enumerate(phis):
            R=rodr(ax[f],np.radians(p));T=np.eye(4);T[:3,:3]=R;T[:3,3]=a[f]-R@a[f]
            for leaf in (A,B):
                w=T@S[leaf][f];vw=g[leaf][0]@w[:3,:3].T+w[:3,3]
                for k in obs:
                    M=inv[k][f];o=vw@M[:3,:3].T+M[:3,3];tr,lo,hi=trees[k]
                    if (o.max(0)<lo).any() or (o.min(0)>hi).any():continue
                    c=len(tr.overlap(BVHTree.FromPolygons(o.tolist(),g[leaf][1].tolist(),all_triangles=True)))
                    if c:hit[f,i]+=c;who.setdefault(k,np.zeros((N,len(phis)),bool))[f,i]=True
    np.savez(out,hit=hit,phis=phis,theta=theta,a=a,ax=ax,parent=parent,L1=L1,names=list(who),who=np.array(list(who.values())))
    print('RESULT',fold,clip,'parent',parent,'L1 %.3f r %.5f'%(L1,r),'free per frame',''.join('0' if x==0 else str(min(9,int(x*10/len(phis)))) if x*10>=len(phis) else '.' for x in (hit[36:]==0).sum(1)),'now',[f+1 for f in range(36,N) if hit[f,0]],'%.0fs'%(time.time()-t0),flush=True)
if __name__=='__main__':main()
