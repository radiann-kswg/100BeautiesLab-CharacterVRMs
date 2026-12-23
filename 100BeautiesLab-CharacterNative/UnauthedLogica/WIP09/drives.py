"""Armored undercarriages in mm. Loaded from build_armored.py in the rig namespace."""

def ring_axis(n,k,a,b,r,inner,t):
    # Through-bore made with four quad strips. Outside + inside and two ends.
    axis=(Vector(b)-Vector(a)).normalized()
    u=axis.orthogonal().normalized()
    v=axis.cross(u)
    points=[]
    faces=[]
    steps=32
    for i in range(steps):
        unit=u*cos(2*pi*i/steps)+v*sin(2*pi*i/steps)
        for c,rad in [(a,inner),(a,r),(b,r),(b,inner)]:
            points.append(Vector(c)+unit*rad)
        for j in range(4):
            q=i*4+j
            z=i*4+(j+1)%4
            faces.append((q,z,(z+4)%(4*steps),(q+4)%(4*steps)))
    shell(n,k,points,faces,t,0)

def caterpillar(n,s,x,t):
    # Deep prow, exposed four-wheel bogie and raised drive return. Six faces
    # per tread lug, real belt silhouette on both the outside and inside.
    yz=[(-382,79),(-306,12),(228,12),(294,80),(269,200),(117,308),
        (-43,308),(-209,189),(-356,152)]
    def hull(name,mat,left,right,scale):
        rings=[[(x+s*side,(y+25)*scale-25,(z-128)*scale+128) for y,z in yz]
               for side in (left,right)]
        join_rings(n+name,mat,rings,t,4)
    hull(" tread bed",N,-115,115,1)
    hull(" rim",M,112,121,.87)
    hull(" wheel well",K,120,126,.79)
    hull(" inset",A,-118,-112,.82)
    for j,(y,z,r) in enumerate([(-224,94,43),(-104,114,68),(40,130,76),(188,111,59)]):
        for v,(a,b,f,k) in enumerate([(124,135,1,N),(134,141,.83,A),(140,144,.53,M),(143,148,.28,G)]):
            link(n+" roller "+str(j)+"."+str(v),k,(x+s*a,y,z),(x+s*b,y,z),f*r,t,28)
    # Tread plate spacing follows the belt's perimeter. Outer land reaches floor.
    for j,(a,b) in enumerate(zip(yz,yz[1:]+yz[:1])):
        vec=Vector(b)-Vector(a)
        num=max(1,round(vec.length/45))
        perp=Vector((vec.y,-vec.x)).normalized()
        for i in range(num):
            p=Vector(a)+vec*(i+.06)/num
            q=Vector(a)+vec*(i+.94)/num
            path=[p-perp*3,q-perp*3,q+perp*12,p+perp*12]
            join_rings(n+f" tread {j}.{i}",K if i%2 else N,[[(x+h,y,z) for y,z in path]
                       for h in (-120,120)],t,2.5)
    for j in (-1,1):
        link(n+" damper"+str(j),M,(x+j*73,-175,196),(x+j*73,13,354),20,t)
        link(n+" strut"+str(j),G,(x+j*73,-175,196),(x+j*73,-62,290),23,t)
    rect(n+" fairing",A,(x,-257,184),(185,87,33),t,12)

def crawler_leg(k,s,x,y,kz,t,end):
    profile(k+" shin",W,[(223,x,-62,73,104),(271,x,-57,105,137),
            (kz-5,x,-28,124,132),(kz+51,x,-24,86,100)],t,12,.49,7)
    plate(k+" knee face",W,x,-169,kz-12,171,139,38,51,t)
    numberplate(k+" ID",x,-197,kz-6,t,.84)
    for sign in (-1,1):
        rect(k+" groove"+str(sign),N,(x+sign*57,-188,kz-51),(18,14,33),t,2)
    caterpillar(k,s,x,end)

def split_pad(k,x,yy,t):
    # Two separated toes are the two jaws of the mounted limb, sole is integral.
    for i in (-1,1):
        a=k+" jaw"+str(i)
        xx=x+51*i
        profile(a+" pad",N,[(0,xx,yy,35,88),(24,xx,yy,38,103),
           (77,xx,yy,37,97),(113,xx,yy,31,76)],t,12,.49,4)
        profile(a+" shoe",W,[(19,xx+8*i,yy,32,90),(64,xx+11*i,yy,36,92),
           (107,xx+6*i,yy,34,79),(143,xx,yy,25,48)],t,12,.45,4)
        rect(a+" bumper",M,(xx,yy,9),(64,162,18),t,3)
    hub(k+" wrist",x,yy,120,55,t,1 if x>0 else -1)

