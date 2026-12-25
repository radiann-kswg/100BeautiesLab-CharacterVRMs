from factory import *
pilot = n == 'ID1'
if pilot:
    import clearance_id1 as fit
sides=(-1,1)
quad=n=='LR3'
base=350


def curve_panel(parts,sign):
    for m in parts:
        if m.name.startswith('SpineCase radiator') or 'bore liner' in m.name:continue
        bm=bmesh.new();bm.from_mesh(m)
        for i in range(4):
            edges=[e for e in bm.edges if e.calc_length()>15]
            if not edges:break
            bmesh.ops.subdivide_edges(bm,edges=edges,cuts=1,use_grid_fill=True)
        for v in bm.verts:
            x,y,z=v.co
            a=x/158;e=z/158;r=abs(y)
            v.co=(r*sin(a)*cos(e),sign*r*cos(a)*cos(e),r*sin(e))
        bm.to_mesh(m);bm.free();m.update()
        m.set_sharp_from_angle(angle=.64)

def arms(root):
    for s,a,side in [(1,0,'left'),(-1,180,'right')]:
        p=point(a,42,112)
        c=Carrier(side+'Shoulder',p,(s*147,0,61),t=(1,29) if pilot else (6,40),parent='chest')
        axis=point(a,42,1)
        c.plate('pauldron',(a-30.6,a+30.6),(24.3,59.7))
        for e in (25.7,56.5):
            c.plate('rim',(a-30,a+30),(e,e+1.65),D,167.5,5)
        origin = fit.shoulder(c,s,axis) if pilot else O
        if not pilot:
            c.lathe('cup',O,[(-6,42),(-3,54),(3,55),(14,52),(26,44),(39,29),(44,15),(44,9),(34,22),(21,39),(0,49),(-6,38)],A,axis,40,True)
        for angle in (-19,0,19):
            c.plate('lining',(a+angle-9.3,a+angle+9.3),(20 if pilot and angle else 26,57),A,163,13)
        if not pilot:
            c.pin('knuckle',O,29,52,D,Y)
            c.ring('pivot',-Y*25,22,6,7,B,Y)
            c.bolt(-Y*29,-Y,9)
            c.pin('shoulder axle',X*(-s*20),15,54,D,X)
            for i in range(5):c.ring('bellows',X*(-s*(11+6*i)),19,6,4,D,X)
        for d in sides:
            for e in (30,52):
                r=point(a+d*26,e);c.bolt(r-p,r.normalized(),3.6)
        if n=='LE2':
            from circuits import gate
            gate(c,s)
        elif n=='LR1':
            from circuits import fork
            fork(c,s)
        if s==1:
            textmesh(c,'AM-LG 755IU.'+n,69,9,lambda x,y,z:point(-12+x*.43,40+y*.34,166.3+z)-p)
        w=Carrier(side+'Hand',point(a,-26,140),(s*(197 if quad else 186),-29,-96),
                  rot(Z,s*90)@rot(X,26),I,(4,37) if pilot else (9,55),parent=side+'LowerArm')
        for d in sides:w.plate('hand guard',sorted([a+d*10.1,a+d*12.75]),(-42.7,-10.3),D)
        w.plate('cuff',(a-10.2,a+10.2),(-16,-10.3),D)
        w.plate('heel',(a-10.2,a+10.2),(-42.7,-39),D)
        w.box('palm',(0,3,1),(60,21,72),D,7)
        w.box('palm backing',(0,-5,0),(57,14,74),D,6)
        w.box('wrist lip',(0,-13,31),(46,15,11),D,4)
        w.box('bottom lip',(0,-13,-32),(43,14,11),D,4)
        for d in sides:w.box('knuckle',(d*27,-12,0),(7,18,63),D,3)
        w.pin('wrist',(0,3,37),13,23,A,Y)
        w.bolt((0,-9,37),-Y,6)
        mark_start=len(w.parts)
        w.box('catch',(0,-7,1),(52,7,60),A,3)
        w.box('matrix',(0,-11,1),(48,4,56),D,1.8)
        if s==-1 and n in ('LE2','LR1'):
            for j in sides:port(w,(0,-14,1+j*14),13)
        else:
            for j in sides:
                for i in range(4):w.box('contact',((i-1.5)*11,-14,1+j*13),(6,4,15),B,1.3)
        for j in sides:
            for d in sides:w.bolt((j*24,-10,d*29),-Y,2.4,B)
        for m in w.parts[mark_start:]:m.transform(M.Translation(-Y*4))
        # Upper segment and sliding brass piston follow the two measured centres.
        for j in range(2):
            poses=[]
            for k in range(88):
                l,r=c.at(k,origin),w.at(k,(0,3,38))
                v=r-l
                assert 64<v.length<146,(k,v.length)
                poses.append(tr(l if j==0 else r,Z.rotation_difference(v)))
            rod=Carrier(side+('UpperArm' if j==0 else 'LowerArm'),poses=poses,parent=c.key if j==0 else side+'UpperArm')
            if not j:
                rod.ring('sleeve',45*Z if pilot else 39*Z,11,3,66 if pilot else 78,B)
                for d in range(6):rod.ring('flex boot',Z*((20 if pilot else 13)+5*d),13 if pilot else 14,4,3.7,D)
                rod.ring('stop',74*Z,13,4,7,D)
            else:
                rod.pin('piston',-37*Z,7,74,B)
                rod.ring('socket',-9*Z,11,5,12,D)
        if pilot:
            fit.split_link('Yoke'+side,root,(s*97,38,54),c,origin+Y*23,37,Y+Z*.4,4.5,D)
        else:
            link('Yoke'+side,root,(s*85,0,54),c,O,38,Y,7)

