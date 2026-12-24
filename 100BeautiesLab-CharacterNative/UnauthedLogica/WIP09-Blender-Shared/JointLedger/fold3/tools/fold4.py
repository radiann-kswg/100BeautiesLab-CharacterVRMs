# Plan of the fold v3 (chest and back fold as well): full.py's motion -> bone keys, leaf bones, replaced shells, members.   usage: fold4.py <q.json> <out.pkl>
qf,outp=__import__('sys').argv[1:3]
import os;os.environ['FQ']=qf;os.environ['TK']='[77,83,81,86]';exec(open('bl/jnt/full4.py').read())
print('A',np.round(R.A,6).tolist());AMOV=lambda M_:Ai@M_
A,Ai,S,Si=R.A,R.Ai,R.S,R.Si
def sk(Xw): return Ai@Si@Xw@S@A
SIDE={'frame':0,'breast':0,'back':0};LEAF={'breast strip':('breast',cK['bh']),'back strip':('back',cK['kh'])}
Xn={};XL={}
for f in F:
    X,P=full(q,f)
    for k in PAIR:
        for i,b in enumerate(PAIR[k]): X[b]=(P[k] if i==0 else MX4@P[k]@MX4)@Xc[88][b]
    for k in LEAF:
        for i,s in enumerate('LR'): XL.setdefault((k,s),{})[f]=P[k] if i==0 else MX4@P[k]@MX4
    Xn[f]=X
e88=max(np.abs(Xn[88][b]-Xc[88][b]).max() for b in R.objs);NOCH=[b for b in R.objs if b not in CH and b not in LEGB];TB=set(sum([subtree(t['root']) for t in TURNS],[]));e1=max(np.abs(Xn[1][b]-Xc[1][b]).max() for b in NOCH if b not in TB);print('F88 max diff %.2e  F1 max diff of the untouched parts %.2e'%(e88,e1))
# ---- replaced meshes (rest frame of their bone)
def rst(b,v): Ii=np.linalg.inv(Xc[88][b]);return v@Ii[:3,:3].T+Ii[:3,3]
D=pickle.load(open(os.environ['PARTS'],'rb'))['parts'];REP={};M3=np.array([-1.,1,1])
for k in PAIR:
    v,t=D[k]
    for i,b in enumerate(PAIR[k]): REP[b]=(rst(b,v if i==0 else v*M3),t if i==0 else t[:,::-1])
# ---- shoulder link: wing -> bar -> elbow hinge -> bar -> pauldron (armlink4.py)
AJ=json.load(open('bl/jnt/armlink.json'));ARMP={s:[b for b in ARM if '%s.pauldron'%s in b][0] for s in 'LR'};tr=lambda M,p:M[:3,:3]@np.asarray(p,float)+M[:3,3]
AL={'B88':np.array(AJ['wing']),'A88':tr(Xc[88][ARMP['L']],AJ['arm'])};ball=lambda c,r:trimesh.creation.icosphere(subdivisions=2,radius=r).apply_translation(c)
def ik(A_,B_,hint,L):   # the elbow nearest to the planned one, exact bar lengths
    n=A_-B_;d=np.linalg.norm(n);n/=d;x=(L[0]**2-L[1]**2+d*d)/(2*d);h=np.sqrt(max(L[0]**2-x*x,0));u=hint-B_;u=u-(u@n)*n;u/=np.linalg.norm(u);return B_+n*x+u*h
