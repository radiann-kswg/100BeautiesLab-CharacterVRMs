"""72IUS6264 / 62256. Shared millimetre geometry and deployment."""
assert NUM in ('6264','62256')
tower=NUM=='62256'
addr,ce=(15,3) if tower else (13,4)
def select(n):
    global name,collection
    name=n; collection=bpy.data.collections[n]
group('Drum')
def octagon(label,profile,m,b=.5):
    lat(label,profile,m,n=8,be=b,ring=True,phase=22.5)
octagon('Foundation',[(98,-72),(104,-70),(104,-60),(96,-58),(48,-58),(48,-72)],S,1)
rod('Floor',(0,0,-71),(0,0,-66),58,B,n=40)
rod('Turntable',(0,0,-85),(0,0,-72),74,B,26,n=56)
rod('Skirt',(0,0,-88),(0,0,-84),70,U,26,n=48)
for i in range(ce):
    a=270+(i-(ce-1)/2)*16
    rod('Control',polar(a,73,-79),polar(a,77,-79),4,G if i==ce-1 else C)
band('Belly',0,180,150.6,180,174.7,U,4,36,10)
lat('Foot ring',[(62,-162),(67,-161),(67,-157),(64,-157)],S,ring=True,n=64,be=.45)
lat('Chassis',[(17,-169),(58,-162),(61,-156),(25,-146),(20,-120),(20,-85),(13,-85),(13,-168)],B,n=48,ring=True,be=.66)
for i in range(28):
    a=360*(i+.5)/28
    rod('Lead',polar(a,96,-59),polar(a,96,55),2.65,S,n=12)
    for z in [-55,51]: rod('Fillet',polar(a,96,z),polar(a,96,z+5),3.6,L,be=.38,n=10)
for t in range(4 if tower else 1):
    if t: group('Tier%d'%t,lambda f,t=t:T(0,0,43*t*ease(f,59,88)))
    r=91-11*t
    octagon('Stack',[(r-1,-57),(r,-54),(r,53),(r-1,56),(r-3.4,56),(r-3.4,-57)],U if t%2 else A,.6)
    octagon('Cornice',[(r-2,50),(r+3,54),(r+3,59),(r-1,61),(r-3.5,61),(r-3.5,50)],S,.6)
    if t:
        octagon('Lower guide',[(r-1,-56),(r+6,-56),(r+6,-51),(r-1,-51)],B,.43)
    for i in range(8):
        a=i*45; base=13 if t else -43
        for k,m in enumerate([S,B,G if t==2 and i==6 else N]):
            w=r*(.244-.026*k); h=(34 if t else 84)-k*3
            pts=[(-w,0),(w,0)]+[(w*(2*cos(rad(j*6))-1),h-w*1.732+2*w*sin(rad(j*6))) for j in range(11)]
            pts+=[(-x,z) for x,z in pts[-2:1:-1]]
            d=r*cos(rad(22.5))+.8+k*.56
            mesh('Lancet',*grid([[(x,y,z+base+k*1.25) for x,z in pts] for y in (-d,-d+1.4)],True,False,True),m,.36,False,R(a+90,'Z'))
select('Drum')
if not tower:
    prof=[(90,60),(89,70),(86,80),(79,92),(70,102),(60,111),(52,116)]
    lat('Dome',prof+[(50,116),(50,112),(67,99),(82,79),(86,60)],U,n=64,ring=True,be=.5)
    lat('Dome rim',[(50,114),(54,115),(54,122),(51,124),(50,124)],S,n=56,ring=True,be=.5)
    for i in range(8):
        a=22.5+45*i
        for (r,z),(s,h) in zip(prof,prof[1:]):
            rod('Rib',polar(a,r,z-.4),polar(a,s,h+.4),2,L,be=.14,n=10)
# Identical helmet on nested guides, with a different final travel.
def head(f): return -20+(215 if tower else 161)*ease(f,58,87)
for i in range(10):
    if i: group('Lift%d'%i,lambda f,i=i:T(0,0,(head(f)+20)*i/9))
    r=26-i*2.35
    rod('Neck sleeve',(0,0,-65+i*.24),(0,0,-39+i*.28),r,[B,S,U][i%3],r-1.55 if i<9 else 0,be=.22,n=20)
group('Helm',lambda f:T(0,0,head(f)))
include('helmet.py')

