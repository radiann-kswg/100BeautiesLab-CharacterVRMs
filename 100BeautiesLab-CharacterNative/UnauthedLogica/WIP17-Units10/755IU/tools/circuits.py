"""Front carriage geometry before projection onto the spherical casting."""
from factory import *

def bore(c,sign):
    # Sliding concentric liners, with a clear central passage and no centre post.
    r=43 if sign==-1 else 49
    c.ring('bore liner',Y*sign*85,r,4,150,D,Y,56)
    c.ring('collar',Y*sign*150,55,55-r+3,18,A,Y,56)
    c.ring('seal',Y*sign*159,52,52-r+2,8,D,Y,56)
    c.ring('lip',Y*sign*164,53,5,6,A,Y,56)
    for j in range(8):
        a=j*pi/4
        c.bolt((50*sin(a),sign*167,50*cos(a)),sign*Y,2.5)
    for d in (-1,1):
        c.box('strut',(d*56,sign*142,0),(27,20,113),D,8)
        c.box('saddle',(0,sign*145,d*55),(111,15,26),D,6)
    c.box('bib',(0,sign*142,-79),(116,14,52),D,6)
    if sign==1:
        for i in range(4):c.box('heat vent',(0,152,-63-10*i),(64,7,5),A,2)

def variant(c):
    if n=='LD1':
        bore(c,-1)
        for s in (-1,1):
            x=s*89
            c.box('input bank',(x,-147,-3),(68,19,135),A,8)
            c.box('insulator',(x,-157,-4),(59,6,103),D,3)
            for i in range(4):
                u=x+13*(i-1.5)
                c.line('input',[(u,-148,55),(u,-163,45),(u,-163,-43),(u,-150,-54)],5.0,B)
                for d in (-1,1):c.pin('collar',(u,-163,32*d),6,6,A)
            c.box('terminal',(x,-159,-53),(62,14,17),P,5)
            x=s*132
            c.box('side dock',(x,-147,0),(42,21,92),D,8)
            for d,name in [(1,'X'),(-1,'/X')]:
                port(c,(x,-158,d*20),15)
                stamp(c,name,(x,-158.1,d*39),15,7,A)
        c.box('legend',(0,-153,-71),(75,12,25),A,5)
        stamp(c,cyr,(0,-159.2,-71),52,17)
    else:
        logic(c)


def logic(c):
    if n=='LE2':
        for s in (-1,1):
            x=s*60
            c.box('strobe well',(x,-147,-7),(104,12,131),D,5)
            for i in range(4):
                u=s*(22+22*i)
                c.line('NOR input',[(u,-146,57),(u,-158,48),(u,-158,-59),(u,-144,-76)],6,B)
                for d in (-1,1):c.pin('coupling',(u,-158,d*43),7.5,9,A)
            c.box('gate post',(s*108,-154,-6),(23,17,135),A,6)
            for d in (-1,1):c.bolt((s*108,-162,d*48),-Y,4)
            c.pin('hinge',(s*107,-161,0),16,15,D,Y)
            c.bolt((s*107,-168,0),-Y,8,A)
        c.box('gate',(0,-164,0),(191,11,23),P,4)
        c.box('catch',(0,-165,0),(20,12,46),A,4)
        c.bolt((0,-171,0),-Y,5)
        c.box('legend',(0,-157,47),(71,15,23),A,4)
        stamp(c,cyr,(0,-164.7,47),51,16)
    elif n=='LR1':junctions(c)
    else:collector(c)

def gate(c,s):
    # Deployable rectangular shoulder yoke, swung around its two captive pins.
    center=V((s*9,23,15))
    poses=[m@tr(center,rot(X,101*(1-smooth(i+1,38,76)))) for i,m in enumerate(c.frames)]
    g=Carrier(c.key+'Gate',parent=c.key,poses=poses)
    c.pin('support',center,12,54,D,X)
    for d in (-1,1):
        g.pin('hub',X*d*22,14,11,A,X)
        g.bolt(X*d*28,X*d,6)
        g.box('stile',(d*22,0,38),(12,17,77),A,4)
        g.box('recess',(d*22,-8,49),(4,3,36),D,1)
    g.box('lintel',(0,0,77),(56,18,15),A,4)
    g.box('gate insert',(0,0,68),(34,13,9),P,3)


