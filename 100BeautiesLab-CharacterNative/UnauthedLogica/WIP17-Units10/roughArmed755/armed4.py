"""755IU armed study. From the repo root, use Blender in background:
--factory-startup --disable-autoexec --offline-mode --python-exit-code 1
--python .../roughArmed755/armed4.py -- [check|preview|final] [shot stem ...]
Geometry in mm, saved in metres. Local front -Y, right arm -X. Static scenes.
"""
import sys
from pathlib import Path
from collections import defaultdict
sys.dont_write_bytecode = True
folder = Path(__file__).resolve().parent
cache = folder.parents[3]/'.cache/units10/armed4'
cache.mkdir(exist_ok=True, parents=True)
args = sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
mode = args[0] if args else 'check'
assert mode in ('check', 'preview', 'final')
# Reuse the approved ID1 construction library, without running its shots.
sys.path.insert(0, str(folder.parent/'755IU/tools'))
sys.argv.append('LD1')
from factory import (A,D,B,P,T, X,Y,Z,O,I, V,M, Carrier, rot, tr, start, textmesh,
                     bpy,bmesh,np,palette,emission,sin,cos,rad,pi)
sys.argv.pop()
from mathutils.bvhtree import BVHTree
start()
R = (-1,1)
F = rot(X,90)
K = 'Black ceramic'
palette[K] = (.004,.006,.011,.22,.58)
emission[B] = .32
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.refresh_devices()
for dev in prefs.devices:
    dev.use = dev.type=='OPTIX' and '5060 Ti' in dev.name
devices = [dev.name for dev in prefs.devices if dev.use]
assert devices
print('OptiX only', devices, flush=True)

def prism(c,name,p,outline,h,mat=A,b=5,q=I):
    n=len(outline)
    v=[V(p)+q@V((x,y,i*h/2)) for i in R for x,y in outline]
    faces=[tuple(range(n)),tuple(range(n,2*n))]
    faces.extend((j,k,k+n,j+n) for j in range(n) for k in [(j+1)%n])
    c.mesh(name,v,faces,mat,b)

def plate(c,name,p,w,l,h,d,mat=A,b=5,q=I):
    x,y=w/2,l/2
    prism(c,name,p,[(-x+d,-y),(x-d,-y),(x,-y+d),(x,y-d),
                    (x-d,y),(-x+d,y),(-x,y-d),(-x,-y+d)],h,mat,b,q)

def beam(c,a,b,w,l,mat=A,edge=7):
    v=V(b)-V(a)
    c.box('spar',V(a)+v*.5,(w,l,v.length),mat,edge,Z.rotation_difference(v))

def boot(c,a,b,r):
    v=V(b)-V(a)
    u=v.normalized()
    c.pin('piston',V(a)+v*.5,r*.73,v.length,D,u)
    c.pin('boot',V(a)+v*.4,r*.93,v.length*.7,K,u)
    for j in range(7):
        c.pin('fold',V(a)+v*(.09+j*.098),r,v.length*.069,D if j in (0,6) else A,u)
    c.pin('stop',V(a)+v*.82,r*.91,v.length*.063,P,u)

def hub(c,p,u,r,lit=False):
    p=V(p)
    c.pin('axle',p,r,32,A,u)
    c.ring('bearing',p+u*13,r*.91,r*.19,16,D,u)
    c.pin('lock',p+u*18,r*.58,14,P,u,12)
    c.pin('lens' if lit else 'nut',p+u*25,r*.38,10,T if lit else D,u,32 if lit else 6)
    if lit:
        c.pin('hot spot',p+u*30,r*.24,5,B,u)
    else:
        c.pin('recess',p+u*30,r*.17,3,K,u,6)

def blank(c,p,w,h):
    x,y,z=p
    plate(c,'blank',p,w,h,13,12,D,3,F)
    for i in R:
        for j in R:
            c.bolt((x+i*(w/2-14),y-7,z+j*(h/2-12)),-Y,5,A)

def grille(c,p,w,n,sign=-1):
    x,y,z=p
    c.box('recess',p,(w+12,10,n*16+10),K,4)
    for j in range(n):
        c.box('louvre',(x,y+sign*6,z+(j-(n-1)/2)*16),(w,13,7),A,2,rot(X,-sign*18))

def numeral(c,code,p):
    textmesh(c,code,90,41,lambda x,y,z:V(p)+V((x,-z,y)),D,True)