# Front shelves travel up first, then orbit the drum on the bearing.
select('Drum')
lat('Track',[(96,2),(104,2),(104,14),(96,14)],B,n=64,ring=True,be=.5)
def orbit(f): return R(-180*ease(f,31,62),'Z')
group('Rotor',orbit)
lat('Race',[(105,4),(111,4),(111,12),(105,12)],S,n=72,ring=True,be=.55)
shelfHeight=137
for i,bit in enumerate((1,0,1,1,0,0,1,0)):
    a=22.5+45*i; u=polar(a); v=polar(a+90); up=i>=4
    pin=polar(a,157,10)
    home=polar(a,114,8 if up else -24)
    select('Rotor' if up else 'Drum')
    ball('Stay foot',home,5.2,B)
    if not up: rod('Bracket',polar(a,89,-24),home,4.5,S)
    def start(f,p=home,up=up): return orbit(f)@p if up else p
    def target(f,p=pin,u=u,up=up):
        h=shelfHeight*ease(f,12,31) if up else -50*ease(f,17,35)
        pt=p+u*(9*ease(f,1,14))+Z*h
        return orbit(f)@pt if up else pt
    def gate(f,p=pin,up=up,v=v,t=target):
        return T(*t(f))@(orbit(f) if up else ID)@R(34*ease(f,2,17),v)@T(*-p)
    strut('StayShelf%d.'%i,start,target,5 if up else 2,32,5.2,1,5.65)
    group('Shelf%d'%i,gate)
    ball('Pivot',pin,5.25,S)
    rod('Heel',pin+u*3,pin+u*14,4.65,U,be=.52)
    arch('Vault',a,22.08,89.6,42,22,173.65,A,3.8)
    arch('Reveal',a,15,83,44,28,174.24,S,1.85)
    arch('Rebate',a,13.6,81.5,45,29.5,174.52,B,1.45)
    if tower:
        for side in (-1,1):
            arch('Pane',a+side*6.2,5,80,52,39,174.81,U,1.45)
    else:
        arch('Pane',a,12,80,46,31,174.81,U,1.45)
    band('Sill',a,22.01,88.3,89.56,174.45,S,1.95,10)
    arch('Backing',a,17,85,44,27,170.4,N,4.9)
    for k in range(6):
        t=84-k*8
        band('Shelf',a,15.6,t-1.2,t,166.5,S,8,7,1)
    for k in range(5):
        for j in range(5):
            t=82.4-k*8; w=a-12.4+6.2*j
            m=(G if bit else U) if k==2 else (U if (j+k)%3 else C)
            band('Book',w,2.62,t-5.4+(j*7+k*3)%3*.5,t,166,m,6,1,1)
# The eight-pointed lid travels over the rim after the front clears.
def desk(f):
    t=ease(f,45,68); h=ease(f,64,87)
    return T(0,-171*t+9*h,165+44*ease(f,42,56)-189*h)@R(75*t,'X')@T(0,0,-165)
group('Desk',desk)
def edge(a):
    x=abs((a+22.5)%45-22.5)/22.5
    return 42-20*sqrt(max(0,(1-((x+1)/2)**2)/.75))-1.04
angles=[22.5+i*1.875 for i in range(193)]
plate('Octagram',[[sphere(a,19+(edge(a-22.5)-19)*i/9,173.75) for a in angles] for i in range(10)],U,3.8,.34)
lat('Cartouche',[(55,163),(55,164.9),(57,164.2),(57,162.4)],L,n=72,ring=True,be=.26)
disc=band('Crown disc',0,180,0,18.64,173.75,U,3.8,48,9)
number(38 if tower else 46,ID,A,disc)
for i in range(addr):
    d=sphere(90-360*i/addr,20.6,1)
    pocket(data['Desk'][0],rod('Punch',d*170.5,d*176,4.5,S,be=0,n=20))
    rod('Address rim',d*170.4,d*171.82,4.36,L,be=.3,n=20)
    rod('Address',d*171.42,d*172.12,3.48,C if (i*5+2)%3 else E,be=.2,n=20)
for j in (-1,1):
    p=V((j*18,-104,77)); q=V((j*18,-49,155))
    select('Drum')
    rod('Arm seat',(j*18,-88,54),p,4.2,B)
    ball('Socket',p,6.4,S)
    select('Desk')
    ball('Wrist',q,5.5,S)
    rod('Stud',q,q+Z*8,4.7,B)
    strut('Arm%d.'%j,lambda f,p=p:p,lambda f,q=q:desk(f)@q,4,38,5,1,7.55)
include('undercarriage.py')
