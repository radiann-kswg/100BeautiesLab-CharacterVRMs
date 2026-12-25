import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from gear import *
k=Kit(sys.argv[1]);out=sys.argv[2]
ID=bpy.data.objects['leftAft ID Penchant']
gone=k.dropwhere(lambda n,g:(g==['leftLowerArm'] or g==['rightLowerArm'] or g==['leftHand'] or g==['rightHand'] or g in(['leftUpperArm'],['rightUpperArm']) or g in(['leftFoot'],['rightFoot'],['leftLowerLeg'],['rightLowerLeg'])) and 'Aft ID Penchant' not in n)
k.drop('left pauldron','ID plaque','ID Penchant');print('replaced',len(gone)+4)
# ---- shoulder: wedge, low inside and tall outside, with the nameplate on the front face
W=[(230,1100),(230,1150),(404,1236),(489,1236),(489,1030),(466,1012)]
wedge_shoulder(k,W,-166,150)
k.add('left wedge backing','leftShoulder','Charcoal',prism([(248,1088),(300,1120),(470,1060),(470,1004),(452,1000)],-120,112,'y'),3)
k.add('left wedge cap','leftShoulder','Steel',prism([(412,1232),(481,1232),(481,1241),(418,1241)],-128,112,'y'),2)
nameplate(k,[('Арит',104,1174),('АМ-ЛГ 7274ИС181',158,1134),('ЛогическийРомантика',118,1117),('Промышленность',88,1102),('LogicheskiyRomantika Industry',122,1086)],478,-166)
k.add('left wedge bolts','leftShoulder','Steel',bolts([(489,-128,1056),(489,-128,1208),(489,112,1056),(489,112,1208)],'x',6,3))
# ---- upper arm: one thick sleeve that drops into the pod
upper_arm(k)
# ---- gun pod
F=pod_frame(k);B='leftLowerArm';H='leftHand'
def p(name,mat,m,bev=0,bone=B,**kw): return k.add('left '+name,bone,mat,move(m,F),bev,**kw)
def oct_ring(w,h,c,a,c2=None): return np.c_[octa(w,h,c,c2=c2),np.full(8,float(a))]
body=p('pod','Ceramic',loft([oct_ring(88,74,32,-86),oct_ring(97,84,36,-70),oct_ring(97,84,36,268),oct_ring(92,79,34,292)]),4)
k.cut(body,move(slot_tool(),F));k.cut(body,move(box((-17,72,74),(17,120,128)),F))
p('pod slit','Glass',box((-16,66,75),(16,74,127)))
p('pod slot liner','Charcoal',prism([(61*math.cos(q),61*math.sin(q)) for q in np.linspace(0,math.pi,13)]+[(-61,-60),(61,-60)],-66,-60,'y'))
p('pod bezel','Charcoal',loft([oct_ring(89,76,33,288),oct_ring(89,76,33,300),oct_ring(84,71,31,305)]),1.5)
p('pod side plate','Ceramic',prism([(-44,56),(-2,56),(-2,112),(16,134),(16,186),(-2,208),(-2,262),(-44,262)],95,102,'x'),1.6)
p('pod inner plate','Ceramic',prism([(-44,56),(-2,56),(-2,112),(16,134),(16,186),(-2,208),(-2,262),(-44,262)],-102,-95,'x'),1.6)
p('pod groove','Charcoal',join(*[prism([(30,a),(36,a),(36,a+44),(30,a+44)],95,98.5,'x') for a in (70,124,178)]))
p('pivot','Steel',join(on(disc(38,95,107,3),(0,0,0),'x'),on(disc(38,95,107,3),(0,0,0),'-x')))
p('pivot cap','Brass',join(on(disc(16,106,112,2),(0,0,0),'x'),on(disc(16,106,112,2),(0,0,0),'-x')))
p('logic insert','Accent',box((-46,83,150),(46,88,236)),2)
for i,(x,m) in enumerate(((-33,'Brass'),(-11,'Cyan'),(11,'Cyan'),(33,'Brass'))): p('circuit%d'%i,m,box((x-5,87,164),(x+5,91,222)),1.2)
p('belly rail','Steel',box((-40,-89,90),(40,-82,250)),2);p('belly ports','Glass',join(*[box((-28,-91.5,a),(28,-88,a+14)) for a in (108,136,164,192,220)]))
HOLE=[(0,0)]+[(47*math.sin(q),47*math.cos(q)) for q in np.linspace(0,TAU,6,endpoint=False)]
drum=p('gatling drum','Steel',lathe([(0,296),(73,296),(73,324),(69,330),(0,330)],48),0,H)
k.cut(drum,move(join(*[on(disc(11.5,309,360,.1,24),(x,y,0)) for x,y in HOLE]),F))
p('gatling barrels','Accent',join(*[on(tube(15.5,11.2,322,347,1.6,24),(x,y,0)) for x,y in HOLE]),0,H)
p('gatling bores','Glass',join(*[on(disc(11.6,306,311,.3,20),(x,y,0)) for x,y in HOLE]),0,H)
p('gatling ring','Brass',tube(77,71,300,307,1.2,48),0,H)
for n,(x,y) in enumerate(((-84,70),(84,-70))):
    p('side barrel%d'%n,'Accent',on(tube(13.5,8,226,356,1.8,24),(x,y,0)));p('side bore%d'%n,'Glass',on(disc(8.4,300,346,.3,16),(x,y,0)));p('side seat%d'%n,'Steel',on(disc(19,196,262,4,24),(x,y,0)))
    p('side tip%d'%n,'Charcoal',on(tube(16.5,12.5,334,350,1.5,24),(x,y,0)))
