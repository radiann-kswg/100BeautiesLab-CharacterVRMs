"""72IUS8216. Four-bell herald, dimensions in mm."""
from pathlib import Path
exec((Path(__file__).resolve().parent.parent/'common.py').read_text('utf8'))
bust()
joint('Carriage',(0,0,W),'Base')
sc['core_mm']=[0.,0.,406.]
# Hollow bell skirt with eight arched bays and porcelain ribs.
profile=[(134,5),(144,-33),(164,-82),(195,-143),(236,-230),(274,-318),(302,-395),(325,-482)]
shell('Skirt',profile,U,(0,0,W),(1.04,.94),th=12,n=96,b=2)
shell('Ivory hem',[(324,-479),(334,-486),(334,-500),(320,-510)],A,(0,0,W),(1.04,.94),th=23,n=96,b=2)
shell('Edge',[(334,-488),(336,-490),(336,-495),(333,-497)],L,(0,0,W),(1.04,.94),th=4,n=96,b=.5)
for i in range(16):
    a=11.25+22.5*i
    p=V((342*cos(rad(a)),310*sin(rad(a)),W-505))
    rod('Lead',p,p+polar(a,11,-70),11,S,be=1.4,n=8)
for i in range(8):
    a=rad(270+45*i+22.5)
    pts=[((r+1)*1.04*cos(a),(r+1)*.94*sin(a),W+z) for r,z in profile[2:]]
    fillet('Rib',pts,4,A)
    a=270+45*i
    # Map the lancet edge onto the tapered elliptical wall.
    for q,m,depth in [(1,S,13),(.84,B,15),(.75,N,17)]:
        rows=[]
        for v in np.linspace(0,.999,19):
            z=-436+85*(1-q)+172*q*v
            width=59*q*(1 if v<.38 else 2*sqrt(1-.75*((v-.38)/.62)**2)-1)
            r=np.interp(z,[p[1] for p in profile[::-1]],[p[0] for p in profile[::-1]])
            rows.append([V(((r+depth)*1.04*cos(rad(a)+x/r),(r+depth)*.94*sin(rad(a)+x/r),W+z)) for x in np.linspace(-width,width,11)])
        vs,fs=grid(rows); n=len(vs); edges=set()
        for face in fs:
            for u,v in zip(face,face[1:]+face[:1]):
                if (v,u) in edges:edges.remove((v,u))
                else:edges.add((u,v))
        back=[p-V((p.x,p.y,0)).normalized()*(15 if q==1 else 4) for p in vs]
        mesh('Lancet',vs+back,fs+[tuple(n+u for u in face[::-1]) for face in fs]+[(u,v,v+n,u+n) for u,v in edges],m,.55,True)
lat('Floor',[(226,185),(242,194),(242,213),(228,220)],B,n=64,be=2)
lat('Seat',[(63,220),(72,225),(72,231)],S,n=48,be=1)
lat('Cradle',[(212,209),(218,227),(210,271),(196,294),(184,292),(192,250),(196,209)],A,n=56,be=2,ring=True)
for j in [-1,1]:
    for k in [-1,1]:
        rod('Spandrel',(j*145,k*113,203),(j*246,k*189,207),19,B,be=2)
        box('Spring',(j*140,k*150,152),(34,38,123),U,5)
for k in [-1,1]:
    rod('Axle',(-159,k*150,92),(159,k*150,92),14,S,be=1.6,n=24)
for k in [-1,1]:
    for j in [-1,1]:
        p=V((j*187,k*150,92))
        joint('Wheel.'+('L' if j>0 else 'R')+('F' if k<0 else 'B'),p,'Base')
        lat('Tyre',[(79,-13),(88,-11),(92,-6),(92,6),(88,11),(79,13),(77,9),(77,-9)],N,p,48,1,X,True)
        lat('Felloe',[(68,-9),(81,-9),(81,9),(68,9)],U,p,48,1,X,True)
        lat('Rim',[(70,9),(78,9),(78,12),(70,12)],L,p,48,.7,X*j,True)
        lat('Hub',[(28,-27),(34,-14),(35,13),(29,27),(16,34)],S,p,28,1.7,X*j)
        rod('Pin',p+X*j*32,p+X*j*39,12,G,be=2,n=24)
        for a in range(0,360,36):
            v=V((0,cos(rad(a)),sin(rad(a))))
            rod('Spoke',p+v*25,p+v*72,7,A,be=1,n=10)