def basis(o,p,nn): x=(p-o)/np.linalg.norm(p-o);z=nn-(nn@x)*x;z/=np.linalg.norm(z);M=np.eye(4);M[:3,:3]=np.c_[x,np.cross(z,x),z];M[:3,3]=o;return M
SHL={};CHL={};CJ=json.load(open('bl/jnt/chestlink.json'));CL={'B88':np.array(CJ['base']),'A88':np.array(CJ['arm'])}
for s in 'LR':
    g=1-2*'LR'.index(s);mi=np.array([g,1,1.]);aR=tr(np.linalg.inv(Xc[88][ARMP[s]]),AL['A88']*mi)
    for f in F:
        A_=tr(Xn[f][ARMP[s]],aR);W=XL[('breast strip',s)][f];B_=tr(W,AL['B88']*mi);e=ik(A_,B_,tr(W,np.array(AJ['E'][str(f)])*mi),AJ['L']);nn=np.cross(e-B_,A_-e);nn/=np.linalg.norm(nn)
        SHL[s,f]=(basis(B_,e,nn),basis(e,A_,nn));
        PF,PB=Xn[f][PAIR['frame']['LR'.index(s)]]@np.linalg.inv(Xc[88][PAIR['frame']['LR'.index(s)]]),Xn[f][PAIR['breast']['LR'.index(s)]]@np.linalg.inv(Xc[88][PAIR['breast']['LR'.index(s)]])
        A_=tr(PB,CL['A88']*mi);B_=tr(PF,CL['B88']*mi);e=ik(A_,B_,tr(PF,np.array(CJ['E'][str(f)])*mi),CJ['L']);nn=np.cross(e-B_,A_-e);nn/=np.linalg.norm(nn);CHL[s,f]=(basis(B_,e,nn),basis(e,A_,nn))
    print('shoulder',s,'min |cross|-free turn check',round(max(np.degrees(np.arccos(np.clip(SHL[s,f][k][:3,2]@SHL[s,f-1][k][:3,2],-1,1))) for f in F[1:] for k in(0,1)),1),'deg/frame of the hinge axis')
# ---- members, all in the standing pose (mm)
def cy(a,b,r,n=16): return trimesh.creation.cylinder(radius=r,segment=np.array([a,b],float),sections=n)
ST=[('Rail trunk column','Mast',cy((0,-22,262),(0,-22,124),4.5)),('Shoe trunk head','Mast',trimesh.creation.box((15,11,8)).apply_translation([0,-22,265])),('Rail trunk cross','Guide011',cy((0,-45,265),(0,-15,265),2.6)),('Shoe trunk sleeve','Guide022',cy((0,-22,225),(0,-22,258),6.2))]
for i,s in enumerate('LR'):
    g=1-2*i;fr,br,bk=(PAIR[k][i] for k in('frame','breast','back'))
    ST+=[('Rail %s chest lift'%s,fr,cy((g*36,-20,281),(g*36,-20,350),3)),('Shoe %s chest lift'%s,'Guide011',cy((g*36,-20,278),(g*36,-20,285),5)),('Pin %s chest ball 0'%s,fr,ball(CL['B88']*[g,1,1],3.8)),('Pin %s chest ball 1'%s,br,ball(CL['A88']*[g,1,1],3.8))]
    hd,ax,wh=LEG[s]
    ring=trimesh.creation.annulus(r_min=29.5,r_max=35,height=3,sections=48);ring.apply_transform(trimesh.transformations.rotation_matrix(np.pi/2,[0,1,0]));ring.apply_translation([g*114,8,150])
    ST+=[('Shoe %s axle ring'%s,hd,ring),('Rail %s wheel shaft'%s,wh,cy((g*130,8,150),(g*76,8,150),5)),
         ('Rail %s back step'%s,bk,cy((g*18,70,326),(g*18,34,326),3)),('Shoe %s back step'%s,fr,cy((g*18,44,326),(g*18,58,326),4.6)),
         ('Rail %s collar lift'%s,'Guide010',cy((g*28,-12,416),(g*28,-12,345),2.6)),('Shoe %s collar lift'%s,fr,cy((g*28,-12,400),(g*28,-12,407),5.5)),
         ('Pin %s shoulder ball 0'%s,'Leaf breast %s'%s,ball(AL['B88']*[g,1,1],4.2)),('Pin %s shoulder ball 1'%s,ARMP[s],ball(AL['A88']*[g,1,1],4.2))]
    for k,(p,hy) in LEAF.items():
        pb=PAIR[p][i];a=D[p][0];b_=D[k][0];za=a[np.abs(a[:,0]-cCUT)<1.5][:,2];zb=b_[np.abs(b_[:,0]-cCUT-.6)<1.5][:,2];z0,z1=max(za.min(),zb.min())+3,min(za.max(),zb.max())-3
        ST.append(('Pin %s %s hinge'%(s,p),pb,cy((g*cCUT,hy,z0),(g*cCUT,hy,z1),1.8)));LEAF[k]=(p,hy)
        XL[(k,s)]['kn']=cy((g*cCUT,hy,z0+.25*(z1-z0)),(g*cCUT,hy,z0+.75*(z1-z0)),3.2);print('hinge',s,p,'z %.0f-%.0f y %.1f'%(z0,z1,hy))
