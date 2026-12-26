"""Blender 5.3: -P retrofit.py -- build 20 / -- check 20. Trial outputs only."""
import sys, runpy, os
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
tools=here.parent/'Armed-27/Tools'
sys.path.insert(0,str(tools))
import source as src
from source import unit,tag,np,V,X,Y,Z,rot
assert unit in '20 280 112 30 124 14 27'.split()
mode=sys.argv[-2]
assert mode in ('build','check')
cache=src.scratch/'round2'
src.dest=cache/tag
if mode=='check':
    runpy.run_path(str(tools/'check.py'))
    # The build is guarded separately below.
sys.path.insert(0,str(cache/'bdeps'))
from manifold3d import Manifold as Solid, Mesh64
import hulls
original=hulls.support

def cylinder(center,axis,length,r,n=24):
    q=Z.rotation_difference(V(axis)).to_matrix()
    return Solid.cylinder(length,r,quality=n,center=True).transform(np.c_[np.array(q),center])
def solid(v,f):
    pos,inv=np.unique(v[f].reshape(-1,3),axis=0,return_inverse=True)
    obj=Solid(Mesh64(pos.astype('d'),inv.reshape(-1,3).astype('uint64')))
    assert obj.volume()>0,obj.status()
    return obj
def geom(s):
    assert s.volume()>.005 and not s.is_empty(),s.status()
    m=s.simplify(.005).to_mesh64()
    return np.asarray(m.vert_properties[:,:3]),np.asarray(m.tri_verts)
