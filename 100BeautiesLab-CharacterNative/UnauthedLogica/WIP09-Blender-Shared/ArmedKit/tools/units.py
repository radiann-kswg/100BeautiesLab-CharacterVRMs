# units.py <num> <src> <out>: arms and running gear for the ten units that keep their own shoulders
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from legs import *
n,src,out=sys.argv[1:4];k=Kit(src);LL,LF='leftLowerLeg','leftFoot';FL,FP='leftForeLower','leftForePad'
ARM={'leftLowerArm','rightLowerArm','leftHand','rightHand','leftUpperArm','rightUpperArm'}
SPLAY=n in('00','11','27','112','273')
def arms(w=78,h=76,L=176,c=28,insert=True,vents=True,**kw):
    if SPLAY: w,kw=74,dict(kw,ox=16,tail=-62)
    k.dropwhere(lambda n,g:g[0] in ARM);z=k.P['leftLowerArm'][2,3]*1000;upper_arm(k,r=48,top=z+211);p=pod(k,w,h,L,48,c,**kw)
    if vents: p('side vents','Charcoal',join(*[prism([(-26,a),(-20,a),(20,a+18),(14,a+18)],w-1,w+2.5,'x') for a in(52,78,104)]),0)
    return p
def insert(p,cols,y=None,node='Cyan',dy=0):
    # brass lines and lamps on top of the pod: the inputs of the gate
    y=p.h if y is None else y;p('logic insert','Accent',box((-44,y-1,62),(44,y+4,150)),2)
    for i,x in enumerate(cols): p('circuit%d'%i,'Brass',box((x-4,y+3,74),(x+4,y+7,126)),1);p('node%d'%i,node,move(disc(6,y+3,y+8,1,20),frame((x,0,138),(0,0,1),(1,0,0))))
def rod(p,q,r,ch=1.2,seg=18):
    p,q=np.array(p,float),np.array(q,float);d=q-p;L=np.linalg.norm(d);u=np.cross(d,(0,0,1) if abs(d[2])<.9*L else (1,0,0));return move(disc(r,0,L,ch,seg),frame(p,u,np.cross(d/L,u/np.linalg.norm(u))))
def arc(cy,cz,r0,r1,a0,a1,x0,x1,m=20):
    t=np.radians(np.linspace(a0,a1,m));return prism([(cy+r1*math.cos(a),cz+r1*math.sin(a)) for a in t]+[(cy+r0*math.cos(a),cz+r0*math.sin(a)) for a in t[::-1]],x0,x1,'x')
def shell(cx,cy,r0,r1,z0,z1,a0,a1,t,m=10):
    # tapered armour petal: radius r0 at z0, r1 at z1, thickness t
    A=np.radians(np.linspace(a0,a1,m));ring=lambda r,z:np.array([(cx+(r+t)*math.cos(a),cy+(r+t)*math.sin(a),z) for a in A]+[(cx+r*math.cos(a),cy+r*math.sin(a),z) for a in A[::-1]]);return loft([ring(r0,z0),ring(r1,z1)])
def u00():
    # two inputs to a gate: two square guns per arm, each with the ring of an inverting output
    p=arms();insert(p,(-22,22))
    p('cradle','Steel',box((-70,-60,170),(70,44,196)),4)
    for i,x in enumerate((-36,36)):
        q=lambda w,h,c,a:np.c_[octa(w,h,c,x,-8),np.full(8,float(a))]
        p('gun%d'%i,'Accent',loft([q(27,34,9,180),q(27,34,9,300),q(23,30,8,308)]),2);p('gun%d band'%i,'Charcoal',loft([q(30,37,10,226),q(30,37,10,250)]),2)
        p('gun%d ring'%i,'Brass',on(tube(25,15,306,328,2,32),(x,-8,0)));p('gun%d bore'%i,'Glass',on(disc(15.4,300,316,.3,24),(x,-8,0)))
    for pre,b,cy in(('leftAft crawler',LL,245),('leftFore crawler',FL,-286)): side_crawler(k,pre,b,cy,[(36,82),(330,380)],half=88,h=196,links=(84,322),axle=(80,332),zmin=130)
