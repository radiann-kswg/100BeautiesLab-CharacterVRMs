"""72TS4060 r12: GLB・VRM・検査用の parts.npz を書き出す"""
from rig import *
from copy import deepcopy
from retime import pack,digest,unpack,floats
OUT=Path(__file__).resolve().parent
Z=np.load("poses.npz"); s=SRC
g={k:deepcopy(s.g[k]) for k in("asset","materials","images","textures","samplers")}; g["asset"]["generator"]="72TS4060 r12 / spherical armour"
g.update(nodes=[dict(name=s.nodes[0]["name"],rotation=s.nodes[0]["rotation"])],meshes=[],buffers=[],bufferViews=[],accessors=[],scene=0,scenes=[dict(nodes=[0])])
w=build.Writer(g)
for im in g["images"]: im["bufferView"]=w.blob(s.view(im["bufferView"]))
clip=dict(name="CoreDeploy",channels=[],samplers=[]); g["animations"]=[clip]; clocks={}
def track(i,kind,t,x):
    key=np.asarray(t,"<f4").tobytes()
    if key not in clocks: clocks[key]=w.array(np.asarray(t).reshape(-1,1),limits=True)
    clip["channels"].append(dict(sampler=len(clip["samplers"]),target=dict(node=i,path=kind))); clip["samplers"].append(dict(input=clocks[key],output=w.array(x),interpolation="STEP"))
def node(name,prims,t0,q0,tr=(),extra=None):
    n=dict(name=name,translation=list(map(float,t0)),rotation=list(map(float,q0)),mesh=len(g["meshes"])); g["meshes"].append(dict(name=name,primitives=prims)); g["nodes"].append(n)
    for kind,t,x in tr: track(len(g["nodes"])-1,kind,t,x)
def prims(v,fs,uv=None):                       # 頂点は材質ごとに使う分だけ
    out=[]
    for m,f in sorted(fs.items()):
        u,i=np.unique(f,return_inverse=True); a=dict(POSITION=w.array(v[u]*.001,limits=True))
        if m==16: a["TEXCOORD_0"]=w.array(uv[u])
        out.append(dict(attributes=a,indices=w.array(i.reshape(-1,1),5125),material=int(m)))
    return out
for n in KEEP:
    ps=[]
    for p in s.g["meshes"][n["mesh"]]["primitives"]:
        ps.append(dict(attributes={k:w.array(s.array(i),limits=k=="POSITION") for k,i in p["attributes"].items()},indices=w.array(s.array(p["indices"]).reshape(-1,1),5125),material=p["material"]))
    tr=[(k,*MO[n["name"],k]) for k in("translation","rotation") if (n["name"],k) in MO]; d={k:x[0] for k,_,x in tr}
    node(n["name"],ps,d.get("translation",n.get("translation",[0,0,0])),d.get("rotation",n.get("rotation",[0,0,0,1])),tr)
for nm,(v,f),t,R in spokes(): q=Ro.from_matrix(R).as_quat(); node(nm,prims(v,f),t[0]*.001,q,[("translation",TC,t*.001)])
CK=np.r_[0.,np.arange(1,103)-.0625,204-(np.arange(102,0,-1)-.0625)]/24; CK=np.r_[CK,8.5]
rt=lambda x:np.concatenate([x,x[-2::-1],x[:1]])
def quats(R):
    q=Ro.from_matrix(R).as_quat()
    for i in range(1,len(q)):
        if q[i]@q[i-1]<0: q[i]*=-1
    return q