# One half of an octagonal rotor. A 180 degree roll supplies the other four.
def barrels(c):
    for y,t,mat in [(-37,82,A),(-83,13,D),(-98,16,P),(-112,13,A),
                    (-382,21,A),(-400,15,D),(-420,25,A)]:
        prism(c,'half collar',(0,y,0),[(0,-139),(63,-139),(139,-63),
              (139,63),(63,139),(0,139)],t,mat,3,F)
    for i in range(4):
        a=rad(i*45-67.5)
        p=100*(X*cos(a)+Z*sin(a))
        c.pin('tube '+str(i+1),p-240*Y,26,414,A,Y,32)
        c.pin('sleeve',p-190*Y,32,151,D,Y)
        for y in (137,155,249,360,446):
            c.pin('band',p-y*Y,33,10,A if y!=360 else P,Y)
        c.pin('bore',p-454*Y,23,24,K,Y)
        c.ring('muzzle',p-475*Y,31,9,50,D,Y)
        c.ring('liner',p-485*Y,22,4,26,A,Y)
        c.ring('heat',p-470*Y,19,4,6,B,Y)
        c.pin('flange',p-437*Y,36,13,A,Y)
    c.box('central spline',(19,-230,0),(38,445,62),A,6)
    c.box('rotor cap',(18,-451,0),(36,14,60),P,5)
    for i in R:
        c.box('runner',(38,-238,i*135),(53,354,20),A,4)
        c.box('filament',(38,-240,i*145),(10,244,4),B,1)
        for y in (-58,-414):
            c.bolt((39,y,i*145),i*Z,7)
    c.box('spine',(136,-222,0),(22,374,80),A,5)
    for j in range(6):
        c.bolt((113,-433,(j%3-1)*33) if j<3 else (113,-119,(j%3-1)*33),-Y,6)

def shoe(c):
    for z,w,l,t,mat in [(-105,264,300,30,A),(-83,260,295,16,D),(-67,248,284,17,P),
                         (20,250,300,159,A),(103,232,278,20,D),(115,202,240,10,A)]:
        plate(c,'receiver',(0,0,z),w,l,t,42,mat,5)
    for i in R:
        x=i*123
        hub(c,(x,0,10),i*X,69)
        for j in R:
            c.bolt((i*125,j*83,61),i*X,9)
        c.box('rib',(i*91,0,120),(15,197,11),D,3)
    c.pin('arm seat',(0,0,122),79,10,K)
    c.ring('keyway',(0,0,127),74,14,14,D)
    c.pin('coupler',(0,0,127),49,10,P,Z,8)
    # End plates are flush so two receivers butt together in series.
    for j in R:
        for i in range(4):
            c.box('vent',(0,j*149,-21+i*21),(130,2,10),K,1)
        for i in R:
            c.box('cheek',(i*79,j*148,15),(11,4,107),D,1.5)

def shin(c):
    boot(c,(0,0,0),(0,0,300),72)
    for i in R:
        c.pin('rod',(i*83,0,148),15,245,D)
        c.pin('sleeve',(i*83,0,185),20,144,A)
        plate(c,'ankle',(0,0,150+i*130),218,174,40,44,A,7)
        c.pin('stop',(i*83,0,114),22,20,P)
    shape=[(-44,-128),(44,-128),(94,50),(75,121),(-75,121),(-94,50)]
    prism(c,'greave',(0,-75,150),shape,52,D,8,F)
    prism(c,'inset',(0,-102,150),[(x*.84,y*.88) for x,y in shape],12,A,4,F)
    c.box('hot channel',(0,-109,146),(15,7,155),B,3)
    for i in R:
        c.bolt((i*48,-109,227),-Y,10)
        c.bolt((i*29,-109,65),-Y,7)

def belt(c):
    plate(c,'pelvis',O,300,212,83,33,A,10)
    plate(c,'flange',(0,0,39),300,222,16,32,D,4)
    blank(c,(0,-108,0),196,56)
    grille(c,(0,106,0),151,3,1)

def sidewall(c):
    plate(c,'pylon',O,70,219,458,21,A,9)
    for i in R:
        plate(c,'cuff',(0,0,i*183),82,227,45,22,D,6)
        plate(c,'seal',(0,0,i*151),78,222,17,21,P,4)
        c.box('rib',(0,i*109,0),(48,15,274),D,5)
        c.box('strip',(0,i*117,0),(15,6,213),B,2)
        for j in R:c.bolt((0,i*114,j*185),i*Y,8,A)
    for j in range(7):
        c.box('heat sink',(35,0,(j-3)*35),(21,160,17),D,4)
    c.box('guide',(-36,0,0),(12,90,423),A,4)
    c.pin('port catch',(-42,0,-22),30,8,D,X)

def hood(c):
    plate(c,'visor half',O,216,275,89,36,A,9)
    plate(c,'brim',(0,-4,39),216,301,18,29,D,4)
    plate(c,'crown',(0,0,55),206,264,22,34,A,5)
    hub(c,(0,-136,-5),-Y,34,True)
    grille(c,(0,137,0),132,3,1)
    for i in R:c.bolt((i*67,-138,0),-Y,8)

