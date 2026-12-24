# legs.py  running gear for the feet, shared by the units
from gear import *
from gear import crawler as _c
def slot_links(k,pre,bone,ax,WH,xs,top,w=6):
    # flat links from the axle to the end wheels
    a,b=min(WH[:-1],key=lambda c:c[0]),max(WH[:-1],key=lambda c:c[0])
    k.add(pre+' bogie',bone,'Steel',join(*[join(arm_link(top,(q[0],q[1]),15,10,x,x+w)) for x in xs for q in(a,b)]+[arm_link((a[0],a[1]),(b[0],b[1]),8,8,x,x+w) for x in xs]),1.5)
def side_crawler(k,pre,bone,cy,lanes,half=98,h=206,r=32,sr=42,links=None,axle=None,bracket=None,zmin=120):
    # small triangular crawler on one or both sides of a foot; cy = centre in y
    WH=[(cy-half,r+16,r),(cy,r+12,r-4),(cy+half,r+16,r),(cy,h,sr)]
    crawler(k,pre,bone,WH,lanes,3,zmin=zmin)
    if links: slot_links(k,pre,bone,None,WH,links,(cy,h))
    if axle: k.add(pre+' axle',bone,'Charcoal',on(disc(20,axle[0],axle[1],2,24),(0,cy,h),'x'))
    if bracket: k.add(pre+' bracket',bone,'Charcoal',box(*bracket),4)
    return WH
def skirt(k,name,bone,poly,x0,x1,mat='Ceramic',bev=3,bolt=None):
    # side armour plate, polygon in (y,z)
    k.add(name,bone,mat,prism(poly,x0,x1,'x'),bev)
    if bolt: k.add(name+' bolts',bone,'Steel',bolts([(x1-.5,y,z) for y,z in bolt],'x',4,3),0)
def wheel_hub(k,name,bone,wheels,x):
    k.add(name+' hubs',bone,'Steel',join(*[on(disc(r*.62,-1,5,1.5,24),(x,y,z),'x') for y,z,r in wheels]),0);k.add(name+' caps',bone,'Brass',join(*[on(disc(r*.26,4,9,1.2,18),(x,y,z),'x') for y,z,r in wheels]),0)
def swing_arm(k,name,bone,pairs,x0,x1,r0=13,r1=11):
    k.add(name,bone,'Steel',join(*[arm_link(a,b,r0,r1,x0,x1) for a,b in pairs]),1.5)
def tubes(k,name,bone,pts,ax_dir,r=9,L=34,mat='Charcoal'):
    # row of smoke tubes pointing along ax_dir from pts
    d=np.array(ax_dir,float);d/=np.linalg.norm(d);u=np.cross(d,(0,1,0) if abs(d[1])<.9 else (1,0,0))
    ms=[];b=[]
    for p in pts: M=frame(p,u,np.cross(d,u));ms.append(move(tube(r,r*.62,0,L,1.2,16),M));b.append(move(disc(r*.64,0,L-9,.3,14),M))
    k.add(name,bone,mat,join(*ms),0);k.add(name+' bore',bone,'Glass',join(*b),0)