def legs(root):
    for s in sides:
        for j in (sides if quad else (0,)):
            side=('left' if s>0 else 'right')+('Rear' if j>0 else '')
            x=s*(80 if not quad else 87 if j<0 else 153)
            y=j*89
            p=V((s*(40 if not quad else 42),j*42,-99 if quad else -108))
            foot=V((x,y,-base))
            hip=V((s*72,j*43,-73))
            if pilot:
                p=V((s*58,0,-112))
                upper=Carrier(side+'UpperLeg',(s*71,0,-40),hip,t=(23,85))
            else:
                upper=Carrier(side+'UpperLeg',(s*61,j*37,-72),hip,t=(27,54))
            upper.pin('bearing',O,19 if pilot else 26,51,D,X)
            upper.ring('cap',X*s*26,21,6,7,A,X)
            upper.bolt(X*s*29,X*s,9,B)
            upper.pin('pelvic rail',Y*(-j*21),12,52,D,Y)
            lower=Carrier(side+'LowerLeg',p,foot+Z*83,t=(23,85),parent=upper.key)
            if pilot:
                fit.shin(lower,s)
            else:
                lower.pin('carrier',O,22,49,D)
                for a0 in (0,180):
                    d=1 if not a0 else -1
                    lower.lathe('inner leaf',O,[(-44,6,9,d*15,0),(-13,11,21,d*23,0),(32,12,25,d*25,0),
                        (60,10,22,d*30,0),(87,6,15,d*34,0),(105,1,2,d*35,0)],A,N=20)
                lower.ring('seal',-Z*15,24,5,5,B)
            for k in range(4):
                if pilot:
                    fit.slide(side,k,upper,lower)
                    continue
                plans=[]
                for i in range(88):
                    l,r=upper.at(i),lower.at(i)
                    v=r-l
                    assert v.length<223
                    plans.append(tr(l+v*(.13+.245*k),Z.rotation_difference(v)))
                sleeve=Carrier(side+'Slide'+str(k),poses=plans,parent=upper.key)
                r=31-5*k
                sleeve.ring('runner',O,r,3.4,58,A if k<2 else D)
                sleeve.ring('shoulder',Z*23,r+1.4,4,7,D)
                if not k:
                    sleeve.lathe('thigh',O,[(-28,27),(-17,33),(12,36),(26,34),(30,32),(27,30),(-25,29)],A,loop=True)
                if k==2:
                    for i in range(6):sleeve.ring('boot',Z*(i*7-19),24,6,4,D)
            toe=Carrier(side+'Foot',p+V((0,0,-31 if pilot else -25)),foot,t=(23,85),parent=lower.key)
            toe.lathe('sole',O,[(0,13),(4,19),(11,20),(19,16),(24,12)],D)
            toe.pin('ankle',Z*36,9,59,B)
            toe.ring('heel',Z*13,21,5,6,A)
            for x0 in (-12,0,12):
                toe.box('ice claw',(x0,-16,6),(8,19,12),D,2,rot(X,0))
            first=(0 if s==1 else 180)+(-90 if j<=0 else 0) if s==1 else (90 if j>=0 else 180)
            count=3 if quad else 6
            for k in range(count):
                a=first+15+30*k
                heading=(0 if s==1 else 180)+(k-(count-1)/2)*360/count
                # Midpoint rocker carries the underside shell up to the shin.
                bearing=point(a,-66.5,156)
                pivot=foot+Z*73+polar(heading)*(48 if not quad else 39)
                q=rot(Z,heading)@rot(Y,-54)@rot(Z,-a)
                pet=Carrier(side+'Leaf'+str(k),bearing,pivot,I,q,(27,84),parent=lower.key)
                if pilot:fit.fan(pet,lower,heading)
                pet.plate('petal',(a-14.72,a+14.72),(-89.94,-43.28))
                pet.plate('edging',(a-14.5,a+14.5),(-46,-43.5),D,166.8,4)
                pet.plate('return',(a-14.5,a-12.6),(-78,-46.2),D,166.27,4)
                for angle in (a-9,a+9):
                    v=point(angle,-50)
                    pet.bolt(v-bearing,v.normalized(),3.3)
                pet.pin('hinge',O,8,23,D,polar(a+90))
                pet.box('lug',point(a,-66.5,157)-bearing,(13,21,12),D,2,rot(Z,a))
                anchor=polar(heading)*19
                if pilot:
                    fit.split_link(side+'Tie'+str(k),lower,anchor,pet,O,35,Z+polar(heading)*.8,2.4,B)
                else:
                    link(side+'Tie'+str(k),lower,anchor,pet,O,36 if not quad else 32,Z,2.8,B)