def junctions(c):
    for s in (-1,1):
        x=s*64
        c.box('channel',(x,-148,-5),(111,12,131),D,5)
        for d in (-1,1):
            for j in (-1,1):
                u=x+d*36+j*7
                c.line('pair',[(u,-144,56),(u,-159,44),(u,-159,28),(x+j*7,-159,-10)],5.6,B)
                c.pin('union',(u,-159,38),7,8,A)
        c.pin('collector',(x,-158,-9),20,19,P,Y)
        c.ring('trim',(x,-166,-9),17,4,4,A,Y)
        c.bolt((x,-168,-9),-Y,7,D)
        c.pin('downpipe',(x,-158,-47),10,52,P)
        c.ring('fitting',(x,-158,-65),12,4,7,A)
        c.box('foot',(x,-151,-77),(45,23,15),A,5)
        for j in (-1,1):c.bolt((x+j*15,-162,-77),-Y,3)
    c.box('legend',(0,-156,-22),(61,16,27),A,4)
    stamp(c,cyr,(0,-164.25,-22),47,16)

def fork(c,s):
    anchor=V((s*6,25,11))
    poses=[m@tr(anchor,rot(X,104*(1-smooth(i+1,36,71)))) for i,m in enumerate(c.frames)]
    g=Carrier(c.key+'Fork',parent=c.key,poses=poses)
    c.pin('root bearing',anchor,15,34,D,X)
    g.pin('riser',Z*21,12,48,P)
    g.pin('divider',Z*42,16,21,D,Y)
    for d in (-1,1):
        u=V((d*28,0,81))
        g.line('manifold',[Z*36,(d*28,0,63),u],8.5,A)
        g.line('pipe',[Z*38-7*Y,(d*28,-7,63),u-7*Y],4,B)
        g.ring('vent',u,11,5,9,D)
        g.ring('rim',u+4*Z,11,4,3,A)


def collector(c):
    # Paired rear feeds enter above the front banks. Front -X carries three.
    c.pin('logic collector',(0,-151,0),61,19,P,Y,48)
    c.ring('guard',(0,-160,0),52,5,7,A,Y,48)
    c.pin('link block',(0,-161,0),43,8,D,Y,48)
    for s in (-1,1):
        port(c,(s*20,-165,0),17)
        for j in (-1,1):
            channels=3 if s==j==-1 else 2
            for i in range(channels):
                u=12*(i-(channels-1)/2)
                x=s*(78 if j<0 else 111)+u
                if j<0:
                    path=[(x,-139,-91),(x,-161,-74),(x,-161,-52),(s*33+u,-155,-34)]
                else:
                    path=[(x,-141,-39),(x,-158,-14),(x,-158,38),
                          (s*84+u,-158,54),(s*33+u,-155,29)]
                c.line('bank %d %d input %d'%(s,j,i),path,4.85,B)
                c.pin('gland',(x,-160,-64 if j<0 else 17),5.8,7,A)
    c.box('legend',(0,-158,51),(67,15,24),A,5)
    stamp(c,cyr,(0,-165.65,51),50,17)

def harness(c,root):
    # Fixed runners feed each hip. The moving end of each bundle is captured
    # by the long axial ferrules and travels with the front plate.
    for s in (-1,1):
        for j in (-1,1):
            count=3 if s==j==-1 else 2
            for i in range(count):
                u=12*(i-(count-1)/2)
                a=(s*(78 if j<0 else 111)+u)/158
                e=(-91 if j<0 else -39)/158
                r=139 if j<0 else 141
                x=r*sin(a)*cos(e)
                z=r*sin(e)
                y=-r*cos(a)*cos(e)
                c.pin('feed rail',(x,y+21,z),4.2,48,B,Y)
                end=(s*72+u*.7,j*43,-73)
                root.line('feed %d %d %d'%(s,j,i),[(x,y+17,z),(x,43*j,z),end],4.5,B)
                root.ring('coupler',(x,y+23,z),6,2,11,D,Y)