def u06():
    # high-voltage open collector: three wide barrels through a stack of cooling plates
    p=arms();insert(p,(-24,0,24));p('cradle','Steel',box((-74,-56,170),(74,40,194)),4)
    for i,x in enumerate((-46,0,46)): barrel(p,'barrel%d'%i,x,-8,180,384,20,12.5);p('ring%d'%i,'Brass',on(tube(22.5,18,330,340,1,28),(x,-8,0)))
    p('cooling plates','Steel',join(*[prism(octa(77,40,14,0,-8),a,a+6) for a in range(206,322,16)]),1)
    W=[(-170,54,54),(-50,54,54),(70,54,54)]
    swing_arm(k,'left swing arms',LF,[((y+46,122),(y,54)) for y,_,_ in W],231,239);wheel_hub(k,'left wheel',LF,[(y,z,24) for y,z,_ in W],238)
    skirt(k,'left side armour',LF,[(-236,92),(-222,78),(120,78),(138,92),(138,140),(112,166),(-206,166),(-236,140)],243,251,bolt=[(y,z) for y in(-214,-110,0,116) for z in(94,150)])
    k.add('left side armour mount',LF,'Charcoal',join(*[box((226,y-14,108),(244,y+14,130)) for y in(-160,-40,80)]),2)
    k.add('left bow plate',LF,'Ceramic',prism([(-234,150),(-226,150),(-250,58),(-262,64)],78,226,'x'),2.5);k.add('left bow bolts',LF,'Steel',join(*[on(disc(4,-1,4,.8,6),(x,-251,92),'-y') for x in(96,152,208)]),0)
def u07():
    # buffers with no inversion: three heavy barrels without rings; the feet become low, wide tracked sledges
    p=arms();insert(p,(-24,0,24));p('cradle','Steel',box((-74,-62,170),(74,46,208)),5);p('cradle cheeks','Ceramic',join(box((-80,-66,186),(-71,10,286)),box((71,-66,186),(80,10,286))),2.5)
    for i,x in enumerate((-46,0,46)): barrel(p,'barrel%d'%i,x,-8,190,346,21,14,brake=False);p('collar%d'%i,'Charcoal',on(tube(23,17,300,358,3,28),(x,-8,0)));p('sleeve%d'%i,'Steel',on(tube(23,18,232,262,2,28),(x,-8,0)))
    k.dropwhere(lambda n,g:' sole' in n)
    W=[(-236,37,21)]+[(y,37,21) for y in(-171,-106,-41,24)]+[(92,37,21)];track(k,'left sledge',LF,W,[(16,144),(158,286)],sprocket=5,pitch=30,band=5,pad=11,grs=16,wx=5)
    k.add('left sledge frame',LF,'Steel',join(box((146,-214,28),(156,72,84)),box((60,-150,56),(240,20,84))),2)
    skirt(k,'left side skirt',LF,[(-262,66),(-250,58),(96,58),(122,72),(122,104),(-262,104)],297,305,bolt=[(y,82) for y in(-236,-130,-24,82)])
    k.add('left skirt mount',LF,'Charcoal',join(*[box((282,y-14,74),(299,y+14,96)) for y in(-190,-60,60)]),2)
    k.add('left tow hooks',LF,'Steel',join(*[on(tube(14,7,-5,5,1.5,20),(x,-292,92),'x') for x in(70,232)]),0)
