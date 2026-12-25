# (run inside build.py) joint members: bars + pins for links, rails + shoes for slides; ledger; data for the .blend
def boxm(c,u,e1,e2,dims):
    B=trimesh.creation.box(dims);Mx=np.eye(4);Mx[:3,0]=u;Mx[:3,1]=e1;Mx[:3,2]=e2;Mx[:3,3]=c;B.apply_transform(Mx);return B
def cyl(c,n,r,h):
    Cy=trimesh.creation.cylinder(radius=r,height=h,sections=16);z=np.array([0,0,1.]);v=np.cross(z,n);s=np.linalg.norm(v)
    Rm=np.eye(3) if s<1e-9 else Ro.from_rotvec(v/s*np.arctan2(s,z@n)).as_matrix()
    if s<1e-9 and z@n<0: Rm=np.diag([1,-1,-1.])
    Mx=np.eye(4);Mx[:3,:3]=Rm;Mx[:3,3]=c;Cy.apply_transform(Mx);return Cy
MEM=[];BARS=[];LED=[]
def static(name,bone,m): MEM.append(dict(name=name,bone=bone,m=m))
def place_rail(c,p,tag=''):
    d=d88[c]-d88[p];t=np.linalg.norm(d)
    if t<4: return None
    u=d/t;e1=np.cross(u,[0,0,1.]) if abs(u[2])<0.9 else np.cross(u,[1,0,0.]);e1/=np.linalg.norm(e1);e2=np.cross(u,e1)
    pc=S1[c];pp=S1[p];c2=np.c_[pc@e1,pc@e2];p2=np.c_[pp@e1,pp@e2];dd,ii=cKDTree(p2).query(c2);best=[]
    for i in np.argsort(dd)[:400:4]:
        if dd[i]>3 and best: break
        q2=(c2[i]+p2[ii[i]])/2;cc=pc[i]@u;ac=pp[ii[i]]@u
        for own in ('p','c'):
            lo,hi=(min(ac,cc)-4,max(ac,cc+t)+4) if own=='p' else (min(cc,ac-t)-4,max(cc,ac)+4)
            ctr=q2[0]*e1+q2[1]*e2+u*(lo+hi)/2;rail=boxm(ctr,u,e1,e2,(hi-lo,6,6));ob=p if own=='p' else c
            r88=rail.copy();r88.apply_translation(d88[ob]);t1=third(rail,1,(c,p));t88=third(r88,88,(c,p));rad=np.linalg.norm(rail.vertices-C0,axis=1).max()
            best.append((t1*10+t88*3+(50 if rad>RC else 0)+0.05*(hi-lo)+dd[i],own,rail,q2,ac,cc,t1,t88,rad,hi-lo))
    best.sort(key=lambda b:b[0]);sc,own,rail,q2,ac,cc,t1,t88,rad,ln=best[0]
    sp=q2[0]*e1+q2[1]*e2+u*(cc if own=='p' else ac);shoe=boxm(sp,u,e1,e2,(10,13,13))
    static('Rail %s%s'%(lab(c),tag),p if own=='p' else c,rail);static('Shoe %s%s'%(lab(c),tag),c if own=='p' else p,shoe)
    return dict(dir=u.round(3).tolist(),travel=round(float(t),1),rail_on=lab(p if own=='p' else c),rail_len=round(float(ln)),hits_F1=t1,hits_F88=t88,at=(q2[0]*e1+q2[1]*e2+u*cc).round(0).tolist())
for c,p,k,o in L:
    row=dict(part=lab(c),bone=c,parent=lab(p) if p else None,joint=k)
    if k=='root': row.update(note='base of the tree; rides the ground rule',travel=[round(float(x),1) for x in d88[c]],window=list(o['win']))
    elif k in('para','crank'):
        j=JP[c];row.update(axis=j['n'].round(3).tolist(),angle=round(float(np.degrees(abs(j['th']))),1),link_len=round(j['L'],1),axial_slide=round(j['ax'],1),window=list(o['win']),chord=[round(float(x),1) for x in j['d']],pivots_parent=[b['pa'].round(0).tolist() for b in j['bars']],pivots_child=[b['pb'].round(0).tolist() for b in j['bars']],hits_F1=[b['t1'] for b in j['bars']],hits_F88=[b['t88'] for b in j['bars']])
        for i,b in enumerate(j['bars']):
            nm='Link %s %d'%(lab(c),i);m=bar(b['pa'],b['pb'],j['n'],w=11,t=5,e=6)
            Xb={f:T(b['pa']+D[p][f])@np.block([[Ro.from_rotvec(j['n']*j['th']*prog(o['win'],f)).as_matrix(),np.zeros((3,1))],[np.zeros((1,3)),np.ones((1,1))]])@T(-b['pa']) for f in F}
            # the far pin must stay on the child (apart from the axial slide of a crank hub)
            e=max(np.linalg.norm((Xb[f]@np.r_[b['pb'],1])[:3]-(b['pb']+D[c][f]-prog(o['win'],f)*j['ax']*j['n'])) for f in F);assert e<1e-6,(nm,e)
            BARS.append(dict(name=nm,parent=p,child=c,m=m,Xb=Xb,pa=b['pa'],n=j['n']))
            h=14+abs(j['ax']);static('Pin %s %da'%(lab(c),i),p,cyl(b['pa'],j['n'],3.2,14));static('Pin %s %db'%(lab(c),i),c,cyl(b['pb']+j['n']*j['ax']/2*0,j['n'],3.2,h))
    elif k=='slide':
        row.update(window=list(o['win']));r=place_rail(c,p);row.update(r if r else dict(travel=round(float(np.linalg.norm(d88[c]-d88[p])),1),note='travel under 4 mm: treated as a seated lock, no rail'))
    elif k=='wedge':
        row.update(twin=lab(o['twin']),note='stays centred between the mirror halves; progress tied to their spread');r=place_rail(c,p,' a');r2=place_rail(c,o['twin'],' b');row.update(r);row.update(rail2_on=r2['rail_on'],rail2_hits=[r2['hits_F1'],r2['hits_F88']])
    LED.append(row)