def carry_leg(k,s,x,y,yy,top,kz,t,lower,end):
    direction=1 if yy>y else -1
    base=Vector((x,y,top))
    knee=Vector((x,yy,kz))
    axis=(knee-base).normalized()
    # Each of the four removable cuffs travels as a single rigid group when docked.
    center=knee-axis*103
    ring_axis(k+" coupler rim",W,center-axis*28,center+axis*28,90,69,t)
    ring_axis(k+" coupler seam",N,center-axis*12,center+axis*12,94,89,t)
    ring_axis(k+" coupler gold",G,center-axis*6,center+axis*6,95,93,t)
    for i in (-1,1):
        delta=Vector((39*i,0,0))
        link(k+" input"+str(i),G if i==1 else M,base+delta,knee+delta,17,t)
        link(k+" guide"+str(i),M if i==1 else N,base+delta,center+delta,22,t)
    link(k+" strut",K,base,knee,32,t)
    profile(k+" shield",W,[(107,x,yy,60,55),(153,x+s*7,yy,75,76),
       (kz-38,x+s*13,yy,96,91),(kz+32,x,yy,67,69)],lower,12,.55,5)
    for j in (-1,1):
        prism(k+" wedge"+str(j),N,[(x-52,kz-9),(x,kz+12),(x+52,kz-9),(x,134)],yy+min(50*j,97*j),yy+max(50*j,97*j),lower,4)
        prism(k+" inlay"+str(j),M,[(x-20,kz-22),(x+20,kz-22),(x,168)],yy+min(93*j,101*j),yy+max(93*j,101*j),lower,2)
    split_pad(k,x,yy,end)

def forearm181(x,s,p,pivot,upper,lower,hand):
    # Two-channel upper drive, elbow socket and four visible conduction strips.
    for i in (-1,1):
        link(p+" upper link"+str(i),M,(x+i*32,0,pivot),(x+i*32,0,pivot-224),29,upper)
    link(p+" axle spine",N,(x,0,pivot),(x,0,pivot-222),49,upper)
    link(p+" elbow seat",M,(x,0,pivot-147),(x,0,pivot-89),69,upper,32)
    hub(p+" elbow",x,0,pivot-232,76,lower,s)
    plate(p+" breech",W,x,-6,pivot-335,193,247,29,195,lower)
    plate(p+" insert",A,x,-107,pivot-342,149,174,21,12,lower)
    plate(p+" feed",K,x,-115,pivot-350,114,109,13,13,lower)
    for j in range(4):
        rect(p+" circuit"+str(j),G if j%3==0 else E,(x+27*(j-1.5),-124,pivot-349),(11,8,77),lower,1)
    for j in range(3):
        rect(p+" rib"+str(j),M,(x+s*97,-6,pivot-304-31*j),(13,120,12),lower,2)
    link(p+" pivot",N,(x,0,pivot-446),(x,0,pivot-497),90,hand,40)
    ring_axis(p+" collar",M,(x,0,pivot-466),(x,0,pivot-489),99,89,hand)
    ring_axis(p+" stripe",G,(x,0,pivot-476),(x,0,pivot-481),100,98,hand)
    for j in range(7):
        a=j*pi/3
        dx,dy=(59*cos(a),59*sin(a)) if j<6 else (0,0)
        q=(x+dx,dy)
        ring_axis(p+" bore"+str(j),A if j!=6 else M,(*q,pivot-494),(*q,pivot-558),24,16,hand)
        link(p+" recess"+str(j),K,(*q,pivot-500),(*q,pivot-552),15.8,hand,16)


def wheel(n,t,x,y,z,r,w,sign=1,omni=False):
    # Solid tire with two stepped rims and a recessed axle end.
    nstep=24
    join_rings(n+" tyre",N,[[(x+d*w,y+r*q*cos(2*pi*i/nstep),z+r*q*sin(2*pi*i/nstep)) for i in range(nstep)]
        for d,q in ((-.5,.82),(-.38,1),(.38,1),(.5,.82))],t)
    link(n+" boss",A,(x-w*.55,y,z),(x+w*.55,y,z),r*.69,t,16)
    link(n+" shaft",K,(x-w*.6,y,z),(x+w*.6,y,z),r*.46,t,16)
    link(n+" pin",G,(x-w*.65,y,z),(x+w*.65,y,z),r*.27,t,16)
    if omni:
        for j in range(8):
            a=j*pi*.25
            link(n+" vane"+str(j),M,(x-w*.45,y+.8*r*cos(a),z+.8*r*sin(a)),(x+w*.45,y+.8*r*cos(a),z+.8*r*sin(a)),.19*r,t,8)