def u11():
    # three inputs, one output: three feeds join into a single gun
    p=arms();insert(p,(-24,0,24));p('cradle','Steel',on(disc(66,170,192,4,40),(0,-6,0)))
    for i in range(3):
        a=math.radians(90+120*i);p('feed%d'%i,'Accent',on(disc(17,186,262,2,24),(36*math.cos(a),-6+36*math.sin(a),0)));p('feed%d band'%i,'Brass',on(tube(19.5,15,206,216,1,24),(36*math.cos(a),-6+36*math.sin(a),0)))
    p('junction','Charcoal',on(lathe([(0,248),(50,248),(58,254),(58,268),(34,300),(0,300)],40),(0,-6,0)));barrel(p,'main barrel',0,-6,294,404,27,17);p('main ring','Brass',on(tube(31,25,316,326,1.5,32),(0,-6,0)))
    def wheel_kit(pre,b,x,cy,s,mir):
        X=lambda a,c:tuple(sorted((x+s*a,x+s*c)))
        return (arc(cy,64,76,84,24,156,*X(-50,50)),arm_link((cy+52,168),(cy,64),17,14,*X(84,92)),prism([(cy-86,86),(cy-60,60),(cy+60,60),(cy+86,86),(cy+86,132),(cy+58,164),(cy-58,164),(cy-86,132)],*X(94,102),'x'),bolts([(x+s*101.5,cy+a,z) for a,z in((-70,92),(70,92),(-60,148),(60,148))],'x' if s>0 else '-x',4,3),on(disc(19,-1,7,1.5,24),(x+s*101,cy,96),'x' if s>0 else '-x'))
    for nm,mt,i,bv in(('mudguard','Ceramic',0,2),('swing arm','Steel',1,1.5),('side armour','Ceramic',2,3),('armour bolts','Steel',3,0),('armour boss','Brass',4,0)):
        k.add('left wheel '+nm,LF,mt,wheel_kit('l',LF,204,10,1,True)[i],bv)
        k.add('Middle wheel '+nm,'Third',mt,wheel_kit('m','Third',0,-211,1,False)[i] if i==0 else join(wheel_kit('m','Third',0,-211,1,False)[i],wheel_kit('m','Third',0,-211,-1,False)[i]),bv,mirror=False)
    k.add('left armour mount',LF,'Charcoal',box((276,-24,112),(300,40,136)),2);k.add('Middle armour mount','Third','Charcoal',join(box((72,-245,112),(96,-181,136)),box((-96,-245,112),(-72,-181,136))),2,mirror=False)
def u14():
    # Schmitt inputs with two thresholds: barrels that step down twice
    p=arms();insert(p,(-24,0,24));p('cradle','Steel',box((-74,-58,170),(74,42,198)),4)
    for i,x in enumerate((-46,0,46)):
        p('barrel%d'%i,'Accent',on(lathe([(9,190),(22,190),(22,256),(20,258),(17,258),(17,316),(15.5,318),(13,318),(13,386),(12,388),(9,388)],28,hole=True),(x,-8,0)));p('barrel%d bore'%i,'Glass',on(disc(9.3,190,374,.3,20),(x,-8,0)))
        p('step%d'%i,'Brass',join(on(tube(23.5,16,254,262,1,28),(x,-8,0)),on(tube(18.5,12,314,322,1,28),(x,-8,0))))
    # outriggers at the heel and beside the toe
    for i,(a,b) in enumerate((((176,44,96),(206,186,22)),((214,-20,96),(296,-96,22)))):
        k.add('left outrigger%d'%i,LF,'Steel',rod(a,b,13),0);m=np.array(a)*.45+np.array(b)*.55;k.add('left outrigger%d ram'%i,LF,'Brass',rod(np.array(b)*.62+np.array(a)*.38,b,9),0);k.add('left outrigger%d sleeve'%i,LF,'Charcoal',rod(a,m,18),0)
        k.add('left outrigger%d pad'%i,LF,'Charcoal',on(lathe([(0,0),(36,0),(38,3),(38,9),(24,17),(12,19),(0,19)],32),(b[0],b[1],0)),0);k.add('left outrigger%d ball'%i,LF,'Accent',on(dome(14,20,6),b),0)
    k.add('left outrigger yoke',LF,'Charcoal',join(box((150,20,74),(222,58,116)),box((196,-44,74),(236,10,116))),3)
    # paired drive wheels outside the ankle
    d,_=wheel(42,-17,17)
    for mt,m in d.items(): k.add('left outer wheel '+mt,LF,mt,move(m,frame((256,17,42),(0,1,0),(0,0,1))),0)
    k.add('left outer axle',LF,'Steel',on(disc(11,186,244,1.5,18),(0,17,42),'x'),0);k.add('left mudguard',LF,'Ceramic',arc(17,42,52,59,10,165,234,280),1.5);k.add('left mudguard stay',LF,'Steel',box((214,8,94),(262,26,103)),1.5)
