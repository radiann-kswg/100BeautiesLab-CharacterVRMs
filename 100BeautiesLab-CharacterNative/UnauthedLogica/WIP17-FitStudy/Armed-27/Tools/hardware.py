"""Bind approved r1..r4 detail groups; service components and engraved inserts."""
from source import *
A,D,S,B,W,K,T='Armor','Frame','Steel','Input','Plate','Rubber','Output'
def fit(add,palette,original,shift,dg,box,pin,tube,piece):
    specs=json.loads((scratch/(unit+'.json')).read_text())
    def plaque(i,base,q=Q(),key='chest'):
        side='left' if i>0 else 'right'
        label='Armor | '+('АМ-ЛГ 7274ИС'+unit if i>0 else '72-74 '+unit)
        k=specs['scale']
        def pt(x,d,h):return V(base)+q@V((x,d,h))
        for idx,mat in enumerate([A,'Oxide','Milled',B]):
            pts=[tuple(pt(x,d,h)) for kind,tri in specs[side][0] if kind==idx for x,d,h in tri]
            if pts:add(key,mat,label,pts,np.arange(len(pts)).reshape(-1,3))
        v=[tuple(pt(x*k,d,h*k)) for d in (0,6) for x,h in ((-122,-74),(122,-74),(122,78),(-122,78))]
        faces=[(4,6,5),(4,7,6)]
        for j in range(4):
            n=(j+1)%4
            faces.extend([(j,j+4,n+4),(j,n+4,n)])
        add(key,S,label,v,faces)
    def bearing(key,p,axis,r=9):
        tube(key,'Bush',V(p)-axis*14,axis,28,r+1,r+6,S)
        pin('chest','Pin',p,r,42,axis,D)
    for side,i in sides:
        if unit=='27':
            q=rot(Z,i*60)
            plaque(i,q@V((0,-925,610)),q)
        elif unit=='93':
            plaque(i,(i*296,-36,943),rot(Z,i*90))
        elif series!=4:
            x,y,h={'124':(363,-284,853),'225':(308,-262,983),'280':(358,-219,975),
                   '20':(447,-319,1252),'30':(343,-600,483),'112':(391,-250,688),'273':(370,-217,906)}[unit]
            plaque(i,(i*x,y,h))
        if series==3:
            box(side+'Door','Split crossbar',(i*89,252,cz+59),(174,28,90),D,3)
        if unit=='27':
            # Four nested slides beside the ejection path.
            for j in range(5):
                key='chest' if j==0 else 'Elevator' if j==4 else 'Rack'+str(j-1)
                box(key,'Lift rail',(i*(241+18*j),292,640),(16,56,341),[D,S,W,S,D][j],2)
                if j<4:box(key,'Gib',(i*(249+18*j),292,640),(2,40,336),B,.5)
            box('chest','Lift base',(i*239,221,609),(20,96,128),S,4)
            box('Elevator','Knee',(i*283,348,600),(80,50,60),S,3)
            box('Elevator','Anchor',(i*313,322,600),(15,24,56),D,2)
            box('Elevator','Link',(i*241,404,601),(35,160,45),W,3)
            pin('Elevator','Pin',(i*263,370,602),16,93,X,B)
        if unit=='112':bearing(side+'Scythe',(i*391,318,1324),X,21)
    if unit=='225':
        for j in range(PALLETS):
            p,a=link(j)
            key='Pallet%02d'%j
            pin(key,'Common axle',p,7,482,X,D,10,0)
            for k in range(-2,3):
                mid=p+X*(102*k)
                box(key,'Carrier',mid,(91,21,43),S,2,Q(X,a))
                box(key,'Feed link',mid+Q(X,a)@(Y*11),(79,7,36),B,1,Q(X,a))
        for side,i in sides:
            for j in range(PALLETS):
                p=link(j)[0]+X*i*247;q=link(j+1)[0]+X*i*247
                box('chest','Track',(p+q)/2+X*i*10,(10,22,(p-q).length+4),D,1,Z.rotation_difference(q-p))
    if series==4:
        from r4 import assign,install
        install(plaque,box,pin,tube)
    for idx,ob in enumerate(original):
        label=ob.name.split(' ',1)[-1]
        part=label.split('.')[0]
        ev=ob.evaluated_get(dg)
        m=ev.to_mesh()
        if not m.vertices:continue
        v=np.array([(ev.matrix_world@p.co)-shift for p in m.vertices])
        v[abs(v[:,2])<.0001,2]=0
        mid=(v.min(0)+v.max(0))*.5
        x,y,z=mid
        i=1 if x>0 else -1
        side='left' if i>0 else 'right'
        key='chest'
        mat=m.materials[0].name.split('.')[0]
        if series==1 and idx<49:
            if part in ('Knuckle','Hinge pin'):continue
            if part=='Hinge bracket':v[:,1]=211+(v[:,1]-211)*1.16
            elif idx in (2,5) or idx>=7:
                key=side+'Door'
                if part=='Toggle':v[:,0]=x+(v[:,0]-x)*.98
        elif series==2 and (idx<7 or (y>200 and y<272 and abs(x)<236 and abs(z-cz)<185 and part in ('Door jamb','Hinge seat','Door hinge','Leaf','Lock tab','Latch half','Door reveal','Bolt','Hex','Socket','Vent','Slat','Fan','Slot','Groove','Vent slot','Pin','Rear door','Vent mouth','Vent frame'))):
            if part in ('Door jamb','Hinge seat','Door hinge','Leaf'):continue
            if y>200:key=side+'Door'
        elif series==3 and (idx<25 or part in ('Hinge mount','Hinge leaf','Hinge pin','Stop','Latch','Catch') and y>195):
            if part in ('Rear crossbar','Hinge mount','Hinge leaf','Hinge pin','Stop') or (part=='Panel' and y>0):continue
            if y>=220:key=side+'Door'
        elif series==4:
            key,mat=assign(ob,part,mid,v,mat)
            if not key:continue
        elif unit=='93':
            if (x>225 and y<-335 and z>1030) or part in ('Fore ring','Extended tube','Tube brace','Longitudinal','Ring trim'):
                key='Divide2'
                if part=='Extended tube':v[:,1]=np.minimum(v[:,1],-330)
            elif part in ('Triple','Sleeve','Seal','Ferrule','Bore','Lip') and z<1000:
                key='Divide8'
                if part in ('Sleeve','Triple'):v[:,1]=np.minimum(v[:,1],-478)
            elif part in ('Chest plate','Socket') and y<-425:key='Divide8'
            if part=='Drum':v[:,1]=np.maximum(v[:,1],-430)
        elif unit=='124' and part in ('Blade','Blade face','Heat trace','Guard','Clamp'):
            key=side+'Knife'
        elif unit=='280':
            if part in ('Radiator','Fin channel','Heat pipe','Root','Clevis') or (abs(x)>295 and z>883 and abs(y-67)<110 and part in ('Hex','Socket')):
                key=side+'Fan'
            if part in ('Muzzle','Contact','Bore liner','Well','Breech'):
                key='Port'+str(round((960-z)/143)*3+round(x/143)+1)
                v[:,1]-=7
            if part=='Lens' and abs(x)>325:mat='even' if i<0 else 'odd'
        elif unit=='225':
            if part in ('Lane','Carrier','Feed link','Link rebate'):continue
            if part in ('Muzzle','Contact','Bore liner','Well','Breech'):
                key='Outlet';v[:,1]-=18
        elif unit=='20':
            if part in ('Shield','Shield spine','Gills') or abs(x)>731:key=side+'Shield'
            elif part in ('Hot jaw','Jaw insert','Hot edge','Heater','Heater pad','Contact pin','Filament') or (y<-370 and abs(x-i*447)<350 and z>480 and mat=='Heat'):
                a=math.degrees(math.atan2(x-i*447,z-817))
                key=side+'Jaw'+str(round((a-37)/90)%4)
            elif y<-305 and z>483 and abs(x)>230:
                key=side+'Wrist'
        elif unit=='27':
            k=2 if y>251 else int(x>0)
            q=rot(Z,(-60,60,180)[k])
            if part=='Downward heater':mat='leaf'+str(k)
            if k==2 and part!='Spoke':key='Elevator'
            if part=='Spoke' and k==2:continue
            if part=='Vane':
                local=q.inverted()@V(mid)
                key='Inlet'+str(k*3+1+round(local.x/151))
                v[:,2]+=16
        elif unit=='30':
            if part=='Coupling':
                key='Feed'+str(round((math.degrees(math.atan2(x,z-1107))-22.5)/45)%8)
            if part in ('Gate','Central port') and y<-460:key='Breech'
        elif unit=='112':
            if part in ('Long arm','Sickle','Blade','Cheek plate','Clamp','Hot edge','Thermal channel') or (z>910 and y<250) or (abs(x)>488 and y<-400):key=side+'Scythe'
        elif unit=='273':
            if part in ('Clear bar','Strip','Clear','Slide','Guide runner') or (abs(x)>600 and y<-595 and z>1420):key='Clear'
            if part=='Latch' or part=='Seam' and z>1380:
                key='Lid'+str(round(x/145+3.5))
                v[:,1]=-535+(v[:,1]-131)*.048
                v[:,2]=1288+(v[:,2]-z)*6
        if series==2 and 210<y<275 and abs(x)<215 and abs(z-cz)<178 and part in ('Intake','Hex pin','Vane'):key=side+'Door'
        if key.endswith('Door') and series in (2,3):
            if part in ('Rear door','Rear plate'):
                v[:,0]*=.976
                v[:,1]=246+(v[:,1]-246)*.81
            if unit=='30':v[:,1]=242+(v[:,1]-242)*.59
        if unit=='93' and part in ('Bezel','Glass rim','Lens') and y<-420 and abs(z-807)<1:
            key='Divide8'
        if unit=='124':
            if 456<z<635 and y<180 and abs(x)<355 and part in ('Hub','Spindle','Pivot','Bearing','Key','Hex pin'):
                v[:,0]=i*(200+(abs(v[:,0])-120)*.68)
            if key.endswith('Knife'):v[:,0]+=i*15
        if unit=='225':
            if part=='Magazine support':
                v[:,1]*=.78
                v[:,2]=1172+(v[:,2]-1172)*.74
            if part=='Outlet':v[:,2]=1170+(v[:,2]-1170)*.67
            if part=='Entry':v[:,2]-=14
        if unit=='20':
            if part in ('Insulator','Terminal','Heater','Recess','Hot edge','Jaw insert','Hot jaw') and y<-400:
                key=side+'Jaw'+str(round((math.degrees(math.atan2(x-i*447,z-817))-37)/90)%4)
            elif part in ('Trunnion','Thrust plate','Lock') and y<-330:key=side+'Wrist'
            elif key.endswith('Wrist') and part not in ('Gauntlet','Contact','Lens','Bezel','Trunnion','Thrust plate','Lock'):key='chest'
        if unit=='280' and (part in ('Hex','Socket','Clevis','Radiator','Fin channel','Heat pipe','Root') and z>830 and abs(x)>252 and -45<y<180):
            key=side+'Fan'
        if unit=='30':
            if part=='Rear pod' or (y>445 and 210<abs(x)<418 and z>292):v[:,0]=i*(249+(abs(v[:,0])-222)*.86)
            if part=='Fork':
                v[:,0]+=i*46
                v[:,2]*=.86
            if abs(x)<109 and z<285 and y>500:v[:,2]*=.958
            if part=='Coupling':
                a=round((math.degrees(math.atan2(x,z-1107))-22.5)/45)*45+22.5
                axis=rot(Y,a)@Z
                tube(key,'Feed sleeve',V((0,-463,1107))+axis*246,axis,24,29,34,B)
                continue
        if unit=='112':
            if not key.endswith('Door') and part in ('Upper arm','Piston','Sleeve','Seat','Gasket','Bolt','Lock','Trunnion','Thrust plate'):
                key=side+'Scythe' if (y<-317 and z>810) or (z>1110 and y<199) else 'chest'
            if z<1100 and y>0 and not key.endswith('Door'):key='chest'
        if unit=='273':
            if key.startswith('Lid'):v[:,1]-=21 if part=='Seam' else 12
            if part=='Guide runner':v[:,1]-=24
        if series==4:
            if part in ('Hatch eye','Journal','Lid hinge'):
                axis,span,ri,ro={'Hatch eye':(X,27,12,21),'Journal':(Y,78,25,48),'Lid hinge':(X,46,15,27)}[part]
                tube(key,'Bored '+part,V(mid)-axis*span*.5,axis,span,ri,ro,mat)
                ev.to_mesh_clear()
                continue
            if unit=='06' and part=='Dark well':
                j=round(y/598)+1
                axis=rot(Z,i*(14+j*56))@Y
                tube(key,'Bored well',V(mid)-axis*3,axis,6,38,52,mat)
                ev.to_mesh_clear()
                continue
            if unit=='06' and part=='Wheel rim' and np.ptp(v[:,0])>253:
                tube(key,'Inboard race',V((i*362.5,y,z)),X*i,9,69,86,mat)
                v[:,0]=i*(618+(abs(v[:,0])-618)*.967)
            if unit=='14':
                for j in range(3):
                    # The bearing and its outer fasteners must follow the proximal segment.
                    dx=abs(x)-(384+111*j)
                    if -1<dx<75 and math.hypot(y-547-71*j,z-1242+164*j)<56 and key=='chest':
                        key=side+'Blade'+str(j)
            if part=='Front jamb':
                key='Hatch'
                v[:,0]*=.925
                v[:,2]=cz+(v[:,2]-cz)*.90
                v[:,1]-=17
            if 'Wheel' in key:
                cy,rad0=((int(key[-1])-1)*598,285) if unit=='06' else (286,174)
                yz=v[:,1:]-[cy,rad0]
                dist=np.linalg.norm(yz,axis=1)
                v[:,1:]=[cy,rad0]+yz*np.minimum(1,rad0/np.maximum(.01,dist))[:,None]
        if key=='chest' and z<cz-195 and abs(x)>90:key=side+('Foot' if z<300 else 'LowerLeg' if z<480 else 'UpperLeg')
        if key=='chest' and part in ('Visor','Mask','Helmet','Cranium','Eye','Jaw','Cheek guard','Lens','Horn') and y<0:key='head'
        m.calc_loop_triangles()
        faces=np.array([t.vertices[:] for t in m.loop_triangles])
        tri=v[faces]
        ok=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)>1e-6
        if ok.any():add(key,mat,'Armor '+label,v,faces[ok])
        ev.to_mesh_clear()
