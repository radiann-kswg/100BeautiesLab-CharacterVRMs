import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from gear import *
k=Kit(sys.argv[1]);out=sys.argv[2]
LB=[p+s for p in('left','right') for s in('UpperArm','LowerArm','Hand','UpperLeg','LowerLeg','Foot')]
gone=k.dropwhere(lambda n,g:g[0] in LB and ' hip' not in n);print('replaced',len(gone))
def leg(t,U,L,F,sg,hip,knee,foot=0):
    # sg -1 front, +1 rear; hip, knee: (y,z)
    n='left'+t;A=lambda nm,b,m,s,bev=0,**kw:k.add(n+' '+nm,b,m,s,bev,**kw);X=224;hy,hz=hip;ky,kz=knee
    u=np.array([hy-ky,hz-kz],float);LN=np.linalg.norm(u);u/=LN;ax=frame((X,ky,kz),(1,0,0),(0,sg*-u[1]*-1,sg*u[0]*-1) if 0 else np.cross((0,u[0],u[1]),(1,0,0)))  # local z runs up the thigh
    if ax[1,2]*u[0]+ax[2,2]*u[1]<0: ax=frame((X,ky,kz),(1,0,0),-ax[:3,1])
    fwd=1 if ax[1,1]*sg>0 else -1   # which way local y points: outward (away from the body)
    # thigh: one thick sleeve, collars, ball and rod
    A('thigh sleeve',U,'Ceramic',move(disc(45,40,LN-46,4,40),ax));A('thigh collar',U,'Steel',move(join(tube(51,40,LN-86,LN-62,2.5,40),tube(51,40,62,82,2.5,40)),ax));A('thigh ring',U,'Brass',move(tube(48,40,88,95,1.5,40),ax))
    A('knee ball',U,'Charcoal',on(dome(54,36,9),(X,ky,kz)));A('thigh yoke',U,'Charcoal',move(disc(38,LN-50,LN-8,3,32),ax))
    b0=ap(ax,[-40,fwd*34,LN-104]);b1=ap(ax,[-52,fwd*40,86]);d=b1-b0;R_=frame(b0,np.cross(d,(0,0,1)),np.cross(d,np.cross(d,(0,0,1))));
    if R_[:3,2]@d<0: R_=frame(b0,R_[:3,1],R_[:3,0])
    A('rod balls',U,'Steel',join(on(dome(17,24,6),b0),on(dome(14,24,6),b1)));A('rod',U,'Brass',move(disc(6.5,0,np.linalg.norm(d),1,20),R_));A('rod sleeve',U,'Accent',move(disc(10,12,np.linalg.norm(d)*.55,1.5,20),R_))
    # wedge over the hip, tall outside
    # the rear pair is lower and set back: the mantle swings through that space while docking
    zt=660 if sg>0 else 742;a0=-40 if sg>0 else -70;c=hy;a1=70
    W=[(238,610),(238,min(642,zt-20)),(336 if zt==742 else 322,zt),(390,zt),(390,568),(376,550),(298,596)]
    A('wedge',U,'Ceramic',prism(W,c+a0,c+a1,'y'),5);A('wedge cap',U,'Steel',prism([(342,zt-3),(384,zt-3),(384,zt+4),(348,zt+4)],c+a0+16,c+a1-16,'y'),2)
    A('wedge bracket',U,'Charcoal',prism([(c-22,hz-16),(c+22,hz-16),(c+34,634),(c-34 if sg<0 else c-26,634)],287,299,'x'),2);A('wedge bolts',U,'Steel',bolts([(390,c+y,z) for y in(a0+16,a1-16) for z in(596,zt-24)],'x',5.5,3))
    # shin: long hexagonal armour, open at the back for the thigh
    top=kz+100;o=sg;y0,y1=ky+o*96,ky-o*84      # outer face, inner face
    def hexa(w,t,b,tw,sh,bw): return [(X-tw,t),(X+tw,t),(X+w,t-sh),(X+w*.94,b+78),(X+bw,b),(X-bw,b),(X-w*.94,b+78),(X-w,t-sh)]
    r=lambda P,y:np.c_[np.array(P,float)[:,0],np.full(len(P),float(y)),np.array(P,float)[:,1]]
    H0,H1=hexa(94,top,84,58,78,62),hexa(80,top-14,96,50,72,52);sh=A('shin armour',L,'Ceramic',loft([r(H1,y0),r(H0,ky+o*66),r(H0,ky-o*50),r(H1,y1)]),4)
    q=math.atan2(u[1],u[0]);P=[(ky+61*math.cos(a),kz+61*math.sin(a)) for a in np.linspace(q+math.pi/2,q+3*math.pi/2,17)];e1=np.array([math.cos(q-math.pi/2),math.sin(q-math.pi/2)]);cc=np.array([ky,kz])
    P+=[tuple(cc+e1*(61+(90 if o>0 else 30))+u*330),tuple(cc-e1*(61+(30 if o>0 else 90))+u*330)];k.cut(sh,prism(P,X-60,X+60,'x'))
    # outer plate with the nested hexagon and the pointed key
    b=38;Pl=[(X-60,top+6),(X+60,top+6),(X+92,top-74),(X+80,b+72),(X,b),(X-80,b+72),(X-92,top-74)]
    f0,f1=y0+o*1,y0+o*17;pl=A('shin plate',L,'Ceramic',prism(Pl,min(f0,f1),max(f0,f1),'y'),3)
    mid=lambda s,dz=0:[(X+(x-X)*s,(z-(top+b)/2)*s+(top+b)/2+dz) for x,z in Pl]
    h1=mid(.70,6);k.cut(pl,prism(h1,min(y0+o*6,y0+o*40),max(y0+o*6,y0+o*40),'y'))
    yy=lambda a,c_:(min(y0+o*a,y0+o*c_),max(y0+o*a,y0+o*c_))
    A('recess floor',L,'Charcoal',prism(mid(.70,6),*yy(4,7.5),'y'));A('recess step',L,'Steel',prism(mid(.55,8),*yy(6,12),'y'),1.5);A('recess floor 2',L,'Glass',prism(mid(.46,9),*yy(11,13),'y'),0)
    kt,kb=(top+b)/2+(top-b)*.17,b+66;K=lambda w,s,y:r([(X-w,kt-s),(X+w,kt-s),(X+w,kb+54+s),(X,kb+s*2),(X-w,kb+54+s)],y)
    A('key',L,'Brass' if 0 else 'Ceramic',loft([K(19,0,y0+o*12),K(19,0,y0+o*20),K(6,10,y0+o*30)]),1.2)
    A('shin bolts',L,'Steel',bolts([(X+x,f1,z) for x in(-72,72) for z in(top-82,b+92)]+[(X+x,f1,top-10) for x in(-46,46)],'-y' if o<0 else 'y',5.5,3))
    A('knee hub',L,'Steel',join(on(disc(34,90,99,3),(X,ky,kz),'x'),on(disc(34,90,99,3),(X,ky,kz),'-x')));A('knee cap',L,'Brass',join(on(disc(14,99,104,2),(X,ky,kz),'x'),on(disc(14,99,104,2),(X,ky,kz),'-x')))
    # folded twin guns down the outer flank (they point ahead when the limb becomes an arm)
    gz=kz-34;A('gun breech',L,'Charcoal',box((X+84,ky-40,gz-62),(X+124,ky+40,gz)),6);A('gun cover',L,'Steel',box((X+122,ky-30,gz-52),(X+129,ky+30,gz-10)),2)
    g0=32;bl=gz-50
    A('gun barrels',L,'Accent',join(*[on(tube(14,9,g0+6,bl,1.5,24),(X+105,ky+y,0)) for y in(-21,21)]));A('gun muzzles',L,'Charcoal',join(*[on(tube(17.5,13,g0,g0+26,1.5,24),(X+105,ky+y,0)) for y in(-21,21)]));A('gun bores',L,'Glass',join(*[on(disc(9.4,g0+14,bl-20,.4,16),(X+105,ky+y,0)) for y in(-21,21)]))
    A('gun clamp',L,'Steel',box((X+84,ky-34,gz-104),(X+122,ky+34,gz-90)),3)
    # foot: ankle ball, shoe, cleats of a track shoe
    A('ankle',F,'Charcoal',on(disc(40,48,112,4,32),(X,ky,0)));Fo=lambda w,h,c,z:np.c_[octa(w,h,c)+[X,ky-o*6],np.full(8,float(z))]
    A('shoe',F,'Charcoal',loft([Fo(82,84,28,16),Fo(86,88,30,30),Fo(74,76,26,72)]),3);A('sole',F,'Steel',loft([Fo(80,82,27,8),Fo(80,82,27,17)]),1.5)
    A('sole cleats',F,'Charcoal',join(*[prism([(ky-o*6+y-8,9),(ky-o*6+y+8,9),(ky-o*6+y+5,0),(ky-o*6+y-5,0)],X-76,X+76,'x') for y in(-66,-33,0,33,66)]))
    if sg>0:  # recoil spade behind the rear feet
        A('spade blade',F,'Steel',prism([(ky+76,50),(ky+88,56),(ky+138,8),(ky+140,0),(ky+130,3)],X-70,X+70,'x'),2);A('spade ribs',F,'Charcoal',join(*[prism([(ky+72,60),(ky+90,60),(ky+126,24),(ky+110,28)],X+x-5,X+x+5,'x') for x in(-44,44)]),1.5)
        A('spade teeth',F,'Steel',join(*[prism([(ky+126,6),(ky+142,6),(ky+148,0),(ky+136,0)],X+x-9,X+x+9,'x') for x in(-52,0,52)]),1)
leg('Fore','leftUpperArm','leftLowerArm','leftHand',-1,(-135,547),(-280,245));leg('Aft','leftUpperLeg','leftLowerLeg','leftFoot',1,(135,547),(280,330))
nameplate(k,[('Лука',70,694),('АМ-ЛГ 7274ИС182',106,665),('ЛогическийРомантика',84,650),('Промышленность',62,638.5),('LogicheskiyRomantika Industry',84,627)],382,-205,bone='leftUpperArm')
k.save(out)
