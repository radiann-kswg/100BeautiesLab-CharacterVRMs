"""書き出した VRM を読み、動きの中で互いにずれる骨どうしの表面の交差を全コマで数える。
blender -b --factory-startup --python-exit-code 1 -t 2 -P region_pairs.py -- <in.vrm> <out.json>
同じ骨の中の部品と、ずっと一緒に動く骨どうしは数えない。軸のはめ込みも数に入る。
コマの間、完全に中へ入った部品は調べない。"""
import sys,json,struct,hashlib,time
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
src,out=map(Path,sys.argv[sys.argv.index('--')+1:]);t0=time.time()
raw=src.read_bytes();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);off=28+n
def get(i):
    a=d['accessors'][i];v=d['bufferViews'][a['bufferView']]
    dt={5121:'u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']];w={'SCALAR':1,'VEC2':2,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    size=np.dtype(dt).itemsize*w;st=v.get('byteStride',size);o=off+v.get('byteOffset',0)+a.get('byteOffset',0)
    b=np.frombuffer(raw,'u1',st*(a['count']-1)+size,o)
    return np.lib.stride_tricks.as_strided(b,(a['count'],size),(st,1)).copy().view(dt).reshape(-1,w)
nodes=d['nodes'];parent={c:i for i,x in enumerate(nodes) for c in x.get('children',[])};skin,=d['skins']
ibm={j:m.reshape(4,4).T.astype(float) for j,m in zip(skin['joints'],get(skin['inverseBindMatrices']))}
def rot(q):
    x,y,z,w=np.moveaxis(q/np.linalg.norm(q,axis=-1,keepdims=True),-1,0)
    return np.stack([1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w),2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w),2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)],-1).reshape(-1,3,3)
parts=defaultdict(list)
for x in nodes:
    if 'mesh' not in x:continue
    for p in d['meshes'][x['mesh']]['primitives']:
        a=p['attributes'];w=get(a['WEIGHTS_0']);jj=get(a['JOINTS_0']);assert (w.max(1)==1).all()
        j,=np.unique(jj[np.arange(len(w)),w.argmax(1)]);v=get(a['POSITION']).astype(float)*1000;f=get(p['indices']).reshape(-1,3).astype(int)
        parts[skin['joints'][j]].append((x['name'],v,f))
name=lambda j:nodes[j]['name'];g={}
for j,arr in parts.items():
    v=np.vstack([a[1] for a in arr]);k=np.cumsum([0]+[len(a[1]) for a in arr]);f=np.vstack([a[2]+s for a,s in zip(arr,k)])
    v,inv=np.unique(v.round(4),axis=0,return_inverse=True);f=inv.ravel()[f]
    f_lab=[a[0] for a in arr for _ in a[2]];g[j]=(v,f,f_lab,v.min(0),v.max(0),BVHTree.FromPolygons(v.tolist(),f.tolist(),all_triangles=True))
rep=dict(file=src.name,sha256=hashlib.sha256(raw).hexdigest(),bones_with_mesh=len(g),clips={})
for an in d['animations']:
    tr={(c['target']['node'],c['target']['path']):get(an['samplers'][c['sampler']]['output']).astype(float) for c in an['channels']}
    N=max(map(len,tr.values()));W={}
    def world(i):
        if i in W:return W[i]
        x=nodes[i];m=np.tile(np.eye(4),(N,1,1))
        assert 'matrix' not in x and (i,'scale') not in tr and np.allclose(x.get('scale',1),1)
        m[:,:3,:3]=rot(tr.get((i,'rotation'),np.array([x.get('rotation',(0,0,0,1))],float)));m[:,:3,3]=tr.get((i,'translation'),np.array([x.get('translation',(0,0,0))],float))
        W[i]=world(parent[i])@m if i in parent else m
        return W[i]
    S={}
    for j in g:S[j]=world(j)@ibm[j];S[j][:,:3,3]*=1000
    keys=sorted(g);hit={};frames_hit=np.zeros(N,int);tested=0
    for a_i,a in enumerate(keys):
        inv=np.linalg.inv(S[a])
        for b in keys[a_i+1:]:
            rel=inv@S[b]
            dm=np.abs(rel-rel[:1]).max(0)
            if dm[:3,:3].max()<1e-5 and dm[:3,3].max()<1e-2:continue  # 0.01 mm 未満は一緒に動くとみなす
            tested+=1;p,q=(a,b)
            va,fa,la,lo,hi,ta=g[p];vb,fb,lb,l2,h2,_=g[q]
            box=np.array([[x,y,z] for x in(l2[0],h2[0]) for y in(l2[1],h2[1]) for z in(l2[2],h2[2])])
            pts=box@rel[:,:3,:3].transpose(0,2,1)+rel[:,None,:3,3];ok=((pts.max(1)>=lo)&(pts.min(1)<=hi)).all(1);idx=np.flatnonzero(ok)
            if not len(idx):continue
            _,first,back=np.unique((rel[idx]*[1e5,1e5,1e5,1e2]).round().reshape(len(idx),-1),axis=0,return_index=True,return_inverse=True)
            res=[]
            for t in idx[first]:
                m=rel[t];o=vb@m[:3,:3].T+m[:3,3]
                # 相手の箱に入る三角形だけで調べる
                tri=o[fb];keep=np.flatnonzero(((tri.max(1)>=lo)&(tri.min(1)<=hi)).all(1))
                res.append(Counter((la[u],lb[keep[v]]) for u,v in ta.overlap(BVHTree.FromPolygons(o.tolist(),fb[keep].tolist(),all_triangles=True))) if len(keep) else {})
            c=np.array([len(r) for r in res])[back.ravel()]
            if not c.any():continue
            fr=idx[c>0]+1;frames_hit[idx]+=c>0;tot=sum(map(Counter,res),Counter())
            hit[name(a)+' | '+name(b)]=dict(count=(lambda z:(z.__setitem__(idx,c),z.tolist())[1])(np.zeros(N,int)),frames=len(fr),first=int(fr[0]),last=int(fr[-1]),peak_triangles=max(sum(r.values()) for r in res),service=any('Service' in s for k in tot for s in k),parts=[' | '.join(k) for k,_ in tot.most_common(4)])
    rep['clips'][an['name']]=dict(frames=N,tested_pairs=tested,hit_pairs=len(hit),max_pairs_in_a_frame=int(frames_hit.max()),pairs=hit)
    print(src.name,an['name'],N,'tested',tested,'hit',len(hit),'service',sum(v['service'] for v in hit.values()),f'{time.time()-t0:.0f}s',flush=True)
out.write_text(json.dumps(rep,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