ST.append(('Shoe chain stub',PAIR['frame'][0],cy((1.2,-56.5,350.5),(1.2,-59.8,350.5),2.2)))
static=[]
for n,b,m in ST:
    if n!='Rail trunk column': static.append(dict(name=n,bone=b,v=(np.array(m.vertices) if b.startswith('Leaf') or b=='Mast' else rst(b,np.array(m.vertices)))/1000,f=np.array(m.faces)))
DROP=('Rail F0','Shoe F0','core frame','breast','back plate','collar','carry chain','Carrier0-1','Rail waist','Shoe waist');P0=pickle.load(open('bl/jnt/fold3-181.pkl','rb'))
keep=[m for m in P0['static'] if not any(k in m['name'] for k in DROP) or m['name'] in ('Rail waist lip','Shoe waist lip')];static+=keep
# ---- bone keys
def dep_(f): return f if f<=88 else (88 if f<118 else 206-f)
SH={'leftShoulder':[b for b in ARM if '.L.' in b],'rightShoulder':[b for b in ARM if '.R.' in b]}
want={b:{f:sk(Xn[f][b])@R.bones[b]['rest'] for f in F} for b in BODY}
for s in SH: want[s]={f:sk(T(OFFv[s][f]+(Xn[f][SH[s][0]]-Xv[f][SH[s][0]])[:3,3]))@R.pose(f)[s] for f in F}
Lloc={};Lq={};Ldev={}
for f in F:
    P={}
    for n in R.order:
        b=R.bones[n];base=b['rest'] if b['parent'] is None else P[b['parent']]@R.resti[b['parent']]@b['rest']
        if n in want:
            P[n]=want[n][f];Lm=np.linalg.inv(base)@P[n];Lloc.setdefault(n,{})[f]=Lm[:3,3];Lq.setdefault(n,{})[f]=Ro.from_matrix(Lm[:3,:3]).as_quat()[[3,0,1,2]];Ldev[n]=max(Ldev.get(n,0),float(np.abs(Lm[:3,:3]-R.local(n,f)[:3,:3]).max()))
        else: P[n]=base@R.local(n,f)
    chk=max(np.abs(S@A@P[b]@R.resti[b]@Ai@Si-Xn[f][b]).max() for b in R.objs);assert chk<1e-4,(f,chk)
Lq={n:v for n,v in Lq.items() if Ldev[n]>1e-5}
FR=range(1,206);bars=[b for b in P0['bars'] if 'core frame' not in b['name']]
for b in bars: print('kept bar',b['name'],b['parent'])
aL=lambda v:(np.c_[np.asarray(v)/1000,np.ones(len(v))]@Ai.T)[:,:3]
for (k,s),x in XL.items():
    p,hy=LEAF[k];pb=PAIR[p]['LR'.index(s)];g=1 if s=='L' else -1;v,t=D[k];kn=x['kn'];v=v if g>0 else v*M3;t=t if g>0 else t[:,::-1];zc=(v[:,2].min()+v[:,2].max())/2
    bars.append(dict(name='Leaf %s %s'%(p,s),like=pb,parent=pb,head=aL([[g*cCUT,hy,zc]])[0],n=(Ai[:3,:3]@np.array([0,0,1.])),v=aL(v),f=np.array(t),Pp=np.array([want[pb][dep_(f)] for f in FR]),Sk=np.array([sk(x[dep_(f)]) for f in FR])))
    static.append(dict(name='Shoe %s %s knuckle'%(s,p),bone='Leaf %s %s'%(p,s),v=aL(kn.vertices),f=np.array(kn.faces)))
