# How far does each part drift from its ledger parent during the motion?  source vs jointed (original meshes only)
# usage: python gap.py <rig_src.pkl> <rig_new.pkl> <plan-motion.pkl> <out.json>
import sys,numpy as np,pickle,json,trimesh
sys.path.insert(0,'bl');from fk import Rig
A=Rig(sys.argv[1]);B=Rig(sys.argv[2]);Pm=pickle.load(open(sys.argv[3],'rb'));mem=lambda n:n.split(' ')[0] in('Rail','Shoe','Pin','Link')
def M(R,b):
    l=[(n,v,t) for n,v,t in R.bm[b] if not mem(n)];return trimesh.Trimesh(np.vstack([v for _,v,_ in l]),np.vstack([t+k for (_,v,t),k in zip(l,np.cumsum([0]+[len(v) for _,v,_ in l][:-1]))]),process=False)
def dist(R,a,b,X):
    ma=M(R,a);ma.apply_transform(X[a]);mb=M(R,b);mb.apply_transform(X[b]);ca=trimesh.collision.CollisionManager();ca.add_object('a',ma);cb=trimesh.collision.CollisionManager();cb.add_object('b',mb)
    return 0.0 if ca.in_collision_other(cb) else float(ca.min_distance_other(cb))
lab=lambda b:[n for n,_,_ in A.bm[b]][0].replace('V2_','').replace('LTI_','')
fs=list(range(1,89,3));XA={f:A.xf(f) for f in fs};XB={f:B.xf(f) for f in fs};rows=[]
pairs=[(c,p) for c,p,k,o in Pm['L'] if p]+[('Arm181.L.pauldron','Guide005'),('Arm181.R.pauldron','Guide004')]
for c,p in pairs:
    ga=[dist(A,c,p,XA[f]) for f in fs];gb=[dist(B,c,p,XB[f]) for f in fs]
    rows.append(dict(part=lab(c),parent=lab(p),end_gap=round(max(ga[0],ga[-1]),1),src_max=round(max(ga),1),new_max=round(max(gb),1)));print(rows[-1],flush=True)
end=lambda r:r['end_gap']
s=dict(joints=len(rows),src_over_end_by_5=sum(1 for r in rows if r['src_max']>end(r)+5),new_over_end_by_5=sum(1 for r in rows if r['new_max']>end(r)+5),src_sum_excess=round(sum(max(0,r['src_max']-end(r)) for r in rows)),new_sum_excess=round(sum(max(0,r['new_max']-end(r)) for r in rows)),src_worst=max(r['src_max']-end(r) for r in rows),new_worst=max(r['new_max']-end(r) for r in rows))
print(s);json.dump(dict(summary=s,rows=rows),open(sys.argv[4],'w'),ensure_ascii=False,indent=1)
