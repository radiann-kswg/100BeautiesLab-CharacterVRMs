# closed solids for the chest halves (from the design GLB), side leaves cut off at x=CUT, reliefs for what they meet in the core pose
# usage: chest_build.py <out.pkl> <relief frames, e.g. 1 or 1,30> [q json]
import sys,json;out=sys.argv[1];FR=[int(x) for x in sys.argv[2].split(',')];qf=sys.argv[3] if len(sys.argv)>3 else 'bl/jnt/chest-q0.json';sys.argv=['x','0']
exec(open('bl/jnt/chest_motion.py').read())
import manifold3d as m3
Q=json.load(open(qf))['q'];CL,CS=1.2,.35;MX=np.diag([-1.,1,1])
g=trimesh.load('/mnt/project-files/unauthedlogica/7274-vrm/drive-study/glb/7274IS181-normal-design-v2.glb')
def src(n):
    Tm,gg=g.graph[n];m=g.geometry[gg].copy();m.apply_transform(Tm);v=m.vertices[:,[0,2,1]]*[1000,-1000,1000];f=m.faces if m.volume>0 else m.faces[:,::-1]
    u,i=np.unique(np.round(v,4),axis=0,return_inverse=True);f=i.ravel()[f];f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])];return m3.Manifold(m3.Mesh(u.astype('f'),f.astype('uint32')))
box=lambda x0,x1:m3.Manifold.cube([x1-x0,600,800]).translate([x0,-300,-50])
FRM=src('core frame');BR=src('breast1');BK=src('back plate1');print('source solids',[(n,s.status(),round(s.volume()/1000),[round(x) for x in s.bounding_box()]) for n,s in (('frame',FRM),('breast',BR),('back',BK))])
def tm(m): h=m.to_mesh();return np.array(h.vert_properties[:,:3],float),np.array(h.tri_verts,int)
def slabs(tri,c):
    e=tri[:,1]-tri[:,0];n=np.cross(e,tri[:,2]-tri[:,0]);a=np.linalg.norm(n,axis=1);tri=tri[a>1e-3];n=n[a>1e-3]/a[a>1e-3][:,None];res=[]
    for t,k in zip(tri,n):
        o=t.mean(0);d=t-o;L=np.linalg.norm(d,axis=1)[:,None];q=o+d*(1+c/np.maximum(L,1e-6));res.append(m3.Manifold.hull_points(np.vstack([q+k*c,q-k*c])))
    return res
def grow(m,c):
    v,f=tm(m);r=m3.Manifold.batch_boolean(slabs(v[f],c),m3.OpType.Add);r.num_tri();r=r+m;r.num_tri();return r
soup={b:M[b].vertices[M[b].faces] for b in REST}
def mv(m,X): return m.transform(X[:3,:4])
TH=float(__import__('os').environ.get('TH','4'))
# armour shells: the outer skin given TH mm of metal on the inside (the design solid limits it), so nested parts keep the hollow they had
def shell(kind,sol): m=st[kind];return m3.Manifold.batch_boolean(slabs(m.vertices[m.faces],TH),m3.OpType.Add)^sol
SF,SB,SK=shell('frame',FRM),shell('breast',BR),shell('back',BK)
P={'frame':SF^box(.3,400),'breast':SB^box(.3,CUT),'breast strip':SB^box(CUT+.6,400),'back':SK^box(.3,CUT),'back strip':SK^box(CUT+.6,400)}
for k in P: P[k]=P[k].simplify(.05);P[k].num_tri();print('shell',k,'pieces',[round(p.volume()/1000,1) for p in sorted(P[k].decompose(),key=lambda p:-p.volume()) if p.volume()>200])
vol0={k:m.volume()/1000 for k,m in P.items()}
XP={f:motion(Q,f) for f in FR+[88]}
# hidden overlaps between the new solids: the frame gives way to the breast and the back plate, the inner panel to nothing
def yield_to(a,b,f,c):
    D=np.linalg.inv(XP[f][a])@XP[f][b];t=mv(grow(P[b],c),D);t.num_tri();P[a]=P[a]-t;P[a].num_tri();print('yield',a,b,f,round(P[a].volume()/1000,1),flush=True)
for f in [88]+FR:
    for b in ('breast','breast strip','back','back strip'): yield_to('frame',b,f,CS if f==88 else CL)
for f in FR: yield_to('breast','breast strip',f,.6);yield_to('back','back strip',f,.6)
for k in P:
    lo,hi=np.array(P[k].bounding_box()[:3])-3,np.array(P[k].bounding_box()[3:])+3;S_=[];by={}
    for f in FR+([] if os.environ.get('NO88') else [88]):
        for b,t in soup.items():
            w=t@bgX(Q,b,f)[:3,:3].T+bgX(Q,b,f)[:3,3];n=0
            for W in (w,w@MX):
                I=np.linalg.inv(XP[f][k]);l=W@I[:3,:3].T+I[:3,3];s=l[np.all(l.max(1)>lo,1)&np.all(l.min(1)<hi,1)]
                if len(s): S_+=slabs(s,CS if f==88 else CL);n+=len(s)
            if n: by[(lab(b),f)]=n
    if k=='frame' and os.environ.get('PATHF'):
        for f in [int(x) for x in os.environ['PATHF'].split(',')]:
            Y=motion(Q,f)['frame'];I=np.linalg.inv(Y)
            for b in ('Guide010','Guide001','Guide000','Guide011','Guide012'):
                w=soup[b]@bgX(Q,b,f)[:3,:3].T+bgX(Q,b,f)[:3,3]
                for W in (w,w@MX):
                    l=W@I[:3,:3].T+I[:3,3];s=l[np.all(l.max(1)>lo,1)&np.all(l.min(1)<hi,1)]
                    if len(s): S_+=slabs(s,.8)
    if S_: tl=m3.Manifold.batch_boolean(S_,m3.OpType.Add);tl.num_tri();P[k]=P[k]-tl;P[k].num_tri()
    pcs=sorted(P[k].decompose(),key=lambda p:-p.volume());P[k]=m3.Manifold.batch_boolean([p for p in pcs if p.volume()>float(__import__('os').environ.get('MINV','1500'))],m3.OpType.Add).simplify(float(os.environ.get('SIMP','.15')));v,f=tm(P[k]);print(k,'volume %.0f -> %.0f cm3'%(vol0[k],P[k].volume()/1000),'pieces',[round(p.volume()/1000,1) for p in pcs[:9]],'tris',len(f),'bounds',v.min(0).round().tolist(),v.max(0).round().tolist())
pickle.dump(dict(parts={k:tm(m) for k,m in P.items()},K=K,CUT=CUT,frames=FR),open(out,'wb'))