# Both elbows rotate about the same transverse line. One rigid bar, two grips.
for j in [-1,1]:
    arm(j,(j*346,-74,829),(j*223,-260,870),(0,12,0))
joint('Trumpets',(0,-269,872),'Wrist.R')
rod('Grip',(-230,-269,872),(230,-269,872),14,S,be=2,n=24)
box('Selection',(0,-231,861),(350,27,27),G,5)
for j in [-1,1]:rod('Stay',(j*163,-231,860),(j*163,-269,872),9,B,be=1)
def signal(n,col0,col1):
    m=mat(n,col0,.12,.2)
    pins=m.node_tree.nodes.get('Principled BSDF').inputs
    for f,col,power in [(1,col0,.4),(22,col0,.4),(42,col1,3),(62,col1,3),(84,col0,.4),(96,col0,.4)]:
        for slot,value in [('Base Color',(*col,1)),('Emission Color',(*col,1)),('Emission Strength',power)]:
            pins[slot].default_value=value; pins[slot].keyframe_insert('default_value',frame=f)
    return m
white=(.79,.933,1); dark=(.006,.012,.031)
even=signal('DB 0 2',white,white); odd=signal('DB 1 3',dark,white)
def bell(p,d,h,r,m):
    d=V(d).normalized()
    pr=[(1,0),(1.02,.35),(1.08,.58),(1.26,.72),(1.6,.82),(2.1,.90),(2.64,.96),(3,1)]
    lat('Bell',[(a*r,b*h) for a,b in pr]+[(a*r-3,b*h) for a,b in pr[::-1]],S,p,40,.65,d,True)
    lat('Rolled lip',[(3*r-4,h-4),(3*r+1,h-4),(3*r+2,h),(3*r,h+2),(3*r-4,h+2)],L,p,40,.9,d,True)
    rod('Throat',p+d*(h*.72),p+d*(h*.77),r*1.25,m,be=.8,n=32)
for i in range(4):
    x=(i-1.5)*88; d=V(((i-1.5)*.10,-1,.20)).normalized(); p=V((x,-187,855))
    lat('Trumpet',[(14,0),(16,8),(14,14),(15,169),(16,348)],S,p,28,1,d)
    for l in [69,236,327]:
        lat('Ferrule',[(16,l),(21,l+4),(21,l+15),(16,l+19)],U,p,24,1.2,d)
    bell(p+d*340,d,168,17,even if i%2==0 else odd)
    rod('Banner clip',p+d*168,p+d*168-Z*38,7,B,be=.7)
rod('Banner rod',(-208,-351,851),(208,-351,851),10,S,be=1)
for j in [-1,1]:ball('End stop',(j*209,-351,851),13,L)
flag=[(-188,0),(188,0),(188,-224),(94,-272),(0,-232),(-94,-272),(-188,-224)]
for m,q,y in [(U,1,-354),(A,.90,-362)]:
    prism('Banner',[(x*q,z*q) for x,z in flag],(0,y,850-(1-q)*90),10,m,2)
insignia((0,-367.1,681),88,787,201)
joint('Rear ports',(0,142,900),'Waist')
for i in range(4):
    x=(i-1.5)*70
    rod('Input pipe',(x,110,960),(x,255,970),14,C,be=2,n=24)
    rod('Port rim',(x,235,969),(x,249,970),17,S,be=1,n=24)
    bell(V((x,105,888)),Y,140,11,G if i%2==0 else N)
box('Direction key',(0,140,1024),(108,27,28),C,4)
finish()

