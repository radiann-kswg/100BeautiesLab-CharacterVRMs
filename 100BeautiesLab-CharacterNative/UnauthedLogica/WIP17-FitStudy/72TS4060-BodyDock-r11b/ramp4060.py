"""4060. Shell based on k4060/rough.py, independent local units in mm."""
from parts import *
ROUGH='8c33f3382a0b6c73351b495a8bc4bb095e65a3f46c3700cebe44ba597de7953e'
A=math.asin(205/350)
def proxy(S,node):
    def grid(m,arr,uv=None):
        i=np.arange(len(arr)*arr.shape[1]).reshape(arr.shape[:2])
        a=i[:-1,:-1];b=a+1;c=b+i.shape[1];d=c-1
        S.add(node,m,arr.reshape(-1,3),np.stack([a,b,c,a,c,d],axis=-1).reshape(-1,3),uv)
    def skin(m,r,l,u,f,t):
        a,b=np.meshgrid(np.radians(np.linspace(f,t,max(9,1+int((t-f)/2)|1))),np.linspace(math.asin(l/r),math.asin(u/r),max(9,int((u-l)/3)|1)))
        rr=r*np.where(abs(np.cos(b))<1.e-10,0.,np.cos(b))
        grid(m,np.stack([r*np.sin(b),rr*np.cos(a),rr*np.sin(a)],-1))
    skin(dark,173.8,-173.8,173.8,0,360)
    for j in range(18):
        f=-60+20*j
        for i,(l,u) in enumerate([(-174.9,-77),(-76.5,-70.5),(-70,70),(70.5,76.5),(77,174.9)]):
            mat=(silver if j>=14 else white) if i==2 else (pink if i in (1,3) else steel)
            skin(mat,174.9,l,u,f+.23,f+19.77)
    x,y=np.meshgrid(np.linspace(-66,66,34),np.linspace(-26,26,14))
    uv=np.stack([x/185+.5,np.clip(-y/185+.716145814,.623,.9)],-1)
    grid(16,np.stack([x,y,np.sqrt(175**2-x*x-y*y)],-1),uv.reshape(-1,2))

