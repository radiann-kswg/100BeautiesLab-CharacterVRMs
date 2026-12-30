"""plan.py（Blender の衝突計算）へ渡す部品と姿勢を書き出す"""
from rig import *
import pickle
fr=np.arange(103)/24.; it=[]
for n in KEEP:
    ps=SRC.g["meshes"][n["mesh"]]["primitives"]; v=[];f=[];o=0
    for p in ps: x=SRC.array(p["attributes"]["POSITION"])*1000; v.append(x); f.append(SRC.array(p["indices"]).reshape(-1,3).astype(int)+o); o+=len(x)
    q=held(n["name"],"rotation",fr,n.get("rotation",[0,0,0,1])); t=held(n["name"],"translation",fr,n.get("translation",[0,0,0]))*1000
    it.append((n["name"],np.vstack(v),np.vstack(f),Ro.from_quat(q).as_matrix(),t))
ix=np.maximum(0,np.searchsorted(TC,fr+1e-7,"right")-1)
for nm,(v,f),t,R in spokes(): it.append((nm,v,np.vstack(list(f.values())),np.tile(R,(103,1,1)),t[ix]))
pl=[]
for nm,kind,k,f,c,R,fin,ap in plates():
    M=plate(kind,k,f); v,fs=M.done(c); m=Mesh(); solid(m,f,(0,1,0,1),.16,[(RI+(.35 if kind=="coil" else 0),.12),(RO,.1)],0,0,0,5 if kind=="keel" else 16)
    st=None
    if kind=="hull" and k in(2,3):
        s=1 if "R" in nm[4:] else -1; S,B,T=strut(s,k-2); a,b=S.done(C); m.add(a,np.vstack(list(b.values())),0); M.add(a,np.vstack(list(b.values())),0)
        X=Mesh(); cyl(X,B,B+[0,0,LEN],TR[0],0,12); a,b=X.done(C); m.add(a,b[0],0); M.add(a,b[0],0)
    if kind=="hull" and k==1:
        s=1 if "R" in nm[4:] else -1; S=Mesh(); box(S,(min(s*108,s*168),-40,155),(max(s*108,s*168),-28,162),ST,1.2); a,b=S.done(C)
        for X in(m,M): X.add(a,b[ST],ST)
    cv,cf=m.done(c); v,fs=M.done(c)
    pl.append(dict(name=nm,kind=kind,k=k,c=C+c,R=np.array(R),fin=np.array(fin,float),ap=np.array(ap,float),cv=cv,cf=np.vstack(list(cf.values())),v=v,f=np.vstack(list(fs.values()))))
pickle.dump((it,pl),open("plan.pkl","wb")); print(len(it),"inner parts",sum(len(x[2]) for x in it),"tris;",len(pl),"plates")