# ---- legs: sloped hull over twin tracks
LL,FT='leftLowerLeg','leftFoot'
WH=[(-338,60,34),(-232,82,62),(-108,72,52),(5,72,52),(118,72,52),(228,114,56)]
track(k,'left track',FT,WH,[(37,133),(181,277)],sprocket=5)
k.add('left track carrier',FT,'Charcoal',prism([(-318,52),(-318,96),(-232,150),(216,164),(236,120),(120,56)],132,182,'x'),3)
full=[(-372,130),(-382,148),(-132,464),(-98,478),(64,478),(106,446),(156,306),(298,242),(308,214),(294,200),(-232,176)]
side=[(-372,130),(-382,148),(-166,421),(-108,436),(50,436),(84,412),(136,290),(298,234),(308,214),(294,200),(-232,176)]
ringx=lambda P,x:np.c_[np.full(len(P),float(x)),np.array(P,float)]
k.add('left hull',LL,'Ceramic',loft([ringx(side,34),ringx(full,74),ringx(full,240),ringx(side,280)]),5)
# glacis plate, its frame and the number
gu=np.array([0,250,316.]);gl=np.linalg.norm(gu);gu/=gl;G=frame((157,-382,148),(1,0,0),gu)   # local x right, y up the slope, z outward
gz=G[:3,2];assert gz[1]<0
k.add('left glacis',LL,'Ceramic',move(prism(octa(98,150,22,0,196),-4,9),G),3)
k.add('left glacis frame',LL,'Charcoal',move(loft([np.c_[octa(103,155,24,0,196),np.full(8,-3.)],np.c_[octa(103,155,24,0,196),np.full(8,3.)]]),G),0)
k.add('left glacis bolts',LL,'Steel',move(bolts([(x,y,9) for x in(-80,80) for y in(66,196,326)],'z',6,4),G))
k.add('left spare links',LL,'Charcoal',move(join(*[box((x-20,14,-2),(x+20,34,12)) for x in(-88,-44,0,44,88)]),G),2.5)
k.add('left spare link bars',LL,'Steel',move(join(*[box((x-17,21,11),(x+17,27,16)) for x in(-88,-44,0,44,88)]),G),1)
q=k.posed(ID);c=(q.min(0)+q.max(0))/2;old=frame(c,(1,0,0),(0,0,1));sc=np.diag([2.3,2.3,1.6,1]);k.repose(ID,G@tr(0,232,10.2)@sc@np.linalg.inv(old))
IR=bpy.data.objects['rightAft ID Penchant'];q=k.posed(IR);c=(q.min(0)+q.max(0))/2;Gr=frame((-157,-382,148),(1,0,0),gu);k.repose(IR,Gr@tr(0,232,10.2)@sc@np.linalg.inv(frame(c,(1,0,0),(0,0,1))))
for o in(ID,IR): o.data.materials[0]=bpy.data.materials['Burnt umber']
k.add('left tow hooks',LL,'Steel',join(*[prism([(-384,126),(-360,126),(-360,150),(-372,156),(-396,150),(-402,138),(-396,128)],x-7,x+7,'x') for x in(80,234)]),2.5)
# knee and side gear
k.add('left knee hub',LL,'Steel',join(on(disc(46,278,291,3),(0,-20,380),'x'),on(disc(46,-36,-24,3),(0,-20,380),'-x')))
k.add('left knee cap',LL,'Brass',join(on(disc(20,290,296,2),(0,-20,380),'x'),on(disc(20,-25,-20,2),(0,-20,380),'-x')))
for i,(a,b) in enumerate(((-214,-72),(-64,78),(86,222))): k.add('left skirt%d'%i,LL,'Ceramic',prism([(a,150+i*6),(a+14,136+i*6),(b-14,136+i*6),(b,150+i*6),(b,236),(a,236)] if i else [(a,186),(a+44,136),(b-14,136),(b,150),(b,236),(a+30,236)],290,298,'x'),2)
k.add('left skirt posts',LL,'Charcoal',join(*[on(disc(8,276,292,1,16),(0,y,214),'x') for y in(-150,-96,-40,54,110,198)]))
k.add('left skirt bolts',LL,'Steel',bolts([(298,y,214) for y in(-150,-96,-40,54,110,198)],'x',6,3))
k.add('left suspension arms',FT,'Steel',join(*[arm_link((y,z),(y+44,z+74),13,10,281,288) for y,z,r in WH[1:5]]),1.5)
k.add('left suspension pins',FT,'Brass',join(*[on(disc(6,287,291,1,16),(0,y,z),'x') for y,z,r in WH[1:5]]))
k.add('left deck grille',LL,'Charcoal',join(*[prism([(y,z),(y+8,z-3.6),(y+8,z+5),(y,z+8.6)],96,218,'x') for y,z in [(172+i*17,300-7.7*i) for i in range(7)]]),1)
raise_arms(k)
k.save(out)