for s,(hb,bones) in SH.items():
    dsh=shf[s][88]-d88[hb];LED.append(dict(part='arm chain '+s,bone=s,parent=lab(hb),joint='slide',travel=round(float(np.linalg.norm(dsh)),1),dir=(dsh/np.linalg.norm(dsh)).round(3).tolist(),window=list(SHWIN),note='the four arm parts keep their own hinges (pauldron-carriage-forearm-plate); only the carrier now rides the torso half. No rail geometry yet.'))
# members vs third bodies over the motion
def mclash(fs):
    out=collections.Counter()
    for f in fs:
        mg=trimesh.collision.CollisionManager()
        for b in R.objs: mg.add_object(b,mesh(b,Xn[f][b]))
        for m in MEM:
            mm=m['m'].copy();mm.apply_transform(Xn[f][m['bone']]@np.linalg.inv(X1[m['bone']]))
            hit,names=mg.in_collision_single(mm,return_names=True);own=set()
            for c,p,k,o in L:
                if lab(c) in m['name']: own|={c,p,o.get('twin')}
            for n in names:
                if n not in own: out[m['name']]+=1;break
        for b in BARS:
            mm=b['m'].copy();mm.apply_transform(b['Xb'][f]);hit,names=mg.in_collision_single(mm,return_names=True)
            if [n for n in names if n not in (b['parent'],b['child'])]: out[b['name']]+=1
    return out
fsm=list(range(1,89,3));mc=mclash(fsm);print('members',len(MEM),'static +',len(BARS),'link bars; members touching a third part (frames of %d):'%len(fsm),dict(mc))
rad=max(np.linalg.norm(m['m'].vertices-C0,axis=1).max() for m in MEM+BARS);print('F1 max radius of members %.1f (core %.1f)'%(rad,RC))
json.dump(dict(ledger=LED,member_third_part_frames=dict(mc),frames_sampled=len(fsm)),open(out.replace('.pkl','.json'),'w'),ensure_ascii=False,indent=1)
# ---------- data for the .blend (armature space, metres) ----------
A,Ai,S,Si=R.A,R.Ai,R.S,R.Si
def dep(f): return f if f<=88 else (88 if f<118 else 206-f)
def sk(Xw): return Ai@Si@Xw@S@A
Pn={};Lnew={}
want={b:{f:sk(Xn[f][b])@R.bones[b]['rest'] for f in F} for b in BODY}
for s in SH: want[s]={f:sk(T(OFF[s][f]))@R.pose(f)[s] for f in F}
for f in F:
    Pc=R.pose(f);P={}
    for n in R.order:
        b=R.bones[n];base=b['rest'] if b['parent'] is None else P[b['parent']]@R.resti[b['parent']]@b['rest']
        if n in want: P[n]=want[n][f];Lm=np.linalg.inv(base)@P[n];assert np.abs(Lm[:3,:3]-R.local(n,f)[:3,:3]).max()<1e-5,(n,f);Lnew.setdefault(n,{})[f]=Lm[:3,3]
        else: P[n]=base@R.local(n,f)
    Pn[f]=P
    chk=max(np.abs(S@A@P[b]@R.resti[b]@Ai@Si-Xn[f][b]).max() for b in R.objs);assert chk<1e-5,(f,chk)
X88n=Xn[88]
plan=dict(loc={n:np.array([Lnew[n][dep(f)] for f in range(1,206)]) for n in Lnew},
 static=[dict(name=m['name'],bone=m['bone'],v=((np.c_[m['m'].vertices,np.ones(len(m['m'].vertices))]@(X88n[m['bone']]@np.linalg.inv(X1[m['bone']])).T)[:,:3]/1000),f=np.array(m['m'].faces)) for m in MEM],
 bars=[dict(name=b['name'],parent=b['parent'],head=(b['pa']+d88[b['parent']])/1000,n=b['n'],v=((np.c_[b['m'].vertices,np.ones(len(b['m'].vertices))]@b['Xb'][88].T)[:,:3]/1000),f=np.array(b['m'].faces),
   Sk=np.array([sk(b['Xb'][dep(f)]@np.linalg.inv(b['Xb'][88])) for f in range(1,206)]),Pp=np.array([Pn[dep(f)][b['parent']] for f in range(1,206)])) for b in BARS])
# rest pose must be the standing pose for the static members to sit right
print('rest == F88 check (max |X88 - I|):',max(np.abs(Xc[88][b]-np.eye(4)).max() for b in BODY))
pickle.dump(plan,open(out,'wb'));pickle.dump(dict(L=L,JP=JP,D=D,Xn=Xn,OFF=OFF),open(out.replace('.pkl','-motion.pkl'),'wb'))
for r in LED: print(r['part'][:18].ljust(18),str(r['parent'])[:14].ljust(14),r['joint'].ljust(6),{k:v for k,v in r.items() if k in('travel','angle','link_len','rail_on','rail_len','hits_F1','hits_F88','window','axial_slide')})