def repair(data,add):
    original(data,add)
    rows=[(key,mat,label,v,f) for (key,_,mat),items in data.items() for label,v,f in items]
    data.clear()
    def put(key,label,obj,mat="Steel"):
        add(key,mat,label,*geom(obj))
    def shaft(key,label,p,ax,length,r,inner=0,mat='Steel'):
        s=cylinder(p,ax,length,r)
        if inner:s=s-cylinder(p,ax,length+4,inner)
        put(key,label,s,mat)
    if unit=='280':
        # Build a conservative seat pocket in the housing. Left and right
        # move in opposite directions about Y through just four degrees.
        cutters=[]
        for side,i in src.sides:
            center=V((390*i,67,843))
            pts=np.vstack([v for k,_,_,v,_ in rows if k==side+'Fan'])

            cloud=np.vstack([(pts-center)@np.array(rot(Y,a*i).to_matrix()).T+center for a in (-4,-2,0)])
            # Separate the front shoulder and back collector, retaining both faces.
            cutters.append(Solid.hull_points(np.vstack([cloud+d for d in [np.array([1,1,1])*s for s in ((-2,-2,-2),(-2,2,-2),(2,-2,-2),(2,2,-2),(-2,-2,2),(-2,2,2),(2,-2,2),(2,2,2))]])))
    if unit=='112':
        pockets={}
        for side,i in src.sides:
            pivot=V((391*i,318,1324))
            shapes=[]
            for k,mat,label,v,_ in rows:
                if i*v[:,0].mean()<=0:continue
                if k==side+'Scythe' and any(label.startswith('Armor '+s) for s in ('Long arm','Clamp','Cheek plate','Sleeve','Piston')):
                    if v[:,1].max()<-150:continue
                    poses=np.vstack([(v-pivot)@np.array(rot(X,a).to_matrix()).T+pivot for a in np.linspace(-23,16.5,12)])
                    shapes.append(Solid.hull_points(poses).minkowski_sum(Solid.cube([3]*3,center=True)))
            cut=cylinder(pivot,X,256,99,36)
            for shape in shapes:cut=cut+shape
            pockets[i]=cut
    for key,mat,label,v,f in rows:
        if key=='Core' or ' | ' in label:
            add(key,mat,label,v,f)
            continue
        part=label.removeprefix('Armor ').split('.')[0].split(' #')[0]
        c=(v.min(0)+v.max(0))*.5
        x,y,z=c
        i=1 if x>0 else -1
        side='left' if i>0 else 'right'
        if unit=='112':
            if part in ('Seat','Bolt','Lock','Trunnion','Thrust plate') and z>1200 and y>200:
                key=side+'Scythe'
            # Through-bore on the rotor. The stationary spar abuts the rear of the rotor.
            if key==side+'Scythe' and part in ('Long arm','Sleeve','Piston','Trunnion','Thrust plate','Lock'):
                v,f=geom(solid(v,f)-cylinder((391*i,318,1324),X,368,23.5))
            if key=='chest' and part in ('Upper arm','Piston') and z>890:
                v,f=geom(solid(v,f)-pockets[i])
        if unit=='30':
            if part=='Brake':
                v[:,1]=-586.5+(v[:,1]+586.5)*.91
            if label=='Armor Central port.002':
                v[:,1]=-330.5+(v[:,1]+330.5)*82.5/111
                v,f=geom(solid(v,f)-cylinder((0,-374,1107),Y,100,46))
            if key=='Breech' and part=='Central port':
                v[:,0]*=.75
                v[:,2]=1107+(v[:,2]-1107)*.75
        if unit=='124':
            axis=(i*530,-159,717)
            if part in ('Pivot','Bearing') and abs(x)>485 and abs(y+159)<2:
                obj=solid(v,f)
                lug=obj.trim_by_plane((i,0,0),510)-cylinder(axis,X,240,23)
                put(side+'Knife',side+' outer '+part,lug,mat)
                v,f=geom(obj.trim_by_plane((-i,0,0),-471))
            if part=='Shoulder':
                v[:,0]=i*(248.5+(abs(v[:,0])-248.5)*.985)
            if part in ('Hub','Spindle','Hex pin','Key') and abs(x)>597 and abs(y+159)<58 and abs(z-717)<68:
                key=side+'Knife'
            if key==side+'Knife' and part in ('Blade','Blade face','Guard','Clamp','Heat trace'):
                v,f=geom(solid(v,f)-cylinder(axis,X,236,23))
        if unit=='14':
            if part in ('Clevis','Elbow'):
                obj=solid(v,f)-Solid.cube((58,160,160),center=True).translate(c)
                v,f=geom(obj)
                # Fixed hollow trunnion reaches just short of the tongue's
                # circular root; leave the existing blade rack on its own bone.
                r=44.5
                put(key,label+' cross pin',cylinder(c,X,58.2,r,16)-cylinder(c,X,60,17,8),'Frame')
            if part=='Wheel rim' and np.ptp(v[:,0])>165:
                obj=solid(v,f)
                for end in (-1,1):obj=obj-cylinder(c+np.array([84*end,0,0]),X,9,40,12)
                v,f=geom(obj)
        if unit=='27' and key in ('Elevator','Inlet7') and abs(x)<70 and y>560 and z>920:
            # Drop the whole centre stack, including the lip, not only its tips.
            v[:,2]-=14
        if unit=='280' and key==side+'Fan' and part in ('Root','Radiator','Heat pipe','Fin channel','Clevis') and abs(abs(x)-390)<126:
            hole=cylinder((i*390,67,843),Y,230,19)
            v,f=geom(solid(v,f)-hole)
        if unit=='280' and part in ('Canopy','Shoulder','Jamb','Collector','Heat spreader','Chrome','Gland'):
            obj=solid(v,f)
            for cut in cutters:obj=obj-cut
            print('seat',label,round(obj.volume()),flush=True)
            v,f=geom(obj)
        if unit=='20':
            # The four bolt circles, window and their seats travel with the wrist.
            if part in ('Seat','Bolt','Glass') and -480<y<-340 and abs(z-817)<278 and abs(abs(x)-447)<240:
                key=side+'Wrist'
            if part=='Gauntlet' and key=='chest':
                v[:,1]=-199+(v[:,1]+199)*130/176
            if part=='Shield pivot':
                v[:,0]=i*(547+(abs(v[:,0])-547)*96/162)
            if part=='Hot jaw':
                q=rot(Y,90*int(key[-1])+37)
                p=X*(447*i)+Z*817+q@V((0,-393,191))
                # concentric relief around the trunnion; cheeks ride outboard
                obj=solid(v,f)-cylinder(p,q@X,166,63.8,32)
                v,f=geom(obj)
        add(key,mat,label,v,f)

    for side,i in src.sides:
        if unit=='30' and i==1:
            shaft('Breech','centre sliding boss',(0,-414,1107),Y,60,42,27)
            shaft('Breech','front witness ring',(0,-497,1107),Y,4,125,116,'Frame')
        if unit=='124':
            shaft('chest',side+' inner pin',(i*533,-159,717),X,124,20,10)
            shaft(side+'Knife',side+' end bearing',(i*617,-159,717),X,5,36,23,'Frame')
        if unit=='27' and i==1:
            for g in range(3):
                q=rot(Z,(-60,60,180)[g])
                for j in range(3):
                    m=3*g+j
                    o=q@V(((j-1)*151,(-575 if g==2 else -540)-(96 if j==1 else 0),(1480 if g==2 else 1140)-abs(j-1)*146-(14 if m==7 else 0)))
                    p=o+q@(Y*62+Z*4)
                    root='Elevator' if g==2 else 'chest'
                    shaft(root,'inlet spindle '+str(m),p,q@X,87,1.85)
                    rotor='Inlet'+str(m)
                    shaft(rotor,'inlet bush '+str(m),p,q@X,67,3.5,2.25,'Frame')
                    for k in (-1,1):
                        arm=Solid.cube((5,83,6),center=True).translate((k*26,22,9.25))
                        put(rotor,'inlet bridge %s %s'%(m,k),arm.transform(np.c_[np.array(q.to_matrix()),o]))
        if unit=='280':
            p=V((390*i,67,843))
            shaft('chest',side+' fan axle',p,Y,249,16,8)
            shaft(side+'Fan',side+' fan collar',p,Y,174,30,19,'Frame')
        if unit=='20':
            p=V((628*i,71,901))
            shaft('chest',side+' shield axle',p,Y,278,14,7)
            for j in (-1,1):
                eye=p+Y*j*122
                lug=cylinder(eye,Y,26,19)+Solid.cube((42,26,37),center=True).translate(eye+X*i*21)
                put(side+'Shield',side+' shield lug '+str(j),lug-cylinder(eye,Y,32,15.5),'Frame')
            # The central shaft ends below the visible cap of the wrist.
            shaft('chest',side+' spindle',(447*i,-332.5,817),Y,7.3,49,23)
hulls.support=repair
if unit=='27':
    import motion
    old=motion.rigging
    def lowered(joint):
        return old(lambda k,p,parent='chest':joint(k,V(p)-Z*(14 if k=='Inlet7' else 0),parent))
    motion.rigging=lowered
if mode=='build':
    sys.argv.insert(-1,'trial')
    runpy.run_path(str(tools/'build.py'))