def helmet(root):
    top=H-base
    cap=Carrier('head',Z*166,Z*top,t=(1,43) if pilot else (1,52),parent='neck')
    cap.lathe('crown',O,[(-23,77),(-22,83)]+[(-166+166*cos(rad(a)),166*sin(rad(a))) for a in range(30,0,-2)]+[(0,.1)],A,N=64)
    cap.ring('lower return',-Z*23,82,8,5,D,Z,64)
    textmesh(cap,number,60,27,lambda x,y,z:(x,y-28,sqrt(166**2-x*x-(y-28)**2)-165.83+z),D,True)
    for a in range(0,360,60):
        v=point(a,65);cap.bolt(v-166*Z,v.normalized(),3.1)
    depth=top-119
    face=Carrier('neck',Z*(166-depth),Z*119,t=(1,43) if pilot else (1,52),parent='chest')
    face.lathe('chin',O,[(0,68),(2,80),(6,87),(15,88),(17,86),(17,69)],A,N=56,loop=True)
    face.pin('mast socket',Z*5,70,12,D)
    face.pin('visor',Z*29,85,29,D,Z,64)
    face.lathe('brim',O,[(42,78),(42,92),(44,94),(48,93),(63,86),(66,81),(66,75)],A,N=64,loop=True)
    face.ring('gasket',Z*66,79,9,5,D,Z,56)
    face.ring('forehead seam',Z*45,94,3,1.7,D,Z,64)
    textmesh(face,number,49,14,lambda x,y,z:(x,-sqrt((89.3-.465*y+z)**2-x*x),y+56),D,True)
    face.pin('ocular', (0,-85,29),12,9,D,Y)
    face.ring('optic rim',(0,-89,29),10,2,3,B,Y)
    face.pin('lens',(0,-91,29),7.9,4,T,Y)
    for s in sides:
        face.box('ear return',(s*84,0,30),(17,61,52),A,8)
        face.pin('ear axle',(s*92,0,29),22,9,D,X)
        face.ring('ear cover',(s*97,0,29),18,5,6,A,X)
        face.bolt((s*98,0,29),s*X,8,B)
        for j in sides:face.bolt((s*93,j*22,48),s*X,3)
        for i in range(4):
            a=rad(57+8*i)
            face.box('exhaust',(s*85*sin(a),85*cos(a),54),(4,6,10),D,1.6,rot(Z,-s*(57+8*i)))
    face.pin('deck',Z*65,77,7,D)
    if n=='ID1':
        cap.lathe('canopy',O,[(-111,75),(-109,77),(-48,77),(-32,76),(-21,73),(-20,71),(-32,74),(-48,75)],G,N=64,loop=True)
        for x in (-45,-15,15,45):
            p=V((x,-14,70))
            face.pin('socket',p,14,12,D)
            face.ring('contact',p+Z*6,13,3,4,B)
            face.lathe('tube',p,[(6,13),(63,13),(70,11),(75,6),(76,1)],G,N=20)
            face.line('filament',[p+V((10*cos(k*pi/16),-8,38+25*sin(k*pi/16))) for k in range(33)],2.15,B)
            face.pin('anode',p+Z*35,1.45,69,B)
            face.pin('feed',p+Z*10,3,16,B)
        for s in sides:face.pin('canopy pillar',(s*47,47,113),4,91,D)
    else:
        cap.lathe('helmet',O,[(65-depth,77),(70-depth,81),(-30,81),(-21,78),(-21,73),(65-depth,72)],A,N=56,loop=True)
        cap.ring('storm seal',Z*(72-depth),81.5,3,3,D,Z,56)
        for s in sides:cap.box('strap',(s*79,0,-depth/2+18),(6,19,depth-85),D,2)
    for j in range(4):
        c=Carrier('Mast'+str(j),Z*(166-depth-20-j*3),Z*(101-(13 if n=='LD1' else 27)*j),t=(1,43) if pilot else (1,52),parent='chest')
        r=27-j*5 if pilot else 39-j*6
        c.ring('tube',O,r,2.6 if pilot else 4,41,D)
        c.ring('lip',14*Z,r+1 if pilot else r+2,4 if pilot else 5,6,A)
        for i in (-1,0,1):c.ring('bellows',Z*(i*6-4),r+1.5 if pilot else r+3,4 if pilot else 6,3.6,D)