def door(S,payload=proxy):
    S.inputs['rough']=ROUGH
    advance=45*phase(4,22)
    carrier=S.node('Ramp__Slide',p=tr(y=228+advance,z=-176))
    turn=-(pi/2+A)*phase(23,83)
    n=S.node('Ramp__Leaf',carrier,q=euler('x',turn,False).as_quat())
    def outline(x,y):
        # Two radial reliefs clear the feed cylinders through the bottom edge.
        slope=np.abs(x)/np.maximum(1.e-9,-y)
        extent=np.interp(slope,[.225,.28,.66,.74],[172,128,128,172])
        return 1/np.maximum(abs(x)/238,abs(y)/np.where(y<0,extent,162))
    def bezel(m,r,R,a,b):ring(S,n,m,(0,0,176),r,R,a,b,axis='y',N=360)
    bezel(white,108,outline,0,23)
    bezel(steel,108,130,23,34)
    bezel(gold,130,134,23,29)
    bezel(dark,106,108,2,30)
    for i in range(12):
        a=radians(30*i+15)
        bolt(S,n,119*cos(a),34,176+119*sin(a),4.7)
    rod(S,n,gold,(-60,34,301),(60,34,301),6)
    for s in (-1,1):
        rod(S,n,gold,(s*52,21,301),(s*52,34,301),5)
        box(S,n,silver,(s*126,-30,177.5),(14,60,333))
        box(S,n,dark,(s*126,-61,177.5),(18,3,333))
        for z in range(24,338,19):box(S,n,steel,(s*178,-3,z),(70,6,7))
        for z in (48,304):indicator(S,n,f'{s}_{z}',s*196,23,z,11,23)
        for z in range(150,206,13):box(S,n,dark,(s*180,24,z),(56,3,5))
        box(S,n,pink,(s*180,24,86),(92,2,7))
        rod(S,n,steel,(s*215,0,0),(s*150,0,0),13)
        rod(S,carrier,gold,(s*234,0,0),(s*143,0,0),7)
        rod(S,carrier,steel,(s*218,0,0),(s*231,0,0),12)
        # Keep the hinge at x225. Drive both slide ends through the central void.
        for hgt,shank in [(0,18),(315,17)]:
            z=hgt-176
            ring(S,'Dock__Frame',steel,(s*172,0,z),8,11,83,181,axis='y',N=32)
            for yy in (91,168):
                ring(S,'Dock__Frame',gold,(s*172,0,z),11,12,yy-4,yy+4,axis='y',N=32)
            # 0.02 mm running seam to the x188 deck cheek.
            box(S,'Dock__Frame',dark,(s*185.49,135,z),(4.98,82,25))
            box(S,'Dock__Frame',silver,(s*182.5,135,z),(2,50,11))
            rod(S,carrier,silver,(s*172,-shank,hgt),(s*172,-133,hgt),7.5)
            box(S,carrier,steel,(s*172,-shank-3,hgt),(18,14,17))
        box(S,carrier,steel,(s*198.5,-18,0),(53,10,14))
        rod(S,carrier,silver,(s*225,-18,0),(s*225,0,0),7.5)
        # Upper socket kept aft of the deck. The ram stays outside the ball path.
        box(S,carrier,steel,(s*191,-17,315),(38,12,18))
        x=s*222
        a=np.array([x,-17,315])
        b=euler('x',turn,False).apply([x,-16,205])
        direction=b-a
        rot=euler('x',np.arctan2(direction[:,2],direction[:,1]),False).as_quat()
        for j in range(6):
            name=S.node(f'Ram__{s}_{j}',carrier,p=a+j/5*direction*(1-92/np.linalg.norm(direction,axis=1)[:,None]),q=rot)
            r=9-j
            rod(S,name,steel if j<5 else gold,(0,0,0),(0,92,0),r)
            rod(S,name,silver,(0,86,0),(0,92,0),r+.6)
        rod(S,carrier,gold,a-[s*14,0,0],a+[s*12,0,0],6)
        for xx in (210,234):
            rod(S,carrier,silver,(s*(xx-2),-17,315),(s*(xx+2),-17,315),10)
            box(S,n,steel,(s*xx,-9,205),(4,20,15))
        rod(S,n,gold,(s*207,-16,205),(s*237,-16,205),5.5)
    path=W/'72TS-Path-r11/4060-r11.csv'
    S.inputs['route']=h.sha(path)
    y,z=np.loadtxt(path,skiprows=1,delimiter=',',usecols=(5,6),max_rows=417).T
    y+=45*np.minimum(1,np.arange(len(y))/120)
    angle=np.r_[0,np.cumsum(np.hypot(np.diff(y),np.diff(z))/np.where(np.arange(416)<352,sqrt(174.9**2-117**2),174.9))]
    # Powered feed wheels index the number upward at the end of the run.
    angle+=np.minimum(np.arange(len(y))/120,1)*(1.5*pi-angle[-1])
    sample=np.interp(T,[84,151,205,265,285],[0,120,192,352,416])
    interp=lambda x:np.interp(sample,np.arange(len(y)),x)
    rotation=euler('x',-pi/2-interp(angle),False)*euler('z',np.full(601,180.))
    node=S.node('Transfer__Core',p=tr(y=interp(y),z=interp(z)),q=rotation.as_quat())
    payload(S,node)
    # Constant withdrawal starts immediately after the rail takeover.
    feed=np.minimum(interp(y),y[120])-30*np.clip((T-151)/54,0,1)
    for s in (-1,1):
        for j in range(4):
            m=S.node(f'Feed__{s}_{j}',p=tr(x=s*62,y=feed*(j+1)/4,z=np.maximum(interp(z),z[120])*(j+1)/4))
            rod(S,m,steel,(0,-126,-185),(0,0,-185),9-j)
            if j==3:
                rod(S,m,gold,(-7,0,-174.14),(7,0,-174.14),8)
                box(S,m,silver,(0,0,-183),(13,14,23))