def u20():
    # two four-input gates: keep the shields and hands, add a four-tube launcher above each shield; tracked feet
    U='leftUpperArm';z=970;x0=444
    q=lambda w,h,c,y:np.array([(x0+a,y,z+b) for a,b in octa(w,h,c)])
    k.add('left launcher',U,'Ceramic',loft([q(40,33,9,96),q(46,39,10,82),q(46,39,10,-196),q(43,36,9,-204)]),2.5);k.add('left launcher bezel',U,'Charcoal',loft([q(41,34,8,-202),q(41,34,8,-214)]),1.5);k.add('left launcher rear',U,'Charcoal',loft([q(34,27,8,94),q(30,23,7,108)]),1.5)
    P=[(x0+a,z+b) for a in(-20,20) for b in(-17,17)]
    k.add('left launcher tubes',U,'Accent',join(*[on(tube(15,11,0,26,1.2,24),(a,-206,b),'-y') for a,b in P]),0);k.add('left launcher bores',U,'Glass',join(*[on(disc(11.3,0,14,.3,20),(a,-206,b),'-y') for a,b in P]),0);k.add('left launcher ring',U,'Brass',join(*[on(tube(16.5,14,12,17,.8,24),(a,-206,b),'-y') for a,b in P]),0)
    k.add('left launcher mount',U,'Steel',join(on(disc(30,380,402,2.5,28),(0,-30,z),'x'),box((340,-58,z-26),(396,-4,z+26))),2);k.add('left launcher lines',U,'Brass',join(*[box((x0+45,-150+i*34,z-22),(x0+49,-136+i*34,z+22)) for i in range(4)]),1)
    k.dropwhere(lambda n,g:g[0] in('leftFoot','rightFoot') and('shoe' in n or 'sole' in n))
    W=[(-206,70,20)]+[(y,44,28) for y in(-150,-78,-6,66)]+[(128,84,30)];track(k,'left track',LF,W,[(112,192),(216,296)],sprocket=5,pitch=32,band=6,pad=12,grs=16,wx=6)
    k.add('left track frame',LF,'Steel',join(box((195,-190,36),(213,112,86)),box((150,-110,60),(258,30,84))),2);swing_arm(k,'left track links',LF,[((y+34,86),(y,44)) for y in(-150,-78,-6,66)],298,305,10,9)
    k.add('left track cover',LF,'Ceramic',prism([(-236,92),(-244,104),(-196,124),(60,124),(104,142),(164,142),(172,130),(108,130),(66,112),(-194,112)],108,300,'x'),2)
    skirt(k,'left track skirt',LF,[(-226,96),(-196,82),(70,82),(110,104),(166,112),(166,138),(104,138),(60,122),(-196,122)],307,314,bolt=[(y,102) for y in(-180,-90,0,60)])
