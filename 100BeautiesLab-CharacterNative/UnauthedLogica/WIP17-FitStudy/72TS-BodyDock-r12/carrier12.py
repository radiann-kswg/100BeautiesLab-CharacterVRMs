from parts import *

def payload(S,origin,rotation):
    node=S.node('Transfer__Core',p=origin,q=rotation)
    g,b=S.ball
    world=h.world(g)
    for i,item in enumerate(g['nodes']):
        if 'mesh' not in item:continue
        M=h.C@world[i,:3]
        for v,f,p in h.mesh(g,b,item):
            uv=p['attributes'].get('TEXCOORD_0')
            pt=(v.astype(float)@M[:,:3].T+M[:,3])*1000-[0,0,174.7]
            S.add(node,p['material'],pt,f,None if uv is None else h.array(g,b,uv))

def seat(S,source):
    k=S.k
    g,b=h.unpack(source)
    S.inputs['seat']=h.sha(source)
    isX=k=='4030'
    deck='Dock__Frame'
    y=0*T if isX else 600*phase(98,155)
    floor=S.H-S.drop-174.7
    z=-floor*(phase(98,191) if isX else phase(160,217))
    centre=tr(y=y,z=z)
    # Two auxiliary rollers hold the inclined ball until the crown reorients.
    # The seat and ball then retain a common yaw through the lowering stroke.
    indexing=0*T if isX else 45*(phase(20,48)-1)
    orient=euler('z',indexing,degrees=True)*euler('x',-90*(1-phase(48,76)),degrees=True)*euler('z',180*(1-phase(25,47)),degrees=True)
    if not isX:
        # Make the initial window face aft despite the turntable detent.
        orient=euler('z',45*phase(20,48),degrees=True)*euler('x',-90*(1-phase(48,76)),degrees=True)*euler('z',180-225*phase(48,76),degrees=True)
    payload(S,centre,orient.as_quat())
    # Return the ring above the crown after landing. The four toes fold down first.
    height=z+319*phase(246,294)
    seatpos=tr(y=y,z=height)
    ringname=S.node('Ring',p=seatpos)
    fork=-90*(1-phase(77,92)+phase(222,243))
    start=h.names(g)['Ring']
    for i in range(start,len(g['nodes'])):
        a=g['nodes'][i]
        n=a['name']
        if i!=start:
            parent=g['nodes'][h.parent_of(g)[i]]['name']
            S.node(n,parent,np.array(a.get('translation',[0,0,0]))*1000,
                   quat('y',fork) if n.startswith('Shoe') else a.get('rotation'))
        if 'mesh' not in a:continue
        for v,f,p in h.mesh(g,b,a):
            mat={'Porcelain':white,'Guide':silver,'Moving shoe':gold,'Axle':dark,'Trim':pink}[g['materials'][p['material']]['name']]
            S.add(n,mat,v.astype(float)*1000,f)
    # The split pressure band bolts to the four bearing webs.
    for m,r,R,a,b1 in [(dark,175.5,178.7,-86,-55),(gold,175.5,178.9,-72,-69),(silver,175.5,178.7,-55,-51)]:
        ring(S,ringname,m,[0,0,0],r,R,a,b1,N=144)
    for az in range(0,360,45):
        ring(S,ringname,lamp,[0,0,0],178.7,178.98,-67,-59,az+8,az+18)

    for s in (-1,1):
        # Guided top stops retract vertically, out of the Y feed corridor.
        x=s*140
        keeper=S.node('UpperKeeper__'+str(s),p=tr(x=x,z=119+22*phase(92,97)))
        mount=S.node('Ceiling__'+str(s),p=(x,0,0))
        rod(S,keeper,steel,(0,-18,0),(0,18,0),8,40)
        rod(S,keeper,gold,(0,-24,0),(0,24,0),3)
        for e in (-1,1):
            box(S,keeper,silver,(0,e*21,5),(8,4,16))
            rod(S,keeper,steel,(0,e*21,13),(0,e*21,38.5),3)
            ring(S,mount,dark,(0,e*21,0),3.3,5.4,156,180,N=24)
            ring(S,mount,gold,(0,e*21,0),5.4,6,156,159,N=24)
        box(S,keeper,silver,(0,0,11),(8,39,4))
        box(S,mount,steel,(0,0,181.499),(20,62,2.998))
        # Four-bar parallelogram in plan. The two spindles below the
        # wheel can slide vertically through the spherical follower stroke.
        a=np.radians(83.1*phase(92,97))
        dx=-82*np.cos(a)+5*np.sin(a)
        dy=82*np.sin(a)+5*np.cos(a)
        lower=S.node('LowerKeeper__'+str(s),p=tr(x=s*(184+dx),y=-5+dy,z=-152.5+S.stroke[np.minimum(T,92),int(s>0)]))
        rod(S,lower,steel,(0,-18,0),(0,18,0),8,40)
        rod(S,lower,gold,(0,-24,0),(0,24,0),3)
        fixed=S.node('Trunnion__'+str(s),p=(s*184,-5,-170))
        for e in (-1,1):
            gap=0 if e<0 else 7.8
            zh=-164.8-gap
            box(S,lower,silver,(0,e*21,-2),(7.2,4,11))
            rod(S,lower,gold,(0,e*21,-16.5-gap),(0,e*21,-7.5),1.7)
            rod(S,lower,dark,(0,e*21,-17.5-gap),(0,e*21,-16.5-gap),2.45)
            arm=S.node(f'Rock__{s}_{e}',p=(s*184,-5+e*21,zh),q=quat('z',-s*np.degrees(a)))
            tip=(-82*s,5,0)
            u=np.array(tip)/np.hypot(82,5)
            rod(S,arm,steel,u*2.65,tip-u*2.65,2.45,12)
            ring(S,arm,silver,tip,1.95,3.5,-2.5,2.5,N=20)
            ring(S,arm,silver,(0,0,0),1.95,3.5,-2.5,2.5,N=20)
            zz=zh+170
            rod(S,fixed,gold,(0,e*21,zz-3.4),(0,e*21,zz+3),1.7)
            rod(S,fixed,dark,(0,e*21,zz+3),(0,e*21,zz+4),3)
            box(S,fixed,steel,(s*.5,e*21,zz-4.5),(6.998,11,3))

    if isX:
        outer=lambda x,y:((x/295)**6+(y/250)**6)**(-1/6)
        for m,z0,z1 in ((pink,-279,-216),(silver,-216,-201)):
            ring(S,deck,m,(0,0,0),185,outer,z0,z1)
        ring(S,deck,dark,(0,0,0),185,201,-285,-279)
        ring(S,deck,gold,(0,0,0),185,191,-289,-285)
        for i,angle in enumerate([37,143,217,323]):
            # Four nested, positive-overlap slides; sleeve radii outside the cage.
            ring(S,deck,steel,(0,0,0),179.6,187,-245,123,angle-4,angle+4)
            ring(S,deck,gold,(0,0,0),179.6,189,-253,-245,angle-5,angle+5)
            for j in range(4):
                m=S.node(f'Belly__{i}_{j}',p=tr(z=height*(j+1)/4))
                r=178.7-.83*j
                ring(S,m,(silver,dark)[j%2],(0,0,0),r,r+.67,-50,110,angle-3,angle+3)
                ring(S,m,gold,(0,0,0),r,r+.67,-53,-50,angle-3,angle+3)
    else:
        n=S.node('Index__Rotor',q=quat('z',45*phase(20,48)))
        ring(S,deck,dark,(0,0,0),65,176,-201,-188)
        ring(S,n,silver,(0,0,0),72,172,-188,-181)
        rod(S,deck,steel,(0,0,-201),(0,0,-182),64)
        rod(S,n,gold,(0,0,-182),(0,0,-179),37)
        for i in range(24):
            ring(S,n,dark,(0,0,0),94,107,-181,-179,i*15,i*15+4)
        for a in range(4):ring(S,n,gold if a==0 else red,(0,0,0),115,167,-181,-179,a*90+26,a*90+64)

        for s in (-1,1):
            x=s*183.35
            base=S.node('FeedSocket__'+str(s),p=(x,0,150))
            ring(S,base,steel,(0,0,0),4.25,4.6,-179,-13,axis='y',N=24)
            for yi in (-166,-32):
                box(S,base,dark,(0,yi,-6.45),(9.298,18,3.8))
                bolt(S,base,0,yi+9,-7.05,1.2)
            for j in range(5):
                m=S.node(f'Send__{s}_{j}',p=tr(x=x,y=y*(j+1)/5,z=150))
                R=4.05-.62*j
                front=-11+j*2
                if j<4:
                    ring(S,m,(silver,steel)[j%2],(0,0,0),R-.42,R,-174+3*j,front,axis='y',N=24)
                    ring(S,m,gold,(0,0,0),R,R+.18,front-1.5,front,axis='y',N=24)
                else:
                    rod(S,m,silver,(0,-162,0),(0,-3,0),R,24)
                # The outboard section never leaves the slide head.
                m=S.node(f'Hang__{s}_{j}',p=tr(x=x,y=y,z=height*j/4))
                R=4.08-.63*j
                bottom=-46-3*j
                if j<4:
                    ring(S,m,(steel,silver)[j%2],(0,0,0),R-.42,R,bottom,138-j*2,N=24)
                    ring(S,m,gold,(0,0,0),R,R+.2,bottom,bottom+2,N=24)
                else:
                    rod(S,m,silver,(0,0,-64),(0,0,130),R,24)
                if j==0:
                    box(S,m,steel,(0,1,146),(9,8,16))
                    rod(S,m,gold,(0,5,150),(0,6,150),3.6)
                    bolt(S,m,0,6,150,1.7)
            rod(S,ringname,gold,(s*178.4,0,-66),(s*187,0,-66),3)




