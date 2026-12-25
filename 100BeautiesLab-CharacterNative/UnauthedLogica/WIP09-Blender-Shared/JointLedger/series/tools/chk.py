# independent check of a jointed .blend (through sim.py) against its source, for any unit.   chk.py <unit> [root bone]
import sys,json,collections,numpy as np,trimesh;sys.path.insert(0,'bl');from fk import Rig
from scipy.spatial import cKDTree
from multiprocessing import Pool
u=sys.argv[1];A=Rig('bl/u12/rig%s.pkl'%u);B=Rig('bl/bi/out/rig-%s.pkl'%u);MEM=('Rail','Shoe','Pin','Link','Lid');mem=lambda n:n.split(' ')[0] in MEM;res={'unit':u}
root=sys.argv[2] if len(sys.argv)>2 else next(b for b in A.objs if any(k in x[0] for x in A.bm[b] for k in ("pelvis","hip beam")))
def tm(R,b,pred=lambda n:True):
    l=[(v,t) for n,v,t in R.bm[b] if pred(n)]
    if not l: return None
    k=np.cumsum([0]+[len(v) for v,_ in l][:-1]);return trimesh.Trimesh(np.vstack([v for v,_ in l]),np.vstack([np.asarray(t)+i for (_,t),i in zip(l,k)]),process=False)
def clash(a):
    w,fs=a;R=A if w=='source' else B;ms={b:tm(R,b,lambda n:not mem(n)) for b in R.objs};ms={b:m for b,m in ms.items() if m is not None};cm=trimesh.collision.CollisionManager();out=[]
    for b,m in ms.items(): cm.add_object(b,m)
    for f in fs:
        X=R.xf(f)
        for b in ms: cm.set_transform(b,X[b])
        _,data=cm.in_collision_internal(return_data=True);d=collections.defaultdict(float)
        for c in data: k=tuple(sorted(c.names));d[k]=max(d[k],c.depth)
        out.append((f,{k:float(v) for k,v in d.items() if v>=1.}))
    return w,out
PT={}
def pieces(fs):
    GAP=3.;rng=np.random.default_rng(0);out=[]
    lab=lambda b:next((n for n,_,_ in B.bm[b] if not mem(n)),B.bm[b][0][0]).replace('V2_','')
    for b in B.objs: m=tm(B,b);n=int(min(9000,max(300,m.area/2.5)));p,_=trimesh.sample.sample_surface(m,n,seed=1);V=np.asarray(m.vertices);PT[b]=np.vstack([p,V[rng.choice(len(V),min(len(V),1200),replace=False)]])
    bones=list(PT)
    for f in fs:
        X=B.xf(f);P={b:PT[b]@X[b][:3,:3].T+X[b][:3,3] for b in bones};lo={b:P[b].min(0) for b in bones};hi={b:P[b].max(0) for b in bones};T={b:cKDTree(P[b]) for b in bones};D={}
        for i,a in enumerate(bones):
            for c in bones[i+1:]:
                g=np.maximum(0,np.maximum(lo[a]-hi[c],lo[c]-hi[a]))
                if np.linalg.norm(g)>60: continue
                s,l=(a,c) if len(P[a])<len(P[c]) else (c,a);D[a,c]=D[c,a]=float(T[l].query(P[s],distance_upper_bound=60)[0].min())
        ro={root};left=set(bones)-ro;bad=[]
        while left:
            d,b,a=min((D.get((a,b),999.),b,a) for a in ro for b in left);ro.add(b);left.discard(b)
            if d>GAP: bad.append((round(d,1),lab(b),lab(a)))
        out.append((f,bad))
    return out