def u27():
    # three-input NOR: three tubes in a triangle behind one ring
    p=arms();insert(p,(-24,0,24));p('cradle','Steel',on(disc(68,170,194,4,40),(0,-4,0)))
    for i in range(3): a=math.radians(90+120*i);barrel(p,'barrel%d'%i,36*math.cos(a),-4+36*math.sin(a),186,356,21,14.5,brake=False)
    p('common ring','Brass',on(tube(70,59,322,336,2.5,48),(0,-4,0)));p('ring clamp','Charcoal',on(tube(66,57,250,276,2.5,48),(0,-4,0)))
    # armoured hover skirts and rows of smoke tubes
    for i,(a0,a1) in enumerate(((-128,-52),(-42,42),(52,128))): k.add('left hover armour%d'%i,LF,'Ceramic',shell(235,10,124,112,70,146,a0,a1,8),2.5)
    k.add('left hover armour stays',LF,'Steel',join(*[rod((235+80*math.cos(a),10+80*math.sin(a),138),(235+118*math.cos(a),10+118*math.sin(a),122),8) for a in np.radians((-110,-70,-20,20,70,110))]),0)
    for i,(a0,a1) in enumerate(((-128,-52),(-42,42),(138,222))): k.add('Middle hover armour%d'%i,'Third','Ceramic',shell(0,-211,124,112,70,146,a0,a1,8),2.5,mirror=False)
    k.add('Middle hover armour stays','Third','Steel',join(*[rod((80*math.cos(a),-211+80*math.sin(a),138),(118*math.cos(a),-211+118*math.sin(a),122),8) for a in np.radians((-110,-70,-20,20,160,200))]),0,mirror=False)
    Y=[-34+30*i for i in range(4)];k.add('left smoke rack',LL,'Steel',prism([(284,356),(318,366),(318,392),(284,392)],-52,74,'y'),2);tubes(k,'left smoke tubes',LL,[(306,y,384) for y in Y],(.62,-.25,.74),12,48)
def u30():
    # one eight-input gate: four barrels to an arm, eight in all
    p=arms();insert(p,(-30,-10,10,30));p('cradle','Steel',box((-75,-48,170),(75,32,196)),4);p('cradle clamp','Charcoal',join(*[prism(octa(77,27,8,0,-8),a,a+12) for a in(222,300)]),2)
    for i,x in enumerate((-55.5,-18.5,18.5,55.5)): barrel(p,'barrel%d'%i,x,-8,180,382,14.5,9,brake=False);p('ring%d'%i,'Brass',on(tube(17,13,358,368,1,24),(x,-8,0)))
    for i,y in enumerate((-129,29)):
        k.add('left mudguards%d'%i,LF,'Ceramic',join(arc(y,61,70,77,14,166,13 if y<0 else 54,96),arc(y,61,70,77,14,166,130,212)),1.5)
    wheel_hub(k,'left wheel',LF,[(-129,61,34),(29,61,34)],207);swing_arm(k,'left wheel link',LF,[((-50,134),(-129,61)),((-50,134),(29,61))],214,221);k.add('left link pivot',LF,'Charcoal',on(disc(18,180,226,2,24),(0,-50,134),'x'),0);k.add('left link cap',LF,'Brass',on(disc(8,225,230,1,18),(0,-50,134),'x'),0)
    skirt(k,'left side armour',LF,[(-150,150),(48,150),(66,166),(66,204),(44,222),(-146,222),(-168,204),(-168,166)],224,232,bolt=[(y,z) for y in(-150,48) for z in(166,206)])
    k.add('left armour stay',LF,'Steel',join(*[box((180,y-10,146),(226,y+10,160)) for y in(-110,10)]),1.5)
