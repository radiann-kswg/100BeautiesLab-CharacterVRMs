"""72IUS8214. Ceremonial guard, dimensions in mm."""
from pathlib import Path
exec((Path(__file__).resolve().parent.parent/'common.py').read_text('utf8'))
bust()
joint('Coattails',(0,0,W),'Base')
pr=[(144,0),(171,-84),(220,-247),(288,-432),(332,-528)]
shell('Split skirt',pr,U,(0,0,W),(1.06,.92),304,292,13,72,2)
shell('Ivory hem',[(328,-516),(340,-539),(338,-550)],A,(0,0,W),(1.06,.92),304,292,16,72,1.8)
for a in [304,596]:
    pts=[V((1.06*r*cos(rad(a)),.92*r*sin(rad(a)),W+z)) for r,z in pr]
    fillet('Edge cord',pts,4.5,L)
for a in np.linspace(308,592,24):
    p=V((354*cos(rad(a)),307*sin(rad(a)),W-546))
    rod('Lead',p,p+polar(a,11,-50),8,S,be=1.4,n=8)
for j in [-1,1]:
    side='L' if j>0 else 'R'; x=j*100
    joint('Hip.'+side,(x,0,770),'Base')
    lat('Breeches',[(67,520),(78,587),(78,714),(70,771),(57,801)],A,(x,0,0),40,2,xy=(.95,1))
    lat('Knee',[(77,-45),(91,-28),(96,0),(91,28),(77,45)],A,(x,-4,488),40,2,xy=(1,1.04))
    lat('Knee rim',[(90,0),(97,4),(97,17),(93,22)],S,(x,0,508),40,1.8)
    joint('Knee.'+side,(x,0,488),'Hip.'+side)
    lat('Boot',[(70,70),(69,108),(76,166),(88,252),(89,295),(81,366),(79,410),(84,449)],U,(x,0,0),40,2,xy=(1,1.06))
    lat('Greave line',[(72,126),(79,132),(79,142),(74,148)],S,(x,0,0),40,2,xy=(1,1.06))
    joint('Ankle.'+side,(x,0,76),'Knee.'+side)
    lat('Sole',[(79,0),(80,16),(76,21)],N,(x,-52,0),40,3,xy=(.92,1.75))
    lat('Shoe',[(76,17),(76,34),(71,53),(64,68),(48,82),(24,91),(2,94)],U,(x,-48,0),40,2,xy=(.92,1.72))
    lat('Toe',[(41,17),(39,31),(29,45),(4,52)],S,(x,-146,0),32,1.7,xy=(1.15,1))
    rod('Spur',(x,68,62),(x,112,62),16,S,be=3)
    joint('Clasp.'+side,(j*142,-60,W-22),'Base')
    rod('Catch',(j*142,-38,W-22),(j*142,-82,W-22),24,S,be=3)
    rod('Enable',(j*142,-80,W-22),(j*142,-88,W-22),15,G if j<0 else C,be=2)

joint('Apse',(0,362,818),'Base')
sc['core_mm']=[0.,362.,818.]
p=V(sc['core_mm'])
# Two annular halves, clear of the full nominal 350 mm envelope.
for j in [-1,1]:
    angles=np.linspace(.012,pi/2-.017,25)
    prof=[(r*cos(a),j*r*sin(a)) for r,ts in [(190,angles),(179,angles[::-1])] for a in ts]
    lat('Porcelain apse',prof,A,p,64,.8,ring=True)
lat('Equator',[(178,-7),(193,-7),(193,7),(178,7)],U,p,64,1,ring=True)
lat('Seat',[(55,-181),(65,-178),(65,-175)],B,p,48,.6)
lat('Apse hoop',[(179,-6),(194,-6),(194,6),(179,6)],S,p,64,1,Y,True)
for j in [-1,1]:
    box('Saddle rail',(j*87,140,821),(37,98,80),B,6)
    box('Support',(j*163,177,919),(32,54,200),U,5)
    rod('Brace',(j*87,148,819),(j*163,177,952),17,S,be=2)