for nm,kind,k,f,c,_,_,_ in plates():
    M=plate(kind,k,f); side=1 if "R" in nm[4:] else -1
    if kind=="hull":
        S=Mesh()
        if k==1: box(S,(min(side*108,side*168),-40,155),(max(side*108,side*168),-28,162),ST,1.2)
        if k in(2,3): S,B,T=strut(side,k-2)
        if S.n:
            a,b=S.done(C)
            for m,x in b.items(): M.add(a,x,m)
    v,fs=M.done(); uv=v[:,:2]*[1/185,-1/185]+[.5,.716145814]; uv[:,1]=uv[:,1].clip(.623,.9); v=v-c
    p,R=Z[nm+"_p"],Z[nm+"_R"]; q=quats(R); node("Armor__"+nm,prims(v,fs,uv),p[0]*.001,q[0],[("translation",CK,rt(p)*.001),("rotation",CK,rt(q))])
    if kind=="hull" and k in(2,3):
        base=np.einsum("nij,j->ni",R,B-C-c)+p; F0=base[-1]; d=T-F0; Dn=np.linalg.norm(d); u=np.clip((np.arange(103)-93.5)/7.5,0,1); u=u*u*(3-2*u); full=between((0,0,1),d); rv=Ro.from_matrix(full).as_rotvec()
        assert np.abs(base[94:]-F0).max()<.01,(nm,np.abs(base[93:]-F0).max(1)); step=(Dn-LEN)/5; assert step<LEN-8,step
        for i in range(6):
            Q=Ro.from_matrix(R)*Ro.from_rotvec(np.outer(u,rv)); ax=Q.apply([0,0,1.]); pos=base+ax*(u*step*i)[:,None]; X=Mesh(); tube(X,2.+.02*i,LEN-.02*(5-i),TR[i],[ST,MI,ST,MI,ST,GO][i],20); 
            if i==0: cyl(X,(0,0,.9),(0,0,2.6),2.8,GO,14,.2)
            if i==5: cyl(X,(-3.8,0,LEN),(3.8,0,LEN),6.,RE,20,.8); cyl(X,(-4.6,0,LEN),(4.6,0,LEN),2.6,GO,14,.3)
            a,b=X.done(); q=Q.as_quat(); node(f"Strut{'LR'[side>0]}{k}__{i}",prims(a,b),pos[0]*.001,q[0],[("translation",CK,rt(pos)*.001),("rotation",CK,rt(q))])
from rods import rods
for nm,M,p,R in rods():
    v,fs=M.done(); q=R.as_quat()
    for i in range(1,len(q)):
        if q[i]@q[i-1]<0: q[i]*=-1
    node(nm,prims(v,fs),p[0]*.001,q[0],[("translation",CK,rt(p)*.001),("rotation",CK,rt(q))])
g["nodes"][0]["children"]=list(range(1,len(g["nodes"]))); g["buffers"]=[dict(byteLength=len(w.buf))]
raw=pack(g,w.buf); (OUT/"72TS4060-Armor-r12.glb").write_bytes(raw)
V=verify.File(OUT/"72TS4060-Armor-r12.glb"); mo=V.motion(); fr=np.arange(103)/24.; parts=[]; tri=0; low=9e9; hi=-9e9; rmax=0
for n in V.nodes[1:]:
    v=[];f=[];o=0
    for p in V.g["meshes"][n["mesh"]]["primitives"]: x=V.array(p["attributes"]["POSITION"])*1000.; v.append(x); f.append(V.array(p["indices"]).reshape(-1,3).astype(int)+o); o+=len(x)
    def H(k,d):
        if (n["name"],k) in mo: a,x=mo[n["name"],k]; return x[np.maximum(0,np.searchsorted(a,fr+1e-7,"right")-1)]
        return np.tile(n.get(k,d),(103,1))
    R=Ro.from_quat(H("rotation",[0,0,0,1])).as_matrix(); T=H("translation",[0,0,0])*1000; v=np.vstack(v); f=np.vstack(f); tri+=len(f); parts.append((n["name"],v,f,R,T))
    a=v@R[0].T+T[0]; rmax=max(rmax,np.linalg.norm(a-C,axis=1).max()); b=v@R[-1].T+T[-1]; low=min(low,b[:,2].min(),a[:,2].min()); hi=max(hi,b[:,2].max())
P=np.empty(len(parts),object); P[:]=parts; np.savez("parts.npz",parts=P)
print("GLB",digest(raw)[:12],len(raw)//1024,"KB nodes",len(V.nodes),"tris",tri,"closed radius %.4f height %.4f floor %.4f"%(rmax,hi,low))