LINKS=[]
for s in 'LR':
    fb=PAIR['frame']['LR'.index(s)];LINKS.append((SHL,s,AJ['L'],'%s shoulder'%s,'Leaf breast %s'%s,lambda f,s=s:XL[('breast strip',s)][f],None));LINKS.append((CHL,s,CJ['L'],'%s chest'%s,fb,None,fb))
for D_,s,LL,nm0,par0,Wf,pbone in LINKS:
    R0,R1=D_[s,88];w=lambda M,m:m.apply_transform(M);PS1=None
    for k,(R_,Ln,nm,par) in enumerate(((R0,LL[0],'Link %s upper'%nm0,par0),(R1,LL[1],'Link %s fore'%nm0,'Link %s upper'%nm0))):
        m=w(R_,trimesh.creation.cylinder(radius=2.5,segment=np.array([[0,0,0],[Ln,0,0.]]),sections=14));S_=np.array([sk(D_[s,dep_(f)][k]@np.linalg.inv(R_)) for f in FR])
        b_=dict(name=nm,parent=par,head=aL([R_[:3,3]])[0],n=Ai[:3,:3]@R_[:3,2],v=aL(m.vertices),f=np.array(m.faces),Sk=S_)
        if k: b_['PSk']=PS1
        elif pbone: b_['Pp']=np.array([want[pbone][dep_(f)] for f in FR])
        else: b_['PSk']=np.array([sk(Wf(dep_(f))) for f in FR])
        bars.append(b_);PS1=S_
    el=w(R1,trimesh.creation.cylinder(radius=3.6,segment=np.array([[0,0,-4.],[0,0,4.]]),sections=16));static.append(dict(name='Pin %s elbow'%nm0,bone='Link %s upper'%nm0,v=aL(el.vertices),f=np.array(el.faces)))
# the mast: slides up and down in pelvis B, the waist slides fore and aft on its head
def mastX(f): Pb=Xn[f]['Guide022']@np.linalg.inv(Xc[88]['Guide022']);W=Xn[f]['Guide011']@np.linalg.inv(Xc[88]['Guide011']);return Pb@T([0,0,(np.linalg.inv(Pb)@W)[2,3]])
MS={f:mastX(f) for f in F};mm=[m for m in ST if m[1]=='Mast'];col=mm[0][2]
bars.append(dict(name='Mast',geo='Rail trunk column',parent='Guide022',slide=True,head=aL([[0,-22,250]])[0],n=Ai[:3,:3]@np.array([0,0,1.]),v=aL(col.vertices),f=np.array(col.faces),Pp=np.array([want['Guide022'][dep_(f)] for f in FR]),Sk=np.array([sk(MS[dep_(f)]) for f in FR])))
# link bars kept from v2 (stay arm): the parent's pose changed with the new planting, their own hinge angles did not
for b in bars:
    if b['name'].startswith('Link stay'):
        old=b['Pp'];new=np.array([want[b['parent']][dep_(f)] for f in FR]);b['Sk']=np.array([n@np.linalg.inv(o)@s_ for n,o,s_ in zip(new,old,b['Sk'])]);b['Pp']=new
plan=dict(loc={n:np.array([Lloc[n][dep_(f)] for f in FR]) for n in Lloc},quat={n:np.array([Lq[n][dep_(f)] for f in FR]) for n in Lq},static=static,bars=bars,rep=REP)
pickle.dump(plan,open(outp,'wb'));pickle.dump(dict(Xn=Xn,XL={k:{f:x[f] for f in F} for k,x in XL.items()},q=q,K=cK,CUT=cCUT),open(outp.replace('.pkl','-motion.pkl'),'wb'));print('static',len(static),'bars',[b['name'] for b in bars])
