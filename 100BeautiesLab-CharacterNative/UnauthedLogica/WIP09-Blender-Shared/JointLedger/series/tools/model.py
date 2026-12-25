# jointed transformation shared by the biped units.  Geometry is held in the standing pose (mm); D[b](f) moves it.
import sys,json,collections,numpy as np,trimesh;sys.path[:0]=['bl','bl/bi'];from fk import Rig;from geo import *
F=list(range(1,89))
class Bi:
    def __init__(s,u,cfg):
        s.u=u;s.c=c=cfg;R=s.R=Rig('bl/u12/rig%s.pkl'%u);s.dz=cfg.get('dz',0.);s.X1,s.X88=R.xf(1),{b:T([0,0,-s.dz])@x for b,x in R.xf(88).items()};s.par={b:R.bones[b]['parent'] for b in R.objs}
        s.obj={};s.body={}          # body -> list of (object name, tri soup in the standing pose);  body -> source bone
        for b in R.objs: s.obj[b]=[(n,ap(s.X88[b],np.asarray(v))[np.asarray(t)]) for n,v,t in R.bm[b]];s.body[b]=b
        for b in s.obj: s.obj[b]=[(n,x) for n,x in s.obj[b] if 'badge' not in n]      # 2026-12-24: the black shoulder plates (and their old digits) are removed
        lab=lambda b:' '.join(n for n,_ in s.obj[b]).replace('V2_','').replace('LTI_','')
        s.lab={b:s.obj[b][0][0].replace('V2_','').replace('LTI_','') for b in s.obj}
        f=lambda k,p=None:[b for b in s.obj if k in lab(b) and (p is None or s.par[b]==p)]
        s.g=g=dict(helmet=f('helmet'),visor=f('visor'),ant=f('open frame','head'),neck=f('neck','neck'),railT=f('rail top'),railB=f('rail bottom'),frame=f('core frame'),door=f('door','chest'),disp=f('breast display'),
          side=f('side shell'),vent=f('vents'),backA=f('back shell A'),backB=f('back shell B'),pelvis=[b for b in s.obj if s.par[b]=='hips' or s.lab[b].startswith('common CL')])
        for i,S_ in enumerate(('left','right')):
            k='LR'[i];on=lambda *p:[b for b in s.obj if s.par[b] in [S_+q for q in p]]
            g['cap'+k]=on('Shoulder');g['uarm'+k]=on('UpperArm');fa=on('LowerArm');g['fore'+k]=[b for b in fa if 'forearm' in lab(b)];g['elb'+k]=[b for b in fa if 'forearm' not in lab(b)];g['hand'+k]=on('Hand')
            g['hip'+k]=on('UpperLeg');foot=on('Foot')+[b for b in on('LowerLeg') if 'output ring' in lab(b)];g['foot'+k]=foot;g['shin'+k]=[b for b in on('LowerLeg') if b not in foot]
        s.tz=(s.X1[g['frame'][0]]@np.linalg.inv(s.X88[g['frame'][0]]))[2,3]
        s.rel={b:(s.X1[b]@np.linalg.inv(s.X88[b]))[:3,3]-[0,0,s.tz] for b in s.obj}
        used=sum(g.values(),[]);s.rest=[b for b in s.obj if b not in used]
        s.kind={};s.bpar={};s.bhead={};s.links=[];s.sol={};s.slide=set()
    # ---- geometry edits
    def bnd(s,bs): P=np.vstack([t.reshape(-1,3) for b in bs for _,t in s.obj[b]]);return P.min(0),P.max(0)
    def carve(s,bs,planes,new=None,drop=False):
        for b in bs:
            for i,(n,t) in enumerate(s.obj[b]):
                k,r=cut(t,planes)
                if not len(r): continue
                s.obj[b][i]=(n,k)
                if new and len(r): s.obj.setdefault(new,[]).append((n,r));s.body[new]=b
        if s.sol:
            q=poly(planes)
            for b in bs:
                for i,(n,m) in enumerate(s.sol.get(b,[])):
                    k=m-q;r=m^q
                    if r.volume()<.5: continue
                    s.sol[b][i]=(n,k)
                    if new: s.sol.setdefault(new,[]).append((n,r));s.obj.setdefault(new,[]);s.body[new]=b
    def pts(s,b,key): return np.vstack([t.reshape(-1,3) for n,t in s.obj[b] if key in n and not n.startswith('LTI')])
    def shell(s,b,key,c,t,replace=True,open_=None,P=None):
        """closed armour (thickness t, open towards c) from the convex hull of the part"""
        P=s.pts(b,key) if P is None else P;H=hullm(P);nm=[n for n,_ in s.obj[b] if key in n and not n.startswith('LTI')][0];H=shrink(H,P,c,.2) if any(key in n and n.startswith('LTI') for n,_ in s.obj[b]) else H
        H=hollow(H,P,c,t,open_)
        s.sol.setdefault(b,[]).append((nm,H))
        if replace: s.obj[b]=[(n,x) for n,x in s.obj[b] if not (key in n and not n.startswith('LTI'))]
        return P
def hollow(H,P,c,t,open_=None):
        if t:
            I=shrink(H,P,c,t)
            if open_ is not None:
                Q=mt(I)[0]
                for v in (open_ if np.ndim(open_)>1 else [open_]):        # opening: the inner outline near that end, pushed out
                    ax=int(np.argmax(np.abs(v)));sg=np.sign(v[ax]);e=(Q[:,ax]*sg).max();q=Q[Q[:,ax]*sg>e-6];oa=[i for i in range(3) if i!=ax];pl=[]
                    for n,d in prism(q[:,oa],-.5,-1e4,1e4)[:-2]: N=np.zeros(3);N[oa]=n[:2];pl.append((N,d))
                    N=np.zeros(3);N[ax]=-sg;pl.append((N,-(e-5)));I=I+(poly(pl)^poly([(tuple(-N),e+60)]))
            H=H-I
        return H