def logic_leg(k,s,x,y,yy,top,kz,upper,lower,end):
    # Foot, load path and mass distribution are designed together. The same
    # joint can carry two toe pads. Middle is its own support on both tripods.
    kind=number
    width={"00":109,"05":67,"06":135,"07":131,"11":85,"14":80,
           "20":121,"27":91,"30":106,"112":116,"273":113}[kind]
    if s==0:width-=5
    depth={"05":76,"14":80,"06":142,"07":157,"11":96,"27":105}.get(kind,109)
    if s==0:
        link(k+" socket",M,(x,y,top+12),(x,y-14,top-38),68,upper)
    link(k+" stem",N,(x,y,top),(x,yy,kz),38 if kind in ("05","14","11") else thigh,upper)
    for i in (-1,1):
        link(k+" strut"+str(i),G if i<0 else M,(x+43*i,y,top-27),(x+48*i,yy,kz),14,upper)
    hub(k+" pivot",x,yy,kz,min(width-9,66),lower,s or 1)
    def bar(tag,m,dx,z,dx2,z2,r=8,face=1):
        link(k+tag,m,(x+dx,yy-depth*face,z),(x+dx2,yy-depth*face,z2),r,lower,12)
    def cap(tag,dx,z,rad=14,lit=False):
        link(k+tag+" dark",K,(x+dx,yy-depth-1,z),(x+dx,yy-depth-19,z),rad,lower,24)
        link(k+tag+" tip",E if lit else W,(x+dx,yy-depth-20,z),(x+dx,yy-depth-25,z),rad*.56,lower,24)
    if kind=="27":
        # Three distinct thrust bells, one per NOR, with three intakes each.
        # No tread or shoe beneath the bell. All three lips share the datum.
        mid=x+s*31
        profile(k+" nacelle",W,[(46,mid,yy,91,98),(91,mid,yy,106,115),
                (166,x+s*17,yy,99,106),(215,x,yy,61,77)],end,16,.88,5)
        profile(k+" nozzle neck",N,[(19,mid,yy,81,81),(67,mid,yy,83,83)],end,24,.99,3)
        ring_axis(k+" flare",M,(mid,yy,0),(mid,yy,34),87,61,end)
        ring_axis(k+" halo",E,(mid,yy,4),(mid,yy,16),89,85,end)
        ring_axis(k+" aperture",E,(mid,yy,6),(mid,yy,21),60,45,end)
        link(k+" turbine",K,(mid,yy,14),(mid,yy,28),48,end,32)
        for j in range(3):
            a=2*pi*j/3
            xx,dy=mid+27*cos(a),yy+27*sin(a)
            link(k+" inlet"+str(j),G,(xx,dy,10),(xx,dy,21),9,end)
        profile(k+" petal",W,[(64,mid,yy-89,22,28),(115,mid,yy-81,67,49),
               (188,x,yy-50,74,67),(kz-24,x,yy,72,79),(kz+39,x,yy,51,55)],lower,12,.85,4)
        face_ring(k+" NOR rim",A,x,yy-108,218,46,35,13,lower)
        link(k+" gate",K,(x,yy-57,218),(x,yy-119,218),38,lower,32)
        for j in (-1,0,1):
            bar("intake "+str(j),G,j*26,246,0,199,4,1.16)
        cap("invert",0,197,13,True)
        return
    if kind=="30":
        rect(k+" cradle",N,(x,yy,128),(142,260,54),end,9)
        for j in range(4):
            xx=x+(2*(j%2)-1)*58
            cy=yy+(2*(j//2)-1)*79
            wheel(k+" passive "+str(j),end,xx,cy,61,61,67)
            rect(k+" fork"+str(j),M,(xx,cy,112),(46,60,47),end,7)
        if s==1:
            wheel("Single driver",end,0,161,84,84,96)
            link("Central drive arm",N,(0,161,84),(0,60,230),31,end)
            link("Final drive",M,(-113,60,221),(113,60,221),23,end)
        profile(k+" octagon",W,[(139,x,yy,76,108),(204,x,yy,96,118),
            (kz-28,x,yy,99,105),(kz+16,x,yy,65,70)],lower,8,.81,5)
        for j in range(4):
            a=(j-1.5)*32
            bar("lane"+str(j),M,a,197,a,kz-28,9)
            link(k+" bus"+str(j),G,(x+a,yy-110,kz-28),(s*(15+14*j),-163,top-35),7,upper)
        if s==1:lens("Common NAND",0,-171,top-35,45,"hips")
        return
    # A tall, open side-view profile on the logic inputs, lower on drivers.
    shoe={"00":(49,116,55),"05":(48,104,56),"06":(120,160,112),"07":(133,192,136),
          "11":(68,107,69),"14":(44,97,49),"20":(84,132,81),"27":(74,113,65),
          "30":(71,114,87),"112":(76,119,73),"273":(112,143,104)}[kind]
    sw,sd,sz=shoe
    sw+=shoe_margin*.5
    sd+=shoe_margin
    if kind in ("06","11","273","14"):
        count={"06":3,"11":1,"273":2,"14":1}[kind]
        r={"06":54,"11":64,"273":57,"14":42}[kind]
        for j in range(count):
            yy0=yy+(j-(count-1)*.5)*(2*r+12)+(67 if kind=="14" else 0)
            wheel(k+" roller"+str(j),end,x,yy0,r,r,98 if kind!="14" else 71,s,kind=="11")
            for a in (-1,1):
                rect(k+" fork"+str((j,a)),A,(x+a*(69 if kind!="14" else 52),yy0,r+26),(16,45,83),end,4)
        rect(k+" axle box",M,(x,yy,2*r+6),(159,2*r*count+16,32),end,7)
        if kind=="14":
            rect(k+" toe",N,(x,yy-52,38),(112,88,76),end,6)
            rect(k+" toe cowl",W,(x,yy-44,83),(133,94,50),end,7)
    for i in ((-1,1) if kind=="00" else () if kind in ("06","11","273","14") else (0,)):
        sx=x+i*55
        profile(k+" sole"+str(i),N,[(0,sx,yy-18,.89*sw,sd*.86),(16,sx,yy-18,sw,sd),
           (sz*.6,sx,yy-22,sw,sd*.93)],end,12,.52,3)
        profile(k+" shoe"+str(i),A if kind in ("05","14","11") else W,[
          (sz*.55,sx,yy-21,sw,.97*sd),(sz,sx,yy-22,sw*.95,.92*sd),
          (max(103,sz+26),sx,yy,sw*.80,sd*.57)],end,10,.6,4)
    if kind=="07":
        for i in range(3):
            rect(k+" sole rib"+str(i),M,(x,yy-sd-17,27+13*i),(sw*1.38,10,6),end,1)
    def fin(tag,rows,surf=W,steps=12,power=.62):
        profile(k+tag,surf,[(z,x+dx,yy+dy,w,d) for z,dx,dy,w,d in rows],lower,steps,power,4)
    if kind=="00":
        fin(" leaf",[(68,0,0,62,68),(195,0,0,113,111),(kz-54,0,0,105,109),(kz+20,0,0,67,74)],W,14,.89)
        for j in (-1,1):
            a=str(j)
            fin(" fork"+a,[(44,54*j,0,27,46),(116,56*j,-18,52,72),(210,49*j,-8,53,86)],A,8,.84)
        plate(k+" recess",N,x,yy-103,230,132,166,28,28,lower)
        for j in (-1,1):bar("pair"+str(j),G,j*44,289,0,210,8,1.16)
        cap("bubble",0,189,26,True)
    elif kind=="05":
        link(k+" open frame",N,(x,yy,59),(x,yy,kz+8),36,lower)
        fin(" lip",[(57,0,0,38,51),(125,0,0,56,69),(144,0,0,47,60)],W)
        fin(" cowl",[(kz-42,0,0,67,79),(kz+21,0,0,62,65),(kz+58,0,0,43,41)],W)
        for j in (-1,0,1):
            a=str(j)
            link(k+" open"+a,G,(x+j*39,yy-48,111),(x+j*39,yy-48,kz-31),9,lower)
            link(k+" rail"+a,M,(x+j*39,yy-48,112),(x+j*39,yy-48,194),15,lower)
            cap(a,j*39,kz-30,16)
    elif kind in ("06","07"):
        inverse=kind=="06"
        lower_w=72 if inverse else 131
        fin(" driver",[(99,0,0,lower_w,103),(146,0,0,width,depth),
            (kz-32,s*8,0,width*.88,depth*.77),(kz+47,0,0,76,83)],W,8 if inverse else 12,.68 if inverse else .37)
        plate(k+" grille",N,x,yy-depth+7,244,188,188,25,64,lower)
        for j in (-1,0,1):
            a=str(j)
            bar(a+" input",G,52*j,316,52*j,178,13,1.22)
            bar(a+" piston",M,52*j,312 if inverse else 175,52*j,245,18,1.22)
            if inverse:cap(a,52*j,168,20)
        if inverse:
            for i in range(3):
                rect(k+" radiator"+str(i),A,(x+s*113,yy,188+39*i),(48,185,25),lower,4)
        else:
            rect(k+" bridge",A,(x,yy-depth-37,166),(225,29,27),lower,6)
    elif kind in ("11","27"):
        tri=kind=="11"
        fin(" lance",[(52,0,0,39,57),(126,0,0,width*.83,depth*.89),
            (kz-61,0,0,width,depth),(kz+31,0,0,59,73)],W,8 if tri else 16,.62 if tri else .94)
        plate(k+" linkage",N,x,yy-depth+15,223,width*1.38,205,36,43,lower)
        for j in (-1,0,1):
            bar("triple"+str(j),G,j*34,299,j*(34 if tri else 0),169,7,1.13)
        if tri:
            rect(k+" latch",A,(x,yy-depth-12,155),(94,26,29),lower,4)
        else:
            cap("NOR",0,161,29,True)
            face_ring(k+" orbit",A,x,yy-depth-5,224,72,62,12,lower)
    elif kind=="14":
        fin(" threshold",[(46,0,0,28,42),(141,s*9,0,59,69),(kz-28,0,0,80,91),(kz+41,0,0,59,67)],W)
        for j in range(3):
            z=135+j*78
            a=str(j)
            plate(k+" band"+a,N,x,yy-71,z,109,70,17,34,lower)
            for i in (-1,1):
                bar(a+" ledge"+str(i),A,i*43,z+13*i,0,z+13*i,7,1.19)
            bar(a+" step",G,0,z-13,0,z+13,6,1.19)
            cap(a,41,z+13,10)
    elif kind=="20":
        fin(" kite",[(64,0,0,44,75),(202,s*15,0,124,123),(kz+7,0,0,87,93)],W,8,.7)
        prism(k+" plate",A,[(x+u,zz) for u,zz in ((0,87),(-100,230),(-67,328),(67,328),(100,230))],yy-143,yy-56,lower,5)
        for j in range(4):
            bar("fan"+str(j),G,(j-1.5)*36,302,(j-1.5)*9,157,6,1.36)
        lens(k+" invert",x,yy-145,155,27,lower)
    elif kind=="112":
        fin(" bistable",[(59,0,0,62,74),(207,s*14,0,105,108),(kz+38,0,0,67,96)],W,14,.8)
        for j in (-1,1):
            a=str(j)
            bar("latch "+a,A,j*43,130,j*43,kz-48,17)
            cap("Q"+a,43*j,146,22,(j==1)==(yy<0))
        # J / K are the fore / aft inputs of each left and right side.
        face=E if yy<0 else G
        ring_axis(k+" bearing",A,(x+s*83,yy,204),(x+s*121,yy,204),66,42,lower)
        link(k+(" J" if yy<0 else " K"),face,(x+s*80,yy,204),(x+s*120,yy,204),40,lower,24)
        bar("rise",G,-54,309,0,309)
        bar("edge",G,0,309,0,242)
        bar("fall",G,0,242,56,242)
        prism(k+" hook",A,[(x-s*i,j) for i,j in ((48,83),(114,169),(130,256),(97,216))],yy-77,yy+20,lower,4)
    else:
        fin(" register",[(81,0,0,88,101),(155,0,0,113,110),(kz+41,0,0,86,102)],W,8,.43)
        fore=yy<0
        face=-1 if fore else 1
        for i in range(2):
            z=159+82*i
            bit=(0 if s==1 else 4)+(0 if fore else 2)+i
            plate(k+" cell"+str(bit),N,x,yy+face*111,z,163,69,13,31,lower)
            rect(k+" diode"+str(bit),E if i%2 else G,(x+s*26,yy+face*131,z),(77,9,18),lower,1)
            rect(k+" latch"+str(bit),M,(x+s*110,yy,z),(16,127,54),lower,6)
            rect(k+" state"+str(bit),E if i%2 else G,(x+s*120,yy,z),(9,83,13),lower,1)
        if s==1 and fore:rect("Common clear bar",A,(0,-242,top-70),(402,44,34),"hips",6)