for r,m,y in [(1,S,550),(.83,U,556),(.68,N,560)]:
    outline=[(-59,-94),(59,-94),(59,4),(54,39),(37,71),(0,108),(-37,71),(-54,39),(-59,4)]
    prism('Apse lancet',[(x*r,z*r) for x,z in outline],(0,y,818),24,m,3)

joint('Organ',(0,260,1015),'Waist')
box('Wind chest',(0,260,1017),(656,155,48),U,10)
box('Cornice',(0,260,1046),(682,165,15),S,3)
for i,peak in zip(range(7,-1,-1),[1778,1754,1670,1638,1538,1502,1394,1358]):
    k=(7-i)//2; x=(-1 if i%2 else 1)*(40+80*k)
    mat=G if i==5 else (A if k%2==0 else S)
    lat('Pipe R%d'%i,[(9,1050),(30,1136),(31,1140),(31,peak-22),(35,peak-18),(35,peak-4),(31,peak),(25,peak),(25,1141),(5,1050)],mat,(x,238,0),36,1.2,ring=True)
    lat('Lip',[(31,-4),(36,-4),(36,1),(29,1)],L,(x,238,peak-5),36,.7,ring=True)
    rod('Bore',(x,238,peak-46),(x,238,peak-42),25.5,N,be=.5)
    prism('Mouth',[(-14,0),(14,0),(0,42)],(x,209,1152),7,N,1)
    rod('Socket',(x,238,1049),(x,238,1070),18,B,be=2)
for j in [-1,1]:
    pts=[(j*343,294,1022),(j*343,294,1327)]
    for t in np.linspace(.035,1,32):
        pts.append((j*343*(1-t*t),294,1327+710*(1.22*t-.22*t*t)))
    fillet('Pointed arch',pts,14,S,16)
    fillet('Archivolt',[(x*.946,y,z-15) for x,y,z in pts],5,U)
    rod('Springer',(j*343,294,1032),(j*343,294,1332),19,B,be=1.5)
    spire((j*343,294,1316),137,23)
ball('Arch crown',(0,294,2036),24,G)

arm(-1,(-354,-24,930),(-383,-207,915),(0,0,6))
joint('Staff',(-387,-212,913),'Wrist.R')
x,y=-387,-212
lat('Staff',[(17,12),(14,49),(14,1264),(18,1275)],U,(x,y,0),28,1)
lat('Ferrule',[(4,0),(14,2),(21,6),(24,11),(24,18),(16,33)],S,(x,y,0),28,2)
lat('Lamp cup',[(15,1252),(27,1267),(43,1282),(42,1292),(24,1312),(22,1324)],S,(x,y,0),32,2)
ball('Interrupt',(x,y,1380),47,G)
for a in range(0,360,90):
    fillet('Cage',[V((x,y,z))+polar(a,r) for r,z in [(23,1312),(40,1335),(57,1360),(61,1380),(56,1403),(32,1435),(6,1458)]],5,L)
lat('Lamp spire',[(17,1449),(13,1462),(6,1489),(1,1514)],S,(x,y,0),24,.8)
arm(1,(361,9,918),(331,-165,806),(-37,-22,59))
joint('Shield',(330,-183,795),'Wrist.L')
box('Grip',(337,-237,794),(32,124,36),B,5)
box('Boss',(337,-291,794),(113,21,100),S,6)
outline=[(-100,110),(0,122),(100,110),(100,20),(88,-40),(56,-92),(0,-132),(-56,-92),(-88,-40),(-100,20)]
for q,y,t,m in [(1,-309,25,S),(.954,-322,15,U),(.842,-330,13,A)]:
    prism('Shield',[(x*q*2.36,z*q*2.36) for x,z in outline],(363,y,637),t,m,4)
insignia((363,-336.6,567),172,777,266)
finish()

