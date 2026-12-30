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
    for s in [-1,1]:
        x=159+21*phase(92,97)
        keeper=S.node('UpperKeeper__'+str(s),p=tr(x=s*x,z=92))
        rod(S,keeper,steel,(0,-19,0),(0,19,0),8)
        for e in (-1,1):
            rod(S,keeper,gold,(0,e*19,0),(0,e*22,0),5)
        box(S,keeper,silver,(s*9,0,0),(4,26,26))
        box(S,deck,steel,(s*185,0,92),(6,59,46))
        for a in range(2):
            mount=S.node('Clamp__'+str(s)+'_'+str(a),p=tr(x=s*(164+(x-159)*(1-a)),z=92))
            rod(S,mount,dark,(-1,0,0),(1,0,0),4) if not a else rod(S,mount,steel,(s*5,0,0),(s*18,0,0),4.5)
        lower=S.node('LowerKeeper__'+str(s),p=tr(x=s*(102+89*phase(92,97)),z=-151.82))
        rod(S,lower,steel,(0,-18,0),(0,18,0),8,40)
        rod(S,lower,gold,(0,-24,0),(0,24,0),3)
        for side in [-1,1]:
            box(S,lower,silver,(s*6,side*21,-3),(16,4,13))
        box(S,lower,steel,(s*48,0,-12),(89,47,6))
        box(S,deck,dark,(s*239,0,-161),(101,52,22))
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
            # Two side actuators nest in the opening before extending to Y600.
            x=s*181.8
            box(S,deck,steel,(x,0,148),(12,312,22))
            for j in range(5):
                m=S.node(f'Send__{s}_{j}',p=tr(x=x,y=y*(j+1)/5,z=143))
                rod(S,m,(steel,silver)[j%2],(0,-135,0),(0,7,0),6-.8*j)
                rod(S,m,gold,(0,-5,0),(0,1,0),6.2-.8*j)
                m=S.node(f'Hang__{s}_{j}',p=tr(x=s*182,y=y,z=height*(j+1)/5))
                rod(S,m,(steel,silver)[j%2],(0,0,-67),(0,0,143),5.6-.72*j)
                rod(S,m,gold,(0,0,-67),(0,0,-58),5.9-.72*j)
            rod(S,ringname,gold,(s*176.5,0,-66),(s*187,0,-66),6)
