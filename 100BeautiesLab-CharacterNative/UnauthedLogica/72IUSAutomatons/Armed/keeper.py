"""Shared full-scale archive guards. Executed by the two build.py entry points."""
single=unit=='6264'
bust()
joint('Carriage',(0,0,W),'Base')
# Outer bell with a real, open underside. Bottom edge clears the floor.
profile=[(132,4),(144,-47),(169,-108),(198,-179),(226,-249),(254,-325),
         (274,-385),(290,-450),(300,-507),(305,-564),(306,37-W)]
shell('Skirt',profile,U,(0,0,W),(1.06,.92),th=13,n=96,b=2)
shell('Hem',[(304,48),(317,42),(320,23),(314,16)],S,(0,0,0),(1.06,.92),th=26,n=96,b=2)
shell('Piping',[(314,48),(316,46),(316,42),(314,40)],L,(0,0,0),(1.06,.92),th=12,n=96,b=.6)
for i in range(28):
    a=rad(360*(i+.5)/28)
    p=V((320*1.06*cos(a),320*.92*sin(a),14))
    lat('Lead',[(6,0),(8,3),(8,42),(6,50),(3,52)],S,p,12,.7)
lat('Floor',[(230,153),(246,160),(246,179),(235,185)],B,n=64,be=2,xy=(1,.9))
for j in (-1,1):
    for k in (-1,1):
        rod('Anchor',(j*143,k*103,169),(j*229,k*158,177),14,B,be=1.5)
        box('Fork',(j*112,k*125,125),(37,36,95),U,4)
        rod('Axle',(j*109,k*125,73),(j*162,k*125,73),12,S,be=1)
for j in (-1,1):
    for k in (-1,1):
        p=V((j*164,k*125,73))
        joint('Wheel.'+('L' if j>0 else 'R')+('F' if k<0 else 'B'),p,'Carriage')
        lat('Tyre',[(60,-23),(69,-20),(73,-13),(73,13),(69,20),(60,23),(56,18),(56,-18)],N,p,48,1,X,True)
        lat('Wheel disc',[(15,-18),(62,-17),(62,17),(15,18)],B,p,40,1.4,X,True)
        lat('Hub',[(14,-22),(26,-21),(26,21),(17,25),(14,25)],S,p,24,1,X*j,True)
        rod('Cap',p+j*X*21,p+j*X*28,19,U,be=2,n=24)

# Reuse the 8214 hollow apse and saddle. The seat meets the closed normal at z=-175.
joint('Apse',(0,350,W+4),'Base')
p=V((0,350,W+4)); sc['core_mm']=list(p)
for j in [-1,1]:
    angles=np.linspace(.012,pi/2-.017,25)
    profile=[(r*cos(a),j*r*sin(a)) for r,ts in [(190,angles),(179,angles[::-1])] for a in ts]
    lat('Porcelain apse',profile,A,p,64,.8,ring=True)
lat('Equator',[(178,-7),(193,-7),(193,7),(178,7)],U,p,64,1,ring=True)
lat('Seat',[(55,-181),(65,-178),(65,-175)],B,p,48,.6)
lat('Apse hoop',[(179,-6),(194,-6),(194,6),(179,6)],S,p,64,1,Y,True)
for j in [-1,1]:
    box('Saddle rail',(j*82,134,W+4),(37,90,70),B,6)
    rod('Brace',(j*89,102,W-104),(j*115,198,W-54),17,S,be=2)
def arch(w,h):
    side=[(w*cos(rad(i*3.75))-w/2,h-w*sqrt(.75)+w*sin(rad(i*3.75))) for i in range(17)]
    return [(-w/2,0),(w/2,0)]+side+[(-x,z) for x,z in side[-2::-1]]
for q,m,y in [(1,S,542),(.84,U,548),(.71,N,554)]:
    prism('Apse lancet',[(x*q,(z-100)*q) for x,z in arch(124,208)],(0,y,W+4),24,m,2.5)

# Hang the entire tabard, type and seal on the same sloping plane.
joint('Tabard',(0,-202,W-52),'Carriage')
outline=[(-184,0),(184,0),(184,-236),(0,-300),(-184,-236)]
for q,m,y,z in [(1.05,S,4,6),(1,U,-2,0),(.9,A,-8,-12)]:
    prism('Banner' if m==A else 'Border',[(x*q,t*q) for x,t in outline],(0,y,z),6,m,1.4)
insignia((0,-11.2,-185),109,-75,221 if single else 249)
for o in data['Tabard']:o.data.transform(T(*pivots['Tabard'])@R(-14,'X'))
for j in (-1,1):
    rod('Hanger',(j*87,-95,W+18),(j*101,-199,W-62),10,B,be=1)
    ball('Clasp',(j*101,-198,W-62),12,S)

# Two closed grips, each centred on a different height on the same key.
for j in (-1,1):
    el=V((j*332,-103,W+124))
    target=V((j*26,-331,W+(222 if j<0 else 157)))
    arm(j,el,target-11*(target-el).normalized(),(0,0,0))
