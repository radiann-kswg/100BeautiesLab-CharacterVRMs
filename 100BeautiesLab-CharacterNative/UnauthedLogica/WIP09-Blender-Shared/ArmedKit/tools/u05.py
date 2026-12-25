import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from gear import *
k=Kit(sys.argv[1]);out=sys.argv[2]
gone=k.dropwhere(lambda n,g:g[0] in('leftLowerArm','rightLowerArm','leftHand','rightHand','leftUpperArm','rightUpperArm'))
upper_arm(k,r=48,top=1052);p=pod(k,78,76,176,48)
# three barrels side by side in an open cradle (three inverters to an arm, open at the top)
p('cradle','Steel',box((-70,-58,170),(70,-34,300)),5);p('cradle cheeks','Ceramic',join(box((-78,-62,184),(-69,-6,292)),box((69,-62,184),(78,-6,292))),2.5)
p('cradle bands','Charcoal',join(*[prism([(-72,-36),(72,-36),(72,8),(60,24),(-60,24),(-72,8)],a,a+12) for a in(206,268)]),2)
for i,x in enumerate((-45,0,45)): barrel(p,'barrel%d'%i,x,-8,150,386,18,10.5);p('ring%d'%i,'Brass',on(tube(20.5,17,318,326,1,28),(x,-8,0)))
p('side vents','Charcoal',join(*[prism([(-26,a),(-20,a),(20,a+18),(14,a+18)],77,80.5,'x') for a in(52,78,104)]),0)
p('logic insert','Accent',box((-40,75,62),(40,80,150)),2)
for i,x in enumerate((-24,0,24)): p('circuit%d'%i,'Brass',box((x-4,79,74),(x+4,83,128)),1);p('node%d'%i,'Cyan',on(disc(6,79,84,1,20),(x,0,0),'y') if 0 else move(disc(6,79,84,1,20),frame((x,0,138),(0,0,1),(1,0,0))))
# running gear: a small triangular crawler on each side of the foot, hung from the shin
WH=[(-92,48,32),(6,44,28),(104,48,32),(20,206,42)];LL='leftLowerLeg'
crawler(k,'left crawler',LL,WH,[(36,86),(214,268)],3,zmin=128)
k.add('left crawler axle',LL,'Charcoal',on(disc(20,80,220,2,24),(0,20,206),'x'));k.add('left crawler bogie',LL,'Steel',join(*[join(arm_link((20,206),(y,z),17,11,x,x+6)) for x in(88,206) for y,z in((-92,48),(104,48))]+[arm_link((-92,48),(104,48),9,9,x,x+6) for x in(88,206)]),1.5)
k.add('left crawler bracket',LL,'Charcoal',box((118,-10,180),(184,64,236)),4)
raise_arms(k);typeplate(k,'05');k.save(out)
