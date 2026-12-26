from source import *
A,D,S,B,W='Armor','Frame','Steel','Input','Plate'
def pulse(t,a,b):return sin(pi*min(1,max(0,(t-a)/(b-a))))**2
def fit_equipment(add,box,pin,tube,screw,turned,joint,cycle,tray,frames):
    n=int(unit)
    with bpy.data.libraries.load(str(study),link=False) as (src,dst):dst.collections=[unit]
    group=dst.collections[0]
    assert group['Core center mm'][2]==zc
    originals=list(group.objects)
    palette={}
    shift=V(((list(heights).index(unit)-3)*2200,0,0))
    for ob in originals:
        bpy.context.scene.collection.objects.link(ob)
        for m in ob.data.materials:
            bs=m.node_tree.nodes.get('Principled BSDF').inputs
            palette[m.name.split('.')[0]]=(*m.diffuse_color[:3],bs['Metallic'].default_value,bs['Roughness'].default_value)
        for mod in ob.modifiers:
            if mod.type=='BEVEL':mod.segments=1 if mod.width<16 else 2
        if ob.type=='CURVE':
            ob.data.bevel_resolution=1
            for spline in ob.data.splines:
                if (spline.points[0].co.xyz-spline.points[-1].co.xyz).length<.01:
                    path=[p.co for p in spline.points][:-1]
                    ob.data.splines.remove(spline)
                    ss=ob.data.splines.new('POLY');ss.points.add(len(path)-1)
                    for p,x in zip(ss.points,path):p.co=x
                    ss.use_cyclic_u=True
                    break
    dg=bpy.context.evaluated_depsgraph_get()
    def motion(key,center,axis,values,turn=False,parent='chest'):
        joint(key,center,parent)
        cycle[key,'rotation' if turn else 'translation']=[rot(axis,a) if turn else axis*(a*.001) for a in values]
        return key
    ts=range(96)
    if n==82:
        for i,z in enumerate((867,1117)):
            motion('Adder'+str(i),(-416,-500,z),Y,[32*pulse(t,3+i*31,27+i*31) for t in ts])
        motion('CarryCoupling',(-656,-185,957),Z,[84*pulse(t,14,56) for t in ts])
        tube('CarryCoupling','Coupling',(-656,-185,932),Z,39,21,28,S)
        tube('CarryCoupling','Bus ring',(-656,-185,959),Z,7,26,31,B)
        motion('Arc',(509,-237,650),Y,[22*pulse(t,57,94) for t in ts],True)
    if n==124:
        for i,h in [(1,4),(-1,6)]:
            motion('Fork'+str(i),(i*492,-62,639),Y,[2*sin(2*pi*h*t/95) for t in ts],True)
    if n in (89,189):
        for row in range(4):
            z=1210-row*140
            if n==189:
                def gate(t):
                    x=t-23*row
                    return 28*(smooth(x,0,4)+smooth(x,6,9)-smooth(x,15,18)-smooth(x,20,23))
                motion('Shutter'+str(row),(0,-418,z),Z,[gate(t) for t in ts])
                motion('Row'+str(row),(0,-360,z),Y,[9*pulse(t,9+row*23,15+row*23) for t in ts])
            else:
                for k in range(4):
                    j=row*4+k
                    motion('Cell%02d'%j,(140*k-210,-364,z),Y,[11*pulse(t,j*6,j*6+5) for t in ts])
    if n==93:
        for key,x,z,div in [('Div2',399,1280,2),('Div8',0,824,8)]:
            motion(key,(x,-421,z),Y,[360/div*sum(smooth(t,95*k/div,95*(k+.85)/div) for k in range(div)) for t in ts],True)
    if n==280:
        for j in range(9):
            motion('Input'+str(j),((j%3-1)*134,-375,951-134*(j//3)),-Y,
                   [27*(smooth(t,j*9,j*9+7)-smooth(t,85,95)) for t in ts])
        for i in (-1,1):
            motion('Bank'+str(i),(i*278,42,798),Y,[i*9*sum(pulse(t,9*j,9*j+9) for j in range(9) if j%2==(i>0)) for t in ts],True)
    if n==225:
        motion('Outlet5',(0,-761,775),Y,[10*pulse(t,60,87) for t in ts])
        # Independent carriers for each of the five lanes. Lift the complete feed before ejecting.
        joint('Magazine',(0,357,790))
        tray['Magazine','translation']=[Z*.456*smooth(f,1,32) for f in frames]
        joint('LiftStage',(0,228,1014))
        tray['LiftStage','translation']=[Z*.228*smooth(f,1,32) for f in frames]
        import fifo
        fifo.assemble(box,pin,joint,cycle)
    for ob in originals:
        part=ob.name.split(' ',1)[1].split('.')[0]
        ev=ob.evaluated_get(dg);me=ev.to_mesh()
        v=np.array([tuple(ev.matrix_world@p.co-shift) for p in me.vertices],float)
        m=me.materials[0].name.split('.')[0]
        mid=(v.min(0)+v.max(0))/2
        x,y,z=mid
        i=1 if x>=0 else -1
        side='left' if i>0 else 'right'
        key='chest'
        if part in ('Chin split','Visor','Brow','Rounded head','Ear','Slot','Logic seat','Logic') or (part in ('Bezel','Glass') and z>=zc+210 and abs(x)<100):
            key='head'
        if part in ('Sole','Foot','Toe','Tyre','Rim','Wall','Hub','Hover','Lift') and z<500:
            key=side+'Foot' if abs(x)>100 else 'hips'
        if part in ('Leg','Shin','Lower leg','Calf','Ankle'):key=side+'LowerLeg'
        if part in ('Thigh','Upper','Strut','Link'):key=side+'UpperLeg'
        if part in ('Shoulder','Blank nameplate'):key=side+'Shoulder'
        if part=='Upper arm':key=side+'UpperArm'
        if part in ('Arm','Left arm','Guard'):key=side+'LowerArm'
        if part=='Panel' and y>0:
            key='Hatch'
            v[:,0]*=.92;v[:,2]=zc+(v[:,2]-zc)*.875
        elif part in ('Rear plate','Cooling slot','Rear crossbar') or (part in ('Bolt','Seat') and abs(y-246)<1):
            key='Hatch'
            if part=='Rear plate':
                v[:,2]=zc+(v[:,2]-zc)*.965
                v[:,1]+=8
            else:v[:,1]+=8
        if part=='Panel' and y<0 and n==225:v[:,1]+=3
        if n==82:
            if part in ('Mouth','Lip','Well','Bore','Stage','Collar') and x<-300:
                key='Adder'+str(int(z>980))
                if part=='Stage':v[:,1]=-504+(v[:,1]+504)*.69
            elif part in ('Blade','Edge','Heater','Recess','Insulator','Terminal','Cuff'):key='Arc'
        if n==124 and part in ('Blade','Edge','Heater','Recess','Insulator','Terminal','Cuff'):
            key='Fork'+str(i)
        if n in (89,189):
            if part in ('Shutter','Brass edge'):
                row=round((1210-z-(29 if part=='Brass edge' else 0)+35)/140)
                key='Shutter'+str(row)
                v[:,2]+=1210-row*140-z-(29 if part=='Brass edge' else 0)
                v[:,1]-=14
            elif part in ('Open socket','Well','Open contact','Mouth','Lip','Bore'):
                row=round((1210-z)/140)
                key='Row'+str(row) if n==189 else 'Cell%02d'%(row*4+round((x+210)/140))
                if part=='Open socket':v[:,1]=-384+(v[:,1]+384)*.45
                if part=='Mouth':v[:,1]=-384+(v[:,1]+384)*.5
            elif part=='Shutter rail':v[:,1]=-400+(v[:,1]+392)*.3
        if n==93:
            if part in ('Rotor','Divider','Mouth','Lip','Well','Bore','Cluster') or (part in ('Bezel','Glass') and y<-480):
                key='Div2' if z>1090 else 'Div8'
                if part=='Rotor':v[:,1]=v[:,1].min()+(v[:,1]-v[:,1].min())*.54
        if n==225:
            if part in ('Belt link','Lane'):continue
            if part in ('Cassette','Entrance') or (part in ('Bezel','Glass') and y>400):
                key='Magazine'
                if part=='Cassette':
                    v[:,1]=310+(v[:,1]-233.5)*.31
                    v[:,2]-=np.maximum(0,v[:,1]-325)*np.maximum(0,v[:,2]-1150)*.005
                elif part=='Entrance':v[:,1]=382+(v[:,1]-443)*.38
                else:v[:,1]-=100
            if part=='Feed':
                v[:,1]=-205+(v[:,1]+200)*.76
                v[:,2]-=np.maximum(0,-v[:,1]-225)*np.maximum(0,v[:,2]-1100)*.0035
            if part=='Upper housing':
                v[:,2]-=(9+np.maximum(0,-v[:,1]-157)*.97)*np.maximum(0,v[:,2]-1200)/223
            if part in ('Mouth','Lip','Well','Bore'):
                key='Outlet5'
                if part=='Mouth':v[:,1]=-792+(v[:,1]+792)*.45
        if n==280:
            if part in ('Mouth','Lip','Well','Bore') and z>630:
                key='Input'+str(round((951-z)/134)*3+round(x/134)+1)
                v[:,1]-=10
                if part=='Mouth':v[:,1]=-416+(v[:,1]+416)*.73
            if part in ('Radiator','Fin','Heat'):key='Bank'+str(i)
            if part=='Glass' and abs(x)>400:m='even' if i==-1 else 'odd'
        if part=='Cap' and abs(x)<2 and z>zc:
            v[:,2]=zc+211-(zc+211-v[:,2])*.62
        if n==124 and part in ('Joint','Axle') and abs(z-531)<1:
            v[:,0]=i*314+(v[:,0]-i*314)*.68
        if n==124 and part=='Pulse':
            v[:,2]=813+(v[:,2]-838)*.87
        if n==124 and abs(z-639)<1 and part in ('Joint','Axle','Seat','Bolt'):
            key='Fork'+str(i)
        if n==124 and abs(z-759)<1:
            if part in ('Joint','Axle'):v[:,0]=i*210+(v[:,0]-i*210)*.59
            if part in ('Seat','Bolt'):v[:,0]-=i*101
        if n==82 and abs(z-650)<1 and part in ('Joint','Axle','Seat','Bolt'):key='Arc'
        if n==82 and part=='Left arm':
            v[:,1]=0.50*v[:,1]
        if n==280 and (part in ('Rail','Shoulder') or (part=='Blank nameplate' and abs(x)>250) or
                (part in ('Bolt','Seat','Joint','Axle','Glass','Bezel') and abs(x)>255 and z>750)):
            key='Bank'+str(i)
        if ob.type=='MESH' and len(ob.data.vertices)==80:
            raw=np.array([p.co for p in ob.data.vertices])
            r=raw[:,0].max()
            if n==280 and part in ('Joint','Axle') and z>750:
                v[:,0]=i*440+(v[:,0]-i*440)*.725
            axis=ob.rotation_euler.to_quaternion()@Z
            pin(key,part,(v.max(0)+v.min(0))/2,r,np.ptp(v@np.array(axis)),axis,m,16 if r<35 else 24 if r<100 else 32,ob.modifiers[0].width)
        else:
            me.calc_loop_triangles()
            faces=np.array([t.vertices[:] for t in me.loop_triangles])
            add(key,m,ob.name,v,faces)
        ev.to_mesh_clear()
    for ob in originals:bpy.data.objects.remove(ob,do_unlink=True)
    # Receiver sockets bridge the gap to the reciprocating barrels. A full bore
    # lets the barrel travel while the counterbore stays fixed to the carrier.
    if n in (89,189,225,280):
        for j in range({89:16,189:16,225:5,280:9}[n]):
            if n==89:x,y,z,r,d=(j%4-1.5)*140,-354,1210-j//4*140,57,24
            if n==189:x,y,z,r,d=(j%4-1.5)*140,-354,1210-j//4*140,47,25
            if n==225:x,y,z,r,d=(j-2)*82,-764,775,39,18
            if n==280:
                x,y,z,r,d=(j%3-1)*134,-376,951-j//3*134,59,29
                pin('Input'+str(j),'Rear plunger',(x,-397,z),48,38,Y,S,24,1)
            if n==89:
                turned('chest','Liner',(x,y+2,z),[(0,59),(0,61),(d,61),(d,59)],-Y,S,14,True)
            else:
                tube('chest','Liner',(x,y+2,z),-Y,d,r+.75,r+(1.6 if n==225 else 4),S)
    if n==82:
        for z in (867,1117):tube('chest','Recoil guide',(-416,-234,z),-Y,71,121,124,S)
    if n==93:
        for x,y,z,r in [(399,-312,1280,154),(0,-487,824,189)]:
            tube('chest','Rotor seat',(x,y+6,z),-Y,54,r+2,r+8,S)
    if n==124:
        for i in (-1,1):
            pin('chest','Clevis',(325*i,0,639),44,67,X,S)
    return palette