kit={}
for name,make in [('Rotor',barrels),('Shoe',shoe),('Shin',shin),
                  ('Belt',belt),('Pylon',sidewall),('Hood',hood)]:
    kit[name]=Carrier(name)
    make(kit[name])

# A nominal core envelope. LD1 keeps its through-window and two 4-line banks.
def core(code):
    c=Carrier('Core.'+code)
    if code=='LD1':
        rows=[(169*sin(rad(i)),169*cos(rad(i))) for i in range(-72,73,4)]
        c.lathe('through window',O,rows+[(161,45),(-161,45)],D,Y,64,True)
        for i in R:
            c.ring('lip',Y*i*154,59,14,16,A,Y)
            c.ring('inner',Y*i*163,48,5,6,D,Y)
            for j in range(4):
                u=rot(Z,i*(28+j*8))@(-Y)
                c.line('bank',[u*(170*cos(rad(a)))+Z*(170*sin(rad(a))) for a in range(-24,25,6)],4.9,B)
            c.pin('side port',i*X*165,33,12,A,X)
            c.ring('contact',i*X*171,23,6,4,D,X)
            c.lathe('cap',O,[(i*174.9*sin(rad(a)),174.9*cos(rad(a))) for a in range(30,91,3)],A,N=48)
            c.ring('trim',Z*i*93,146,7,6,D)
        textmesh(c,'60',58,28,lambda x,y,z:(x,-(174.7**2-x*x-(y+112)**2)**.5-z,y+112),D,True)
    else:
        c.lathe('350 mm envelope',O,[(175*sin(rad(i)),175*cos(rad(i)))
                                     for i in range(-90,91,3)],D,N=64)
    return c

cores={k:core(k) for k in ('LD1','LE2','LR1','LR3')}

def armor(place,form,origin=O,only=None):
    for i in R:
        if only and only!=i:continue
        side='R' if i<0 else 'L'
        def part(key,p,q=I):
            place(kit[key],V(origin)+V(p),q,side+'.'+key)
        roll=rot(Y,180) if i<0 else I
        if form=='stand':
            part('Shoe',(i*155,-28,120))
            part('Shin',(i*155,0,243))
            part('Belt',(i*150,0,560))
            part('Pylon',(i*216,0,812),rot(Z,180) if i<0 else I)
            part('Hood',(i*108,0,1015))
            part('Rotor',(i*249,0,800),rot(X,-90)@roll)
        else:
            # At station zero the two rotor halves form a single octagon.
            # In twin mode the same cradle is centred on just one half.
            y=150 if form=='twin' or i<0 else 450
            part('Rotor',(-i*73 if form=='twin' else 0,0,0),roll)
            part('Shoe',(0,y,0))
            part('Shin',(0,y+150,-190),F)
            part('Belt',(i*185,y,0),rot(Z,90)@rot(X,i*90))
            part('Hood',(-i*191,y,0),rot(Z,90)@rot(X,-i*90))
            if form=='twin':
                part('Pylon',(0,-242,-179),rot(X,90)@rot(Z,90))
            else:
                part('Pylon',(i*180,-242,0),rot(X,90)@roll)

# Rear-loaded, separate 380 mm clear cells. No hidden payload in the spare cell.
def cells(c,code):
    for i in R:
        c.box('side wall',(i*217,214,915),(54,880,437),A,9)
        c.box('deck',(0,214,915+i*213),(490,887,46),A,8)
        for j in range(2):
            y=j*430
            c.box('cheek',(i*249,y,915),(22,344,351),D,9)
            c.box('cheek overlay',(i*261,y,915),(17,303,299),A,7)
            for k in range(6):
                c.box('vent',(i*271,y,842+29*k),(10,180,13),K,4)
            for k in R:
                for t in R:c.bolt((i*270,y+123*k,915+t*121),X*i,10)
        c.box('rear jamb',(i*229,642,915),(74,63,436),D,9)
        for z in (762,1068):c.bolt((i*224,677,z),Y,11,A)
    for y in (-210,215):
        c.box('bulkhead',(0,y,915),(405,40,395),A,6)
    for z in (697,1133):
        plate(c,'belt',(0,210,z),535,925,26,63,D,5)
        plate(c,'gasket',(0,210,z+(20 if z>915 else -20)),511,901,16,49,P,3)
    plate(c,'boot cover',(0,429,1173),494,417,36,44,A,7)
    for j in range(8):
        c.box('radiator',(0,320+j*32,1192),(333,19,12),D,4)
    for i in R:
        c.box('runner',(i*192,433,1193),(23,325,29),A,6)
        for y in (303,565):c.bolt((i*192,y,1208),Z,7)
    for z in (704,1126):
        c.box('hatch rail',(0,666,z),(568,54,36),A,6)
        c.box('track',(0,692,z),(517,9,15),D,3)
    for opened in (False,True):
        hatch=Carrier(code+('.Open' if opened else '.Closed'))
        for i in R:
            x=i*(294 if opened else 99)
            plate(hatch,'sliding door',(x,657,915),198,393,49,20,A,6,F)
            plate(hatch,'face',(x,683,915),166,350,17,21,D,5,F)
            plate(hatch,'shield',(x,694,915),145,313,12,19,A,4,F)
            for j in R:
                hatch.box('shoe',(x,675,915+j*186),(151,48,32),P,5)
                for k in R:hatch.bolt((x+k*49,701,915+j*182),Y,7)
            grille(hatch,(x,700,867),98,7,1)
            hatch.box('lock',(x,704,1014),(88,14,29),B if opened else P,4)
        doors[code,opened]=hatch

def helmet(c,code,top,w):
    # Stepped brim, ear guards and an inset single lens.
    bottom=1150
    height=top-bottom
    for z,r,d,mat in [(bottom+26,.83,61,A),(bottom+60,.93,22,D),(bottom+76,.91,12,P)]:
        plate(c,'neck',(0,-22,z),w*r,359,d,65,mat,4)
    plate(c,'mask',(0,-38,(bottom+74+top-66)/2),w*.88,358,height-140,65,A,9)
    plate(c,'brow',(0,-59,top-62),w,436,29,67,D,5)
    plate(c,'helmet',(0,-39,top-31),w*.94,388,62,66,A,9)
    z=(bottom+78+top-74)/2
    plate(c,'visor',(0,-217,z),w*.59,93,19,29,K,4,F)
    for i in R:
        x=i*w*.43
        plate(c,'ear',(x,-54,z),57,292,height-106,20,A,7)
        hub(c,(x+i*24,-85,z),i*X,49)
        for j in range(3):
            c.box('sensor slit',(i*(70+j*17),-227,z),(8,5,31),D,2)
        c.bolt((i*w*.23,-233,top-31),-Y,9)
    hub(c,(0,-231,z),-Y,52,True)
    numeral(c,{'LE2':'23','LR1':'50','LR3':'53'}[code],(0,-233.1,top-31))
    grille(c,(0,141,z),198,4,1)

def output(c,x,z,y=-302):
    # One annular inversion stage after the sum.
    p=V((x,y,z))
    c.pin('sum',p,47,36,P,Y)
    c.ring('invert',p-Y*20,40,10,15,D,Y)
    c.pin('insulator',p-Y*20,28,13,A,Y)
    c.pin('output',p-Y*27,16,8,T,Y)

def logic(c,code):
    plate(c,'breast',(0,-241,915),548,428,43,61,D,7,F)
    plate(c,'recess',(0,-266,919),503,382,23,47,A,5,F)
    for i in R:
        for j in R:c.bolt((i*188,-278,919+j*161),-Y,10)
    if code=='LE2':
        for i in R:
            x=i*126
            for k in range(4):
                a=x+(k-1.5)*45
                c.pin('NOR input',(a,-293,995),14,159,B)
                c.pin('ferrule',(a,-293,1061),21,28,D)
                c.line('bus',[(a,-294,925),(a,-294,884),(x,-294,825)],11,B)
            output(c,x,817)
        for z,t,mat in [(935,101,P),(985,13,D),(885,13,D)]:
            plate(c,'common shutter',(0,-321,z),641,76,t,27,mat,5)
        for i in R:
            c.box('lock',(i*275,-363,935),(38,14,62),A,5)
            c.bolt((i*275,-372,935),-Y,11)
            for j in range(4):
                c.box('shutter slit',(i*(59+j*45),-359,935),(19,7,54),K,3)
        hub(c,(0,-362,935),-Y,37)
    elif code=='LR1':
        for i in R:
            x=i*122
            for j in R:
                a=x+j*55
                for k in R:
                    u=a+k*23
                    c.pin('input',(u,-298,1032),13,91,B)
                    c.pin('ferrule',(u,-298,1061),19,26,D)
                plate(c,'product',(a,-298,984),83,51,60,13,P,4,F)
                c.line('pair',[(a,-298,974),(a,-298,933),(x,-298,874)],17,B)
                c.bolt((a,-330,984),-Y,10)
            c.pin('merge',(x,-298,870),23,74,D)
            output(c,x,830)
    else:
        for k,(i,j) in enumerate([(-1,1),(1,1),(-1,-1),(1,-1)]):
            x,z=i*141,915+j*65
            n=3 if k==0 else 2
            for a in range(n):
                u=x+(a-(n-1)/2)*36
                c.pin('input',(u,-298,z+j*53),11,93,B)
                c.pin('ferrule',(u,-298,z+j*79),16,25,D)
            plate(c,'product',(x,-296,z),118 if n==3 else 89,43,51,14,P,4,F)
            c.line('merge',[(x,-298,z),(i*80,-298,z),(0,-298,915)],13,B)
            c.bolt((x,-323,z),-Y,10)
        output(c,0,915)
    blank(c,(0,-281,763),152,56)


def leg(c,i,j,code):
    # The four LR3 blades splay fore and aft, LR1 has a reversed knee.
    quad=code=='LR3'
    bird=code=='LR1'
    x=456 if quad else (297 if bird else 234)
    y=(169+j*386) if quad else (-64 if bird else 82)
    hip=V((i*179,157+j*240 if quad else 110,680))
    knee=V((i*(477 if quad else 265),164+j*340 if quad else (311 if bird else 4),
            470 if quad else (438 if bird else 446)))
    ankle=V((i*x,y,127))
    beam(c,hip,knee,145 if not bird else 91,142,A)
    beam(c,hip+Z*46,knee+Z*46,103,117,D)
    boot(c,hip-Y*81,knee-Y*81,35)
    boot(c,knee,ankle,62 if bird else 75)
    c.pin('pivot',knee,98,209,A,X)
    hub(c,knee+X*i*101,i*X,89)
    c.pin('ankle',ankle,69,189,A,X)
    hub(c,ankle+i*X*91,i*X,61)
    if quad:
        # Blade ribs on both faces remain readable in the rear view.
        for sign in R:
            start=knee+Y*sign*73
            end=ankle+Y*sign*127-Z*98
            beam(c,start,end,114,45,D)
            beam(c,start+Y*sign*19,end+Y*sign*19,79,29,A)
            c.line('hot edge',[start+Y*sign*35,end+Y*sign*35],7,B)
        w,l=198,325
    elif bird:
        beam(c,knee+V((0,-65,0)),ankle-Y*61,121,65,A)
        beam(c,knee-Y*100,ankle-Y*96,70,24,D)
        c.line('hot edge',[knee-Y*113,ankle-Y*109],8,B)
        w,l=251,469
    else:
        plate(c,'shin',(i*x,y,266),272,302,302,65,A,15)
        for z,h,mat in [(152,32,D),(357,15,P),(383,39,D)]:
            plate(c,'boot rim',(i*x,y,z),287,323,h,68,mat,6)
        blank(c,(i*x,y-152,270),182,111)
        grille(c,(i*x,y+152,266),147,6,1)
        w,l=344,486
    for z,t,mat in [(21,42,A),(52,22,D),(81,42,A)]:
        plate(c,'sole',(i*x,y-22,z),w,l,t,51,mat,5)
    for k in R:
        c.box('claw',(i*x+k*w*.25,y-l*.5-16,37),(46,83,64),A,8)
        c.box('heat',(i*x+k*w*.25,y-l*.5-58,39),(28,7,33),B,2)
        c.bolt((i*x+k*w*.26,y-l*.32,105),Z,9)

def blade(c,root,tip,w,depth):
    p=V(root)
    v=V(tip)-p
    u=v.normalized()
    horizontal=Y.cross(u).normalized()
    q=M((horizontal,u.cross(horizontal),u)).transposed().to_quaternion()
    L=v.length
    points=[(-w*.38,-25),(w*.38,-25),(w*.5,.24*L),(w*.29,.81*L),
            (0,L),(-w*.31,.74*L),(-w*.5,.22*L)]
    prism(c,'blade',p,points,depth,D,6,q@F)
    for i in R:
        prism(c,'blade cheek',p+q@(Y*i*depth*.5),
              [(x*.78,z*.9) for x,z in points],19,A,4,q@F)
        c.line('heater',[p+q@V((x,i*(depth*.5+10),z)) for x,z in
               [(-w*.26,25),(-w*.29,L*.24),(0,L*.81),(w*.29,L*.24),(w*.26,25)]],6,B)
        c.bolt(p+q@V((0,i*(depth*.5+11),42)),q@(i*Y),11)

def shoulder(c,i,code):
    if code=='LE2':
        # A raised gate frame flanks the common shutter.
        x=i*411
        plate(c,'gate pier',(x,1,1203),268,429,369,47,A,10)
        for z,t,m in [(1082,40,D),(1117,15,P),(1350,32,D),(1383,37,A)]:
            plate(c,'band',(x,1,z),282,451,t,52,m,5)
        for j in R:
            c.box('upright',(x+j*78,-28,1440),(46,135,139),A,6)
            c.bolt((x+j*78,-96,1464),-Y,10)
        c.box('shutter bridge',(x,-28,1483),(180,131,45),P,6)
        blank(c,(x,-217,1238),153,129)
        grille(c,(x,218,1232),143,8,1)
        beam(c,(i*296,-317,940),(x,-126,1100),84,81,A)
    elif code=='LR1':
        for j in R:
            a=(i*(333+53*j),j*79,1100)
            blade(c,a,(i*(536+121*j),j*102,1474 if j>0 else 1385),124,91)
        plate(c,'pivot guard',(i*363,0,1083),227,399,113,40,D,8)
        hub(c,(i*363,-193,1081),-Y,61)
    else:
        plate(c,'pauldron',(i*347,0,1065),222,332,112,54,A,10)
        plate(c,'rim',(i*347,0,1115),231,337,24,55,D,5)
        grille(c,(i*348,-166,1067),110,4)
        blade(c,(i*222,411,1164),(i*528,623,1422),180,112)

reach={'LE2':385,'LR1':240,'LR3':330}
def arm(c,i,code):
    x=i*522
    a=V((i*239,0,1001))
    b=V((x,-53,978))
    socket=i<0 or code=='LR3'
    p=V((x,-318-(reach[code] if socket else 0),952 if socket else 822))
    beam(c,a,b,142,169)
    c.pin('trunnion',b,107,191,A,X)
    hub(c,b+X*i*94,X*i,88)
    boot(c,b,p,74)
    beam(c,b+Z*69,p+Z*69,112,48,D)
    plate(c,'cuff',p,213,228,164,57,A,10)
    plate(c,'wrist band',p-57*Z,225,232,24,58,D,5)
    blank(c,(x,p.y-114,p.z+14),121,65)
    if socket:
        u=(p-b).normalized()
        for along in (.18,.82):
            a=b.lerp(p,along)+Z*92
            c.box('brace',a,(126,37,17),A,4,Z.rotation_difference(Z-u*Z.dot(u)))
            for j in R:c.bolt(a+X*j*42+Z*9,Z,6)
        c.pin('wrist plug',p-Z*92,58,33,P,Z,8)
        c.ring('socket',p-Z*92,88,23,29,A)
        for j in R:
            c.pin('X pair',p+V((j*29,-109,-23)),20,21,D,Y)
            c.pin('port',p+V((j*29,-121,-23)),14,8,B,Y)
            c.box('jaw',p+V((j*102,0,-95)),(22,133,37),A,6)
            c.bolt(p+V((j*114,0,-95)),X*j,11)
    else:
        blade(c,p-Z*61,(i*651,-461,227),191,86)
        hub(c,p+X*i*103,i*X,61)
    # No socket on the blade arm.
    shoulder(c,i,code)

doors={}
hosts={}
for code in ('LE2','LR1','LR3'):
    c=hosts[code]=Carrier(code)
    cells(c,code)
    logic(c,code)
    helmet(c,code,1510,{'LE2':437,'LR1':385,'LR3':478}[code])
    for i in R:
        for j in (R if code=='LR3' else [0]):leg(c,i,j,code)
        arm(c,i,code)
    if code=='LR3':
        # Keep the four-to-one plate above the forward leg yokes.
        plate(c,'lower breast',(0,-119,656),456,349,59,68,A,9)
        for i in R:
            hub(c,(i*154,-290,655),-Y,42,True)
    if code=='LR1':
        for i in R:
            blade(c,(i*228,352,712),(i*314,628,278),123,83)

# Save a separate scene per physical configuration. Objects are linked by mesh
# across scenes, with scale baked once, and grouped by assembly in the Outliner.
def geometry(mesh):
    arr=np.empty(len(mesh.vertices)*3,'f')
    mesh.vertices.foreach_get('co',arr)
    return arr.reshape((-1,3)).astype(float)

meshes={m for c in [*kit.values(),*hosts.values(),*doors.values(),*cores.values()] for m in c.parts}
vertices={m:geometry(m) for m in meshes}
for m in meshes:m.transform(M.Scale(.001,4))
volumes={}
for c in kit.values():
    for m in c.parts:
        bm=bmesh.new()
        bm.from_mesh(m)
        assert all(e.is_manifold for e in bm.edges),m.name
        volumes[m]=bm.calc_volume(signed=True)*1e9
        assert volumes[m]>0,m.name
        bm.free()
for key,c in cores.items():
    maximum=max(np.linalg.norm(vertices[m],axis=1).max() for m in c.parts)
    print('core radius',key,maximum)
    assert maximum<=175.01
scenes={}
shots={}
reports={}
inventories={}
world=bpy.data.worlds.new('Sky')
if not world.use_nodes:world.use_nodes=True
sky=world.node_tree.nodes['Background'].inputs
sky[0].default_value=(.69,.80,1,1)
sky[1].default_value=.49
def studio(s):
    s.render.engine='CYCLES'
    s.cycles.device='GPU'
    s.cycles.samples=12 if mode=='preview' else 192
    s.cycles.use_adaptive_sampling=True
    s.cycles.adaptive_threshold=.016
    s.cycles.max_bounces=4
    s.cycles.use_denoising=True
    s.cycles.denoiser='OPTIX'
    s.cycles.denoising_use_gpu=True
    s.render.resolution_x=1000
    s.render.resolution_y=1200
    s.render.resolution_percentage=45 if mode=='preview' else 100
    s.render.film_transparent=True
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_mode='RGBA'
    s.view_settings.view_transform='AgX'
    s.view_settings.look='AgX - Medium High Contrast'
    s.world=world
    s.unit_settings.system='METRIC'
    s.unit_settings.length_unit='MILLIMETERS'
    for pos,power,size,color in [((-3,-4,6),480,4,(1,.93,.86)),((4,-1,3),290,3,(.78,.87,1)),
                                ((1,4,4),630,3,(.87,.95,1)),((-4,1,2),280,3,(.78,.87,1))]:
        data=bpy.data.lights.new('Softbox','AREA')
        data.energy=power
        data.size=size
        data.color=color
        ob=bpy.data.objects.new('Softbox',data)
        s.collection.objects.link(ob)
        ob.location=pos
        ob.rotation_euler=(Z*.75-ob.location).to_track_quat('-Z','Y').to_euler()

def build(label):
    s=bpy.context.scene if not scenes else bpy.data.scenes.new(label)
    s.name=label
    scenes[label]=s
    studio(s)
    groups=defaultdict(list)
    inventory={}
    def place(c,p=O,q=I,key=None):
        k=key or c.key
        col=bpy.data.collections.new(label+' '+k)
        s.collection.children.link(col)
        for j,m in enumerate(c.parts):
            uid=f'{k}.{j:03d}'
            ob=bpy.data.objects.new(label+' '+uid+' '+m.name,m)
            col.objects.link(ob)
            ob.matrix_world=tr(V(p)*.001,q)
            assert max(abs(a-1) for a in ob.scale)<1.e-5
            a=np.array(ob.matrix_world)
            v=vertices[m]@a[:3,:3].T+a[:3,3]*1000
            groups[k].append((m,v))
            if key:
                ob['armor_id']=uid
                assert uid not in inventory
                inventory[uid]=m
    code=label[:3]
    if label=='LD1-armed':
        place(cores['LD1'],(0,0,790))
        armor(place,'stand')
    elif label=='LD1-gatling':
        armor(place,'gatling')
    elif label=='LD1-twin':
        for i in R:armor(place,'twin',(i*245,0,i*250),i)
    else:
        docked=label.endswith('LD1')
        place(hosts[code])
        place(doors[code,docked])
        place(cores[code],(0,0,915))
        if docked:
            place(cores['LD1'],(0,430,915))
            if code=='LR3':
                for i in R:armor(place,'twin',(i*522,-468-reach[code],712),i)
            else:armor(place,'gatling',(-522,-468-reach[code],712))
    if inventory:inventories[label]=inventory
    points=np.vstack([v for g in groups.values() for m,v in g])
    size=np.ptp(points,axis=0)
    print(label,'XYZ mm',size,flush=True)
    reports[label]={'dimensions_mm':size.tolist()}
    if label=='LD1-twin':
        for i in 'RL':
            pts=np.vstack([v for k,g in groups.items() if k.startswith(i+'.') for m,v in g])
            assert abs(np.ptp(pts[:,1])-800)<.01
    elif label=='LD1-gatling':assert abs(size[1]-1100)<.01
    else:
        assert abs(points[:,2].min())<.01
        assert abs(size[2]-(1300 if code=='LD1' else 1510))<.01
    if code!='LD1':
        # Nearest triangle, including the installed weapon and both door states.
        for y in (0,430):
            pos=V((0,y,915))
            nearest=1000
            hit=None
            for k,entries in groups.items():
                if k.startswith('Core.'):continue
                for m,v in entries:
                    gap=np.maximum(v.min(0)-pos,np.array(pos)-v.max(0))
                    if np.linalg.norm(np.maximum(0,gap))>=nearest:continue
                    tree=BVHTree.FromPolygons(v,[f.vertices[:] for f in m.polygons])
                    dist=tree.find_nearest(pos)[3]
                    if dist<nearest:nearest,hit=dist,m.name
            print('clearance',y,nearest-175,hit)
            assert nearest>=189.95
            reports[label]['radial_clearance_mm_'+str(y)]=nearest-175
    if label.endswith('armed'):
        poses=[(label+'-stand',(-.39,-1,.36)),(label+'-back',(.61,1,.43))]
    else:
        poses=[(label,(-1,-.83,.62) if code=='LD1' else (-.31 if code=='LR3' else -.54,-1,.39))]
    for name,direction in poses:
        q=(-V(direction)).to_track_quat('-Z','Y')
        local=points@np.array(q.to_matrix())
        center=(local.max(0)+local.min(0))*.0005
        extent=np.ptp(local,0)*.001
        cam=bpy.data.objects.new(name,bpy.data.cameras.new(name))
        s.collection.objects.link(cam)
        cam.data.type='ORTHO'
        cam.rotation_euler=q.to_euler()
        cam.location=q@(V(center)+Z*6)
        if not s.camera:s.camera=cam
        shots[name]=(s,cam,max(extent[1],extent[0]*1.2))
        print(name,'frame',extent[:2])
    audit(label,groups)
    return groups