def u112():
    # J and K inputs: two guns, one high and one low, and an edge that falls
    p=arms();insert(p,(-18,18));p('cradle','Steel',box((-56,-66,170),(56,66,196)),5)
    for i,(x,y,m) in enumerate(((-26,34,'Cyan'),(26,-22,'Brass'))): barrel(p,'gun%d'%i,x,y,186,372,24,15);p('gun%d lamp'%i,m,on(tube(27,22,286,298,1.5,32),(x,y,0)))
    p('gun bridge','Charcoal',prism([(-52,22),(-40,60),(-12,60),(52,-10),(52,-36),(38,-50),(12,-50),(-52,8)],232,256),2)
    p('falling edge','Accent',prism([(-72,10),(-72,150),(-98,196),(-126,290),(-118,176),(-104,60),(-90,24)],-7,7,'x'),2.2);p('edge clamp','Charcoal',box((-16,-84,24),(16,-68,140)),3)
    # rocker at each ankle: a wheel on one end, a pad on the other, one or the other on the ground
    for pre,b,cy,s in(('leftAft',LF,247,1),('leftFore',FP,-285,-1)):
        a=(cy-s*70,46);c=(cy,92.0);e=(cy+s*70,138);k.add(pre+' rocker',b,'Steel',arm_link(c,a,21,14,292,301),1.5);k.add(pre+' rocker tail',b,'Steel',arm_link(c,e,19,13,293,300),1.5);k.add(pre+' rocker pin',b,'Charcoal',on(disc(15,270,309,2,24),(0,)+c,'x'),0);k.add(pre+' rocker cap',b,'Brass',on(disc(8,308,313,1,18),(0,)+c,'x'),0)
        d,_=wheel(46,-19,19)
        for mt,m in d.items(): k.add(pre+' rocker wheel '+mt,b,mt,move(m,frame((324,)+a,(0,1,0),(0,0,1))),0)
        k.add(pre+' rocker pad',b,'Charcoal',on(lathe([(0,0),(34,0),(36,4),(36,12),(20,20),(0,20)],28),(324,e[0],e[1]-26)),0);k.add(pre+' rocker pad stem',b,'Accent',on(disc(9,-10,26,1.5,18),(324,)+e),0);k.add(pre+' rocker pad pin',b,'Steel',on(disc(10,296,334,1.5,18),(0,)+e,'x'),0)
def u273():
    # eight registers: four cells to an arm, all opened by one shared bar
    p=arms(vents=False,bezel=False);insert(p,(-24,0,24))
    q=lambda w,h,c,a:np.c_[octa(w,h,c),np.full(8,float(a))]
    p('cell block','Ceramic',loft([q(78,76,20,172),q(78,76,20,330),q(74,72,18,336)]),3);p('cell seam','Charcoal',loft([q(80,78,20,186),q(80,78,20,200)]),1.5);p('cell face','Charcoal',loft([q(71,69,17,334),q(71,69,17,342)]),1.5)
    for i,(x,y) in enumerate(((-34,33),(34,33),(-34,-33),(34,-33))): p('cell%d'%i,'Accent',loft([np.c_[octa(28,27,7,x,y),np.full(8,340.)],np.c_[octa(28,27,7,x,y),np.full(8,350.)]]),1.5);p('cell%d state'%i,('Brass','Cyan','Cyan','Brass')[i],box((x-17,y-6,349),(x+17,y+6,354)),1.2)
    p('shared bar','Steel',join(box((-86,-7,344),(86,7,360)),box((-90,-9,268),(-80,9,360)),box((80,-9,268),(90,9,360))),2)
    for pre,b,C in(('leftAft',LF,(203,329)),('leftFore',FP,(-329,-203))):
        m=sum(C)/2;k.add(pre+' mudguards',b,'Ceramic',join(*[arc(y,57,66,73,28,152,148,266) for y in C]),1.5);swing_arm(k,pre+' wheel links',b,[((m,138),(y,57)) for y in C],285,293);wheel_hub(k,pre+' wheel',b,[(y,57,26) for y in C],292)
        skirt(k,pre+' side skirt',b,[(m-112,128),(m+112,128),(m+118,118),(m+112,66),(m+92,46),(m-92,46),(m-112,66),(m-118,118)],321,329,bolt=[(m+a,118) for a in(-96,-32,32,96)]);k.add(pre+' skirt stay',b,'Steel',join(*[box((283,m+a-9,108),(323,m+a+9,124)) for a in(-84,84)]),1.5)
        k.add(pre+' link pivot',b,'Charcoal',on(disc(17,262,300,2,24),(0,m,138),'x'),0);k.add(pre+' link cap',b,'Brass',on(disc(8,299,304,1,18),(0,m,138),'x'),0)
        k.add(pre+' axles',b,'Steel',join(*[on(disc(10,255,290,1.5,16),(0,y,57),'x') for y in C]),0)
globals()['u'+n]()
if SPLAY: splay_arms(k)
elif n!='20': raise_arms(k)
typeplate(k,n)
k.save(out)