def console(c):
    if n!='ID1':
        from circuits import variant
        return variant(c)
    c.box('BCD housing',(0,-154,6),(126,16,146),A,7)
    c.box('seal',(0,-162,23),(89,5,31),D,2)
    for i in range(4):c.box('BCD input',(i*19.5-29.25,-165,23),(8,5,17),B,1.8)
    for z,xs in [(-1,(-10,10)),(-13,(-28,28)),(-30,(-40,10,-10,40)),(-46,(-26,26))]:
        for x in xs:port(c,(x,-163,z),8)
    for s in sides:
        for j in sides:c.bolt((s*44,-162,3+j*55),-Y,3.5)
    stamp(c,cyr,(0,-162.25,52),54,18)


def body(root):
    if n!='LD1':
        root.ring('hub',-Z*24,56,14,39,D)
        root.pin('turntable',-Z*11,62,11,D)
        root.pin('mast guide',-Z*10,9 if pilot else 17,74,D)
    else:
        root.box('header',(0,0,62),(149,21,24),D,5)
        root.pin('mast guide',Z*66,17,34,D)
    for s in sides:
        root.pin('trunnion',(s*66,0,6),23,59,D,X)
        if pilot:
            root.box('spar',(s*87,26,6),(15,25,113),D,5)
        else:
            root.box('spar',(s*76,0,-12),(17,30,149),D,6)
        if pilot:
            root.ring('shoulder seat',(s*94,38,54),11,6,22,B,X)
        else:
            root.ring('shoulder seat',(s*88,0,54),24,7,41,B,X)
        for j in sides:root.box('guide',(s*61,j*(57 if pilot else 55),-9),(20,65 if pilot else 106,21),D,4)
    for front,a in [(True,-90),(False,90)]:
        z=-1 if front else 1
        c=Carrier('Breast' if front else 'SpineCase',O,-z*Y*41,t=(42,79),parent='chest')
        for j,(l,h) in enumerate([(-55,-22),(-22,22),(22,55)]):
            for lo,hi in [(-43,-13),(-13,24)]:
                if j==1:continue
                c.plate('casting',(a+l+.32,a+h-.32),(lo+.27,hi-.27),D,149 if front and n!='ID1' else 166)
                c.plate('flange',(a+l+.58,a+h-.58),(lo+.57,lo+1.65),A if lo==-43 else D,151 if front and n!='ID1' else 167.5,3)
            for lat in (() if front and n!='ID1' else (-37,-17,16)):
                for az in (a+l+3,a+h-3):
                    v=point(az,lat);c.bolt(v,v.normalized(),3.3,A)
        for s in sides:
            c.box('slider',(s*61,z*110,-9),(12,83,13),B,2)
            c.box('brace',(s*61,z*132,0),(24,29,75),D,5)
            c.line('edge return',[point(a+s*53,e,145 if front and n!='ID1' else 160) for e in range(-40,23,6)],5,D)
        start_at=len(c.parts)
        if front:console(c)
        elif n=='LD1':
            from circuits import bore
            bore(c,1)
        else:
            c.box('inspection panel',(0,155,0),(127,18,100),A,7)
            c.pin('round window',(0,164,14),32,6,D,Y)
            c.ring('retainer',(0,167,14),28,5,5,B,Y)
            c.pin('glass',(0,167,14),20,4,T,Y)
            for i in range(4):c.box('grille',(0,165,-17-i*8),(67,5,4),D,1.5)
            for s in sides:
                for j in sides:c.bolt((s*47,164,j*38),Y,4)
                for i in range(7):
                    r=point(90+s*35,-8+i*3.7,166)
                    c.box('radiator',r,(38,5,4),A,1.5,rot(Z,s*35))
        curve_panel(c.parts[start_at:],z)
        if front and quad:
            from circuits import harness
            harness(c,root)
        if n!='LD1':c.plate('backing',(a-22.4,a+22.4),(-42.8,24),D,153,4)
        h=V((0,z*143,66))
        m=Carrier('Bib' if front else 'Cowl',h,h-z*Y*41,finish=rot(X,z*23),t=(42,79),parent=c.key)
        for s in sides:
            az=sorted([a+s*.35,a+s*58.7])
            m.plate('collar',az,(24.3,59.7),A,thick=2.3 if pilot else 3.6)
            m.plate('overlap',az,(25,26.3),D,167.3,3)
            m.plate('neck lip',az,(56.8,59.5),D,167,4)
            for e in (30,51):
                for k in (6,49):
                    v=point(a+s*k,e)
                    m.bolt(v-h,v.normalized(),3.5)
            m.pin('hinge',V((s*40,-z*3,0)),6,42,D,X)
            c.pin('hinge seat',h+X*s*39,7,26,B,X)
    for s,a in [(1,0),(-1,180)]:
        c=Carrier('Flank'+str(s),O,-s*X*45,t=(17,42) if pilot else (45,80),parent='chest')
        c.plate('side shell',(a-34.6,a+34.6),(-9.7,23.7),D,thick=2.4 if pilot else 3.6)
        for j in sides:c.plate('skirt',sorted([a+j*13.4,a+j*34.6]),(-42.7,-10.3),D)
        if pilot:
            # Taper the upper return under the low corners of the collars.
            shell = c.parts[0]
            for vertex in shell.vertices:
                v = vertex.co
                v.z -= 11 * smooth(v.z,38,64) * smooth(abs(v.y),30,56)
            shell.update()
        c.pin('lateral rail',s*X*(132.5 if pilot else 127),9 if pilot else 13,75 if pilot else 86,D,X)
        c.ring('side bearing',X*s*162,23,6,9,A,X)
        c.bolt(X*s*166,s*X,8,B)