joint('Key',(0,-336,W+222),'Wrist.R')
p=V((0,-336,W))
rod('Shank',p+Z*24,p+Z*368,14,S,be=2,n=32)
lat('Collar',[(14,264),(24,272),(24,288),(14,296)],U,p,32,1)
def torus(p,r,t):
    rows=[[p+V(((r+t*cos(b))*cos(a),t*sin(b),(r+t*cos(b))*sin(a))) for b in np.arange(14)*pi/7] for a in np.arange(56)*pi/28]
    mesh('Bow',*grid(rows,True,True),S,smooth=True)
for i in range(1 if single else 4):
    a=i*pi/2+pi/4; k=0 if single else 44
    torus(p+V((k*cos(a),0,404 if single else 388+k*sin(a))),60 if single else 40,12 if single else 10)
z=404 if single else 388
if single:rod('Gem stem',p+Z*356,p+Z*400,5,B,be=1)
ball('Gem',p+Z*z,18,G)
for i in range(3):box('Bit',p+V((40,0,36+i*26)),(52 if i==1 else 68,18,16),S,2)

def door(j,inner=False):
    # Each boom swings about the waist. A second vertical pin keeps the façade frontal.
    tag=('High' if inner else 'Low')+('.L' if j>0 else '.R')
    if single:
        px,py,tx,ty,z0,yaw,offset,goal=260,-64,628,86,148,18,252,268
    elif inner:
        px,py,tx,ty,z0,yaw,offset,goal=246,235,532,212,420,10,0,0
    else:
        px,py,tx,ty,z0,yaw,offset,goal=284,-112,692,-16,120,24,0,158
    z=W+(33 if inner else -79)
    pivot=V((j*px,py,z)); tip=V((j*tx,ty,z))
    a0=math.atan2(ty-py,tx-px)
    sweep=-21 if inner else math.degrees(-math.acos((goal-px)/math.hypot(tx-px,ty-py))-a0)
    joint('Bracket.'+tag,pivot,'Carriage')
    root=V((j*138,220 if inner else -59,z-48))
    rod('Mount',root,pivot-43*Z,18,B,be=2)
    rod('Socket',pivot-Z*60,pivot-Z*24,29,U,be=1.8,n=28)
    rod('Washer',pivot-Z*27,pivot-Z*20,24,L,be=1)
    joint('Boom.'+tag,pivot,'Bracket.'+tag,(0,0,j*sweep))
    rod('Shoulder pin',pivot-Z*19,pivot+Z*20,26,S,be=2,n=28)
    rod('Beam',pivot,tip,15,S,be=2,n=12)
    rod('Bearing',tip-Z*19,tip+Z*19,23,U,be=2,n=28)
    joint('Door.'+tag,tip,'Boom.'+tag,(0,0,j*(-sweep+(-yaw if not inner else -16))))
    rot=R(j*yaw,'Z')
    origin=tip-rot@V((j*offset,60,z-z0))
    rod('Post',tip+Z*20,tip+Z*44,21,S,be=2,n=28)
    rod('Hinge',tip+Z*32,tip+Z*32-rot@Y*53,12,S,be=1)
    rod('Rosette',tip+Z*32-rot@Y*42,tip+Z*32-rot@Y*51,29,U,be=1,n=32)
    def layer(label,poly,y,t,m,b=1.5):
        prism(label,[(j*x,z) for x,z in poly],origin+rot@Y*y,t,m,b,rot)
    def book(x,w,z,h,m):
        layer('Books',[(x,z),(x+w,z),(x+w,z+h),(x,z+h)],-28,8,m,1.6)
    if single:
        half=[(0,0)]+arch(600,940)[1:19]
        layer('Frame',half,0,24,S,2.4)
        layer('Shield',[(x*.955+4.5,z*.955+14.4) for x,z in half],-16,8,A,1.8)
        layer('Shield',[(x*.73+36,z*.73+94) for x,z in half],14,4,A,1)
        for i in range(4):
            x=30+62*i
            t=940-600*.866+sqrt(600**2-(x+52+300)**2)-52
            layer('Shelf back',[(x,52),(x+50,52),(x+50,t-8),(x+25,t+18),(x,t-8)],-22,4,N,1)
            bit=(1,0,1,1,0,0,1,0)[3-i if j<0 else 4+i]
            for r in range(int((t-88)/68)):
                book(x+6,38,68+68*r,52,(G if bit else C) if r==5 else (U if (r+i)%2 else A))
        spire(origin+rot@V((j*14,0,926)),88,18)
    else:
        for q,label,y,t,m in [(1,'Frame',0,24,S),(.95,'Shield',-16,8,A),(.78,'Shelf back',-22,4,N)]:
            layer(label,[(x*q,z*q+360*(1-q)) for x,z in arch(300,800)],y,t,m)
        layer('Shield',[(x*.83,z*.83+61.2) for x,z in arch(300,800)],14,4,A,1)
        for r in range(8):
            book(-99,198,112+56*r,43,(C if inner and j<0 else G) if r==5 else (U if r%2 else A))
        spire(origin+Z*796,88,18)

for j in (-1,1):
    door(j)
    if not single:door(j,True)
finish()