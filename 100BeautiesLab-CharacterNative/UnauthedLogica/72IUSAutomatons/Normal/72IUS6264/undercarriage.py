def drop(f): return 99*ease(f,27,51)
def extend(f): return 87*ease(f,1,28)-50*ease(f,65,88)
def turn(f): return 180*ease(f,30,65)
for a in (45,135,225,315):
    u=polar(a); v=polar(a+90); p=-Z*69
    j=1 if u.x>0 else -1; k=1 if u.y>0 else -1
    select('Drum')
    rod('Outrigger',polar(a,87,-9),polar(a,114,-9),5.2,B,be=.5)
    for i in range(4):
        if i: group('Pier%d.%d'%(a,i),lambda f,i=i:T(0,0,-drop(f)*i/3))
        r=8-i*1.5
        rod('Ram',polar(a,114,-56-2*i),polar(a,114,-15-2*i),r,[S,B,U,L][i],r-.88 if i!=3 else 0,.23,20)
    for i in range(5):
        if i: group('Stay%d.%d'%(a,i),lambda f,i=i,u=u:T(*(u*(extend(f)*i/4)-Z*drop(f))))
        r=6.8-i*1.12
        rod('Telescope',p+u*(104+i*.72),p+u*(145+i*.72),r,[B,S,U,L,B][i],r-.73 if i!=4 else 0,.18,16)
    def shoe(f,u=u):
        centre=u*150-Z*69
        return T(*(centre+u*extend(f)-Z*drop(f)))@R(turn(f),u)@T(*-centre)
    group('Base%d'%a,shoe)
    include('foot.py')
    select('Drum')
    hub=polar(a,96,-106.5); joint=hub-X*j*16
    root=V((j*37,k*82,-77))
    rod('Mount',root+Z*9,root,5.2,B)
    ball('Suspension foot',root,7.45,S)
    def travel(f,u=u):
        return u*(13*ease(f,6,20)+25*ease(f,36,58))-Z*(118.5*ease(f,15,40))
    strut('Suspension%d.'%a,lambda f,p=root:p,lambda f,p=joint,tr=travel:p+tr(f),9,20,7,.69,6.1)
    group('Wheel%d'%a,lambda f,tr=travel:T(*tr(f)))
    ball('Knuckle',joint,5.5,B)
    # The vertical steering axis passes through the inboard ball centre.
    rod('Kingpin',joint-Z*7.5,joint+Z*4.8,2.4,L,be=.22,n=20)
    rod('Keeper',joint-Z*6.7,joint-Z*4.3,3.7,U,be=.24,n=20)
    rod('Axle',joint,hub,4.1,L,be=.5)
    lat('Tyre',[(20,-7),(23,-7),(25,-5),(26,-3),(26,3),(25,5),(23,7),(20,7)],N,hub,40,.38,X,True)
    lat('Felloe',[(16,-5),(20,-6),(22,-5),(22,5),(20,6),(16,5)],U,hub,36,.45,X,True)
    rod('Rim',hub-X*j*6,hub+X*j*6,20,S,18,.32,36)
    lat('Nave',[(9,-10),(11,-5),(11,3),(8,6),(5,7)],S,hub,24,.48,X*j)
    rod('Nave cap',hub+X*j*6,hub+X*j*10,5,G,be=.75,n=20)
    for i in range(8):
        e=V((0,cos(i*pi/4),sin(i*pi/4)))
        rod('Spoke',hub+e*8,hub+e*17,2,A,be=.35,n=10)
