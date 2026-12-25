# Independent check of a jointed .blend (through sim.py's rig pickle) against the source rig.
# usage: python verify.py <rig_src.pkl> <rig_new.pkl> [plan-motion.pkl]
import sys,numpy as np,pickle,collections,trimesh,json
sys.path.insert(0,'bl');from fk import Rig
A=Rig(sys.argv[1]);B=Rig(sys.argv[2]);mem=lambda n:n.split(' ')[0] in('Rail','Shoe','Pin','Link')
orig=[b for b in A.objs];res={}
# 1. core pose and standing pose identical for every original part
import os;skip=[x for x in os.environ.get('VERIFY_SKIP_F1','').split(',') if x]
e=max(np.abs(A.xf(f)[b]-B.xf(f)[b]).max() for f in (1,88,118,205) for b in orig if not (f in (1,205) and b in skip));res['F1_F88_max_diff_mm']=float(e);print('F1/F88/F118/F205 max diff of original parts (mm): %.5f'%e)
# 2. the return half mirrors the deploy half
XB={f:B.xf(f) for f in range(1,206)};e=max(np.abs(XB[f][b]-XB[206-f][b]).max() for f in range(118,206) for b in B.objs);print('mirror error (mm): %.5f'%e);res['mirror_err_mm']=float(e)
# 3. plan vs file
if len(sys.argv)>3:
    Pm=pickle.load(open(sys.argv[3],'rb'));e=max(np.abs(Pm['Xn'][f][b]-XB[f][b]).max() for f in range(1,89) for b in orig);print('file vs plan (mm): %.5f'%e);res['file_vs_plan_mm']=float(e)
# 4. clashes between original parts only (members are judged separately)
def meshes(R,pred):
    out={}
    for bn in R.objs:
        l=[(n,v,t) for n,v,t in R.bm[bn] if pred(n)]
        if l: out[bn]=trimesh.Trimesh(np.vstack([v for _,v,_ in l]),np.vstack([t+k for (_,v,t),k in zip(l,np.cumsum([0]+[len(v) for _,v,_ in l][:-1]))]),process=False)
    return out
def clash(R,X,fs,th=1.0):
    ms=meshes(R,lambda n:not mem(n));cm=trimesh.collision.CollisionManager()
    for b,m in ms.items(): cm.add_object(b,m)
    tot=collections.defaultdict(lambda:[0,0.0]);ds=0;pf={}
    for f in fs:
        for b in ms: cm.set_transform(b,X[f][b])
        hit,data=cm.in_collision_internal(return_data=True);dep=collections.defaultdict(float)
        for c in data:
            k=tuple(sorted(c.names));dep[k]=max(dep[k],c.depth)
        dep={k:v for k,v in dep.items() if v>=th};pf[f]=len(dep)
        for k,v in dep.items(): tot[k][0]+=1;tot[k][1]=max(tot[k][1],v);ds+=v
    return dict(pairs=len(tot),pair_frames=sum(v[0] for v in tot.values()),depth_sum=round(ds),F1=pf[1],F88=pf[88],worst=sorted([(round(v[1]),v[0],k) for k,v in tot.items()],reverse=True)[:8])
fs=list(range(1,89,3))+[88];XA={f:A.xf(f) for f in fs}
for nm,R,X in (('source',A,XA),('jointed',B,XB)):
    c=clash(R,X,fs);res['clash_'+nm]={k:v for k,v in c.items() if k!='worst'};print(nm,{k:v for k,v in c.items() if k!='worst'});print('   worst',[(d,n,R.bm[k[0]][0][0][:14],R.bm[k[1]][0][0][:14]) for d,n,k in c['worst'][:6]])
# 5. lowest point on every frame, members included
def minz(R,X): return min((np.c_[v,np.ones(len(v))]@X[bn].T)[:,2].min() for bn in R.objs for _,v,_ in R.bm[bn])
z=[minz(B,XB[f]) for f in range(1,206)];print('lowest point over 205 frames: min %.2f (f%d) max %.2f | frames below -0.5 mm: %d'%(min(z),int(np.argmin(z))+1,max(z),sum(1 for x in z if x<-0.5)));res['lowest_min_mm']=float(min(z));res['lowest_max_mm']=float(max(z));res['frames_below_ground']=int(sum(1 for x in z if x<-0.5))
# 6. core envelope at F1 with members
P=np.vstack([(np.c_[v,np.ones(len(v))]@XB[1][bn].T)[:,:3] for bn in B.objs for _,v,_ in B.bm[bn]]);r=np.linalg.norm(P-[0,0,175.],axis=1).max();P0=np.vstack([(np.c_[v,np.ones(len(v))]@A.xf(1)[bn].T)[:,:3] for bn in A.objs for _,v,_ in A.bm[bn]]);r0=np.linalg.norm(P0-[0,0,175.],axis=1).max()
print('core radius at F1: source %.1f, jointed with members %.1f; width %.1f / %.1f'%(r0,r,np.ptp(P0,axis=0).max(),np.ptp(P,axis=0).max()));res['core_radius_src']=float(r0);res['core_radius_new']=float(r)
# 7. bones / rigid bodies / scale
res['bones']=len(B.bones);res['mesh_bones']=len(B.objs);res['scale_keys_not_one']=int(sum(1 for n,b in B.bones.items() if np.abs(b['scl']-1).max()>1e-6));print('bones',res['bones'],'mesh bones',res['mesh_bones'],'bones with scale keys',res['scale_keys_not_one'])
json.dump(res,open(sys.argv[2].replace('.pkl','-verify.json'),'w'),indent=1)