def job(a): return clash(a[1]) if a[0]=='c' else ('p',pieces(a[1]))
if __name__=='__main__':
    orig=[b for b in A.objs if b in B.objs];XB={f:B.xf(f) for f in range(1,206)}
    res['standing_diff_mm']=float(max(np.abs(A.xf(f)[b]-XB[f][b]).max() for f in(88,118) for b in orig));res['mirror_err_mm']=float(max(np.abs(XB[f][b]-XB[206-f][b]).max() for f in range(118,206) for b in B.objs))
    # standing surface: how far the new surface is from the old one (visible parts)
    S=lambda R,f,p=lambda n:True:np.vstack([(np.c_[q,np.ones(len(q))]@R.xf(f)[b].T)[:,:3] for b in R.objs for m in [tm(R,b,p)] if m is not None for q in [trimesh.sample.sample_surface(m,int(max(200,m.area/12)),seed=2)[0]]])
    a88,b88=S(A,88),S(B,88,lambda n:not mem(n));res['bbox_src']=np.ptp(a88,axis=0).round(1).tolist();res['bbox_new']=np.ptp(b88,axis=0).round(1).tolist()
    d=cKDTree(b88).query(a88)[0];res['old_surface_missing_share_over_6mm']=round(float((d>6).mean()),4);d=cKDTree(a88).query(b88)[0];res['new_surface_added_share_over_6mm']=round(float((d>6).mean()),4)
    V={b:np.vstack([v for _,v,_ in B.bm[b]]) for b in B.objs};z=[min((V[b]@XB[f][b][2,:3]+XB[f][b][2,3]).min() for b in V) for f in range(1,206)];res['lowest_min_mm']=round(float(min(z)),2);res['lowest_max_mm']=round(float(max(z)),2)
    for nm,R in(('src',A),('new',B)):
        P=np.vstack([(np.c_[v,np.ones(len(v))]@R.xf(1)[b].T)[:,:3] for b in R.objs for _,v,_ in R.bm[b]]);res['core_radius_'+nm]=round(min(float(np.linalg.norm(P-[0,0,c],axis=1).max()) for c in np.arange(140,181,.5)),1)
    res.update(bones=len(B.bones),bodies=len(B.objs),scale_keys=int(sum(1 for b in B.bones.values() if np.abs(b['scl']-1).max()>1e-6)),triangles_src=sum(len(t) for b in A.objs for _,_,t in A.bm[b]),triangles_new=sum(len(t) for b in B.objs for _,_,t in B.bm[b]))
    fs=list(range(1,89,3))+[88];ps=sorted(set(range(1,89,4))|{88})
    with Pool(4) as p: out=p.map(job,[('c',('source',fs[i::3])) for i in range(3)]+[('c',('jointed',fs[i::3])) for i in range(3)]+[('p',ps[i::6]) for i in range(6)],chunksize=1)
    for w in('source','jointed'):
        L=dict(x for k,o in out if k==w for x in o);tot=collections.defaultdict(list);fr={};[tot[k].append(v) for h in L.values() for k,v in h.items()];[fr.__setitem__(k,max(fr.get(k,(0,0)),(v,f))) for f,h in L.items() for k,v in h.items()];R=A if w=='source' else B
        res['clash_'+w]=dict(pairs=len(tot),pair_frames=sum(map(len,tot.values())),depth_sum=round(sum(map(sum,tot.values()))),core=len(L[1]),standing=len(L[88]),core_max=round(max(L[1].values(),default=0),1),standing_max=round(max(L[88].values(),default=0),1),worst=[(round(max(v),1),len(v),'f%d'%fr[k][1],R.bm[k[0]][0][0][:18],R.bm[k[1]][0][0][:18]) for k,v in sorted(tot.items(),key=lambda x:-max(x[1]))[:6]])
    pc=dict(x for k,o in out if k=='p' for x in o);res['pieces_max']=1+max(len(v) for v in pc.values());res['pieces']={f:v for f,v in sorted(pc.items()) if v}
    json.dump(res,open('bl/bi/out/%s-verify.json'%u,'w'),indent=1,ensure_ascii=False)
    for k,v in res.items():
        if k!='pieces': print(k,v)
    for f,v in res['pieces'].items(): print('  f%d'%f,v[:6])
