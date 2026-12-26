"""225. Five synchronized lanes, common transverse roller axles on a closed path."""
from source import *

def assemble(box,pin,joint,cycle):
    # Outside run from back to wrist, then the return run. Corner radii are
    # built into the path, not obtained by bending a mesh or scaling it.
    # Inset the return run to keep the approved top and front silhouette.
    points=np.array([(540,939),(540,1325),(304,1525),(-170,1525),(-512,1295),
                     (-512,1056),(-549,1003),(-704,1003),(-704,921),(-509,921),
                     (-432,1032),(-432,1250),(-147,1453),(284,1453),(465,1291),(465,939)],float)
    path=[]
    for j,b in enumerate(points):
        a,c=points[j-1],points[(j+1)%len(points)]
        d=min(64.,np.linalg.norm(a-b)*.49,np.linalg.norm(c-b)*.49)
        a=b+(a-b)*d/np.linalg.norm(a-b)
        c=b+(c-b)*d/np.linalg.norm(c-b)
        for t in np.linspace(0,1,25):
            path.append(a*(1-t)**2+2*t*(1-t)*b+c*t*t)
    path=np.array(path+[path[0]])
    dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(path,axis=0),axis=1))]
    def point(d):
        y,z=[np.interp(d%dist[-1],dist,path[:,i]) for i in range(2)]
        return V((0,y,z))
    count=round(dist[-1]/78)
    pitch=dist[-1]/count
    # One pitch per loop. The stock at the end is the next identical roller set.
    for j in range(count):
        key='Pallet%02d'%j
        p=point(j*pitch)
        joint(key,p,'Magazine')
        pin(key,'Pin '+key,p,11,398,X,'Frame',12,.4)
        for k in range(-2,3):
            q=p+k*82*X
            pin(key,key+' x'+str(k),q,25,62,X,'Input',16,3)
            pin(key,'Flange '+key+' x'+str(k),q+X*27,25,5,X,'Steel',16,.5)
        cycle[key,'translation']=[(point((j+smooth(t,0,75))*pitch)-p)*.001 for t in range(96)]
    # Captive guide strips inside the belt loops.
    for j,(a,b) in enumerate(zip([(503,938),(503,1306),(293,1489),(-158,1489),(-471,1275),(-471,1042),(-533,963)],
                                 [(503,1306),(293,1489),(-158,1489),(-471,1275),(-471,1042),(-533,963),(-686,963)])):
        vec=V((0,b[0]-a[0],b[1]-a[1]))
        for i in (-1,1):
            box('Magazine','Guide '+str(j)+' '+str(i),V((i*209,*a))+vec*.5,(14,64,vec.length+20),'Frame',3,rot(X,math.degrees(-math.atan2(vec.y,vec.z))))
    for i in (-1,1):
        box('Magazine','Slide casing',(i*226,328,1104),(33,130,494),'Armor',6)
        box('chest','Lift guide',(i*230,214,1014),(11,14,258),'Frame',2)
        box('LiftStage','Intermediate slide',(i*230,229,1012),(15,13,328),'Steel',1.5)
        box('Magazine','Crosshead',(i*230,255,933),(11,25,77),'Frame',2)
        box('Magazine','Lift shaft',(i*230,243,1097),(13,13,614),'Steel',2)