def audit(label,groups):
    # Detect separated shells and check arm interfaces independently of camera occlusion.
    items=[(k,m,v) for k,g in groups.items() for m,v in g if not k.startswith('Core.')]
    lo=np.array([v.min(0) for _,_,v in items])
    hi=np.array([v.max(0) for _,_,v in items])
    trees=[BVHTree.FromPolygons(v,[f.vertices[:] for f in m.polygons],epsilon=.05)
           for _,m,v in items]
    ids=np.arange(len(items))
    contacts=set()
    for i,(k,m,v) in enumerate(items):
        for j in np.flatnonzero(np.all((lo[:i]<hi[i]+.1)&(hi[:i]>lo[i]-.1),axis=1)):
            h,t,_=items[j]
            cross=(m in volumes)!=(t in volumes)
            if ids[i]==ids[j] and not cross:continue
            if trees[i].overlap(trees[j]):
                ids[ids==ids[j]]=ids[i]
                if cross:contacts.add((m.name,t.name))
    clusters=sorted(([items[i][1].name for i in np.flatnonzero(ids==a)] for a in set(ids)),key=len,reverse=True)
    print('clusters',label,[(len(g),g[:2]) for g in clusters[:22]],flush=True)
    print('contacts',label,sorted(contacts),flush=True)
    assert len(clusters)==(2 if label=='LD1-twin' else 1), label
    if label.endswith('-LD1'):
        assert len(contacts)==(4 if label.startswith('LR3') else 2)
        assert all((a,b.split('.',1)[0][4:]) in {('Shoe keyway','socket'),('Shoe coupler','wrist plug')} for a,b in contacts)


for label in ['LD1-armed','LD1-gatling','LD1-twin']+[n+'-armed'+suffix for n in hosts for suffix in ('','-LD1')]:
    build(label)
ref=inventories['LD1-armed']
assert len(inventories)==6 and all(inv==ref for inv in inventories.values())
totals={i:sum(volumes[m] for k,m in ref.items() if k.startswith(i+'.')) for i in 'RL'}
assert abs(totals['L']-totals['R'])<1e-4
print('Identical meshes',len(ref),'half volumes mm3',totals,flush=True)
import json
(cache/'checks.json').write_text(json.dumps(dict(scenes=reports,volumes_mm3=totals,
    parts={k:[m.name,np.ptp(vertices[m],axis=0).tolist()] for k,m in ref.items()}),indent=2))
scale=round(max(fit for _,_,fit in shots.values())*1.1,3)
print('ortho height',scale,flush=True)
for s,cam,_ in shots.values():cam.data.ortho_scale=scale
if mode=='final':
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                space=area.spaces.active
                space.overlay.show_extras=False
                space.overlay.show_floor=False
                space.shading.color_type='MATERIAL'
                space.shading.show_cavity=True
                space.region_3d.view_location=(0,0,.55)
                space.region_3d.view_distance=3.2
                space.region_3d.view_rotation=shots['LD1-armed-stand'][1].rotation_euler.to_quaternion()
    bpy.ops.wm.save_as_mainfile(filepath=str(folder/'armed4.blend'),compress=True)
if mode!='check':
    for name,(s,cam,_) in shots.items():
        if args[1:] and name not in args[1:]:continue
        s.camera=cam
        s.render.filepath=str((cache if mode=='preview' else folder)/(name+'.png'))
        print('Rendering',name,s.cycles.device,devices,flush=True)
        bpy.ops.render.render(scene=s.name,write_still=True)

