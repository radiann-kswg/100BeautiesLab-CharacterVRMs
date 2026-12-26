"""動かしたリンク5本と、ほかの全部の骨との表面の交差を、コマの間（1/8コマ）でも調べる。位置は線形、回転は球面補間。
blender -b --factory-startup --python-exit-code 1 -P subframes.py -- <vrm> <out.json> [リンク名...]"""
from pathlib import Path
import sys,json
import numpy as np
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'Armed-27/Tools'))
from packet import File,digest
N=8;src,out,*only=sys.argv[sys.argv.index('--')+1:];src=Path(src);m=File(src)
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
rep=dict(sha256=digest(src),steps=N,links=moved,clips={})
for an in m.doc['animations']:
    if not an['name'].startswith('To'):continue
    tr={(c['target']['node'],c['target']['path']):fine(m.get(an['samplers'][c['sampler']]['output']).astype(float),c['target']['path']=='rotation') for c in an['channels']};M=144*N+1;W={}
    def world(i):
        if i not in W:
            x=m.nodes[i];a=np.tile(np.eye(4),(M,1,1));a[:,:3,:3]=rot(tr.get((i,'rotation'),np.array([x.get('rotation',(0,0,0,1))],float)));a[:,:3,3]=tr.get((i,'translation'),np.array([x.get('translation',(0,0,0))],float));W[i]=world(up[i])@a if i in up else a
        return W[i]
    S={}
    for k,g in geo.items():s=world(m.joints[g[0]])@inv[g[0]];s[:,:3,3]*=1000;S[k]=s
    hit={}
    for k in geo:
        if k[:-2] not in moved:continue
        _,v,f,_,lo0,hi0=geo[k];c=(lo0+hi0)/2;rad=np.linalg.norm(v-c,axis=1).max()
        for o,(_,_,_,tree,lo,hi) in geo.items():
            if o[:-2]==k[:-2]:continue
            R=np.linalg.inv(S[o])@S[k];p=R[:,:3,:3]@c+R[:,:3,3];near=np.flatnonzero((np.maximum(np.maximum(lo-p,p-hi),0)**2).sum(1)<rad*rad)
            for i in near:
                q=v@R[i,:3,:3].T+R[i,:3,3]
                if (q.max(0)<lo).any() or (q.min(0)>hi).any():continue
                if tree.overlap(BVHTree.FromPolygons(q.tolist(),f.tolist(),all_triangles=True)):hit.setdefault(' | '.join(sorted((k,o))),[]).append(1+i/N)
    rep['clips'][an['name']]=dict(samples=M,pairs=hit);print('SUB',src.name,moved,an['name'],{k:(len(v),v[0],v[-1]) for k,v in hit.items()},flush=True)
Path(out).write_text(json.dumps(rep,indent=1)+'\n',encoding='utf8')