class Bi(Bi):
    def crumbs(s):
        """cutting leaves specks of a few triangles of parts that now sit inside the armour: drop them"""
        for b,l in s.obj.items():
            if b in s.R.objs:
                o={n:np.ptp(np.asarray(v),axis=0).max() for n,v,_ in s.R.bm[b]};s.obj[b]=[(n,q) for n,q in l if not(n in o and len(q) and np.ptp(q.reshape(-1,3),axis=0).max()<min(3.,.5*o[n]*(1 if o[n]>1 else 1000)))]
    def bake(s):
        s.crumbs()
        for b,l in s.sol.items():
            for i,(n,m) in enumerate(l):
                if m.volume()<20: continue
                v,f=mt(m);nm='Armour %s %s%s'%(n.replace('V2_',''),b.replace('Guide','G'),'' if i==0 else ' %d'%i);s.obj.setdefault(b,[]).append((nm,soup(v,f)));s.kind[b,nm]='='+n
    def area(s,b): return sum(np.linalg.norm(np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]),axis=1).sum()/2 for _,t in s.obj[b])
    # ---- collisions
    def cm(s,skip=()):
        """armour and joint members of a body are separate collision objects: b, b+'#'"""
        s.C=trimesh.collision.CollisionManager();s.cb=[]
        for b,l in s.obj.items():
            if b in skip: continue
            for tag in('','#'):
                q=[x for n,x in l if (s.kind.get((b,n),'=')[0]!='=')==(tag=='#')]
                if not q: continue
                t=np.vstack(q);v,fa=unsoup(t)
                if len(fa): s.C.add_object(b+tag,trimesh.Trimesh(v,fa,process=False));s.cb.append(b+tag)
    def hits(s,D,th=.3,members=True):
        for b in s.cb: s.C.set_transform(b,D[b.rstrip('#')])
        _,data=s.C.in_collision_internal(return_data=True);dep=collections.defaultdict(float)
        for c in data:
            k=tuple(sorted(c.names))
            if k[0].rstrip('#')==k[1].rstrip('#') or ('#' in k[0]+k[1] and frozenset(x.rstrip('#') for x in k) in s.slide) or (not members and '#' in k[0]+k[1]): continue
            dep[k]=max(dep[k],c.depth)
        return {k:v for k,v in dep.items() if v>=th}
    # ---- members
    def mem(s,body,name,m,kind='Rail'):
        """a joint part, drawn in the standing pose, that belongs to a body"""
        nm='%s %s'%(kind,name);s.obj.setdefault(body,[]).append((nm,soup(m.vertices,m.faces)));s.kind[body,nm]=kind
    def link(s,name,A,pA,B,pB,L,hint,r=3.5,par='chest'):
        """two bars and an elbow between a ball on body A and a ball on body B; hint = side the elbow points to (in A's frame)"""
        s.links.append(dict(n=name,A=A,pA=np.array(pA,float),B=B,pB=np.array(pB,float),L=L,h=np.array(hint,float)));l=s.links[-1]
        M=s.linkpose(l,{b:np.eye(4) for b in (A,B)});l['R0']=M
        for k,(m,q) in enumerate(zip(M,('upper','fore'))):
            b='Link %s %s'%(name,q);s.obj[b]=[];s.bpar[b]=par if k==0 else 'Link %s upper'%name;s.bhead[b]=m[:3,3]
            c=cy((0,0,0),(L[k],0,0),r,12).apply_transform(m);s.mem(b,'%s %s'%(name,q),c,'Link')
        e=cy((0,0,-r*1.7),(0,0,r*1.7),r*1.5,14).apply_transform(M[1]);s.mem('Link %s upper'%name,'%s elbow'%name,e,'Pin')
        s.slide|={frozenset(x) for x in ((A,'Link %s upper'%name),(B,'Link %s fore'%name),('Link %s upper'%name,'Link %s fore'%name),(A,'Link %s fore'%name),(A,B))}
        for b,q in ((A,pA),(B,pB)): s.mem(b,'%s ball %s'%(name,'a' if b==A else 'b'),trimesh.creation.icosphere(subdivisions=2,radius=r*1.6).apply_translation(q),'Pin')
    def linkpose(s,l,D):
        A,B=ap(D[l['A']],l['pA']),ap(D[l['B']],l['pB']);L=l['L'];n=B-A;d=np.linalg.norm(n);l['d']=d
        if d>sum(L)-.2: raise ValueError('%s too short: %.1f > %.1f'%(l['n'],d,sum(L)))
        n/=d;x=(L[0]**2-L[1]**2+d*d)/(2*d);h=np.sqrt(max(L[0]**2-x*x,0));w=D[l['A']][:3,:3]@l['h'];w=w-(w@n)*n;w/=np.linalg.norm(w);e=A+n*x+w*h;nn=np.cross(n,w)
        def bs(o,p): X=(p-o)/np.linalg.norm(p-o);M=np.eye(4);M[:3,:3]=np.c_[X,np.cross(nn,X),nn];M[:3,3]=o;return M
        return bs(A,e),bs(e,B)
    def linkD(s,D):
        for l in s.links:
            for k,(m,q) in enumerate(zip(s.linkpose(l,D),('upper','fore'))): D['Link %s %s'%(l['n'],q)]=m@np.linalg.inv(l['R0'][k])
        return D
