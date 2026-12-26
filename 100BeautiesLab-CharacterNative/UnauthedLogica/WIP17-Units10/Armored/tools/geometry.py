"""Fit the signed-off blockout and the carved proof panels to the rigid carriers."""
from source import *
A,D,S,B,W,K,T='Armor','Frame','Steel','Input','Plate','Rubber','Output'
def assemble(add):
    ref=json.loads(fixed.read_text())['units'][unit]
    shift=V((-2355 if unit=='181' else -785,0,0))
    palette={}
    def load(src,panels):
        with bpy.data.libraries.load(str(src),link=False) as (a,b):
            if panels:b.objects=[n for n in a.objects if n.startswith(unit+' | ')]
            else:b.collections=[unit]
        objects=b.objects if panels else [o for o in b.collections[0].objects if 'Blank nameplate' not in o.name]
        for ob in objects:
            bpy.context.scene.collection.objects.link(ob)
            for m in ob.data.materials:
                if not m:continue
                bs=m.node_tree.nodes.get('Principled BSDF').inputs
                palette[m.name.split('.')[0]]=(*m.diffuse_color[:3],bs['Metallic'].default_value,bs['Roughness'].default_value)
            for mod in ob.modifiers:
                if mod.type=='BEVEL' and mod.width<15:mod.segments=1
            if ob.type=='CURVE':ob.data.bevel_resolution=1
        return objects
    original=load(study,False)
    panels=load(proof,True)
    assert len(panels)==2 and len(original)==(344 if unit=='181' else 353)
    dg=bpy.context.evaluated_depsgraph_get()
    serial=0
    def piece(key,mat,label,v,f,bevel=0):
        nonlocal serial
        serial+=1
        bm=bmesh.new()
        pts=[bm.verts.new(p) for p in v]
        for face in f:bm.faces.new([pts[i] for i in face])
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        if bevel:bmesh.ops.bevel(bm,geom=list(bm.edges),offset=bevel,segments=1,affect='EDGES',clamp_overlap=True)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.verts.index_update()
        if bm.calc_volume(signed=True)<0:bmesh.ops.reverse_faces(bm,faces=list(bm.faces))
        add(key,mat,label+' #'+str(serial),[tuple(p.co) for p in bm.verts],[[p.index for p in face.verts] for face in bm.faces])
        bm.free()
    def box(key,label,p,size,mat,b=1,q=Q()):
        x,y,z=V(size)/2
        v=[V(p)+q@V((i*x,j*y,k*z)) for k in (-1,1) for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))]
        piece(key,mat,label,v,[(0,3,2,1),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],min(b,min(size)*.35))
    def turned(key,label,p,rows,axis,mat,n,loop=False):
        q=Z.rotation_difference(V(axis))
        v=[V(p)+q@V((r*cos(2*pi*j/n),r*sin(2*pi*j/n),z)) for z,r in rows for j in range(n)]
        f=[]
        for i in range(len(v) if loop else len(v)-n):
            j=i+1 if (i+1)%n else i+1-n
            f.append((i,j,(j+n)%len(v),(i+n)%len(v)))
        if not loop:f.extend([tuple(range(n)),tuple(range(len(v)-n,len(v)))])
        piece(key,mat,label,v,f)
    def pin(key,label,p,r,length,axis,mat,n=16,b=1.4):
        a=length/2;b=min(b,a*.65,r*.26)
        rows=[(-a,r-b),(-a+b,r),(a-b,r),(a,r-b)] if b else [(-a,r),(a,r)]
        turned(key,label,p,rows,axis,mat,n)
    def screw(key,p,axis,r=5):
        pin(key,'Socket',p,r,3,axis,D,10,0)
        pin(key,'Hex',V(p)+axis*1.6,r*.68,2,axis,S,6,0)
    for ob in original+panels:
        label=ob.name[4:]
        part=label.split('.')[0]
        if part in ('Lip','Bore','Mouth','Contact','Side tube','Drum','Rotary wrist','Face','Roller','Axle','Rim','Swivel','Tracker'):continue
        ev=ob.evaluated_get(dg)
        m=ev.to_mesh()
        v=np.array([(ev.matrix_world@p.co)-shift for p in m.vertices])
        mid=(v.min(0)+v.max(0))*.5
        x,y,z=mid
        i=1 if x>0 else -1
        side='left' if i>0 else 'right'
        key='chest'
        if label in ref['moving']:
            key='Hatch';v[:,1]-=36
        elif part in ('Neck','Collar'):key='neck'
        elif part in ('Rounded head','Chin split','Visor','Brow','Ear','Slot','Select') or (part in ('Glass','Bezel') and z>1200):key='head'
        elif part in ('Wedge','Shoulder axle','Shoulder vent') or ob in panels or (part in ('Seat','Bolt') and abs(x)>555):key=side+'Shoulder'
        elif part in ('Upper arm','Arm face'):key=side+'UpperArm'
        elif part in ('Elbow','Bearing') or (part in ('Seat','Bolt') and abs(x)>540):key=side+'LowerArm'
        elif part=='Belt':key='spine'
        elif part=='Pelvis':key='hips'
        elif part in ('Thigh','Greave'):key=side+'UpperLeg'
        elif part in ('Joint','Blade mount') or (part in ('Seat','Bolt') and z<400):key=side+'LowerLeg'
        elif part=='Hub' and z<300:continue
        elif part in ('Track','Wheel bed','Tread','Folded blade') or (part in ('Recess','Heater','Terminal','Insulator') and z<500):key=side+'Foot'
        elif part in ('Glass','Bezel'):key=side+'Sight'
        elif part in ('Hub','Pin'):key=side+'Drum'
        elif part in ('Shroud','Rear cap','Cover','Radiator','Fin','Recess','Heater','Terminal','Insulator') or (part in ('Seat','Bolt') and z<600) or (part=='Cap' and y<-450):key=side+'Hand'
        if part=='Input':override='Lamp'
        elif part=='Select':override='Select'+str(4>>round((x-49)/34))
        else:override=None
        if part=='Tread':
            q=ob.rotation_euler.to_quaternion()
            if z>20:
                for t in (-1,1):
                    box(key,'Shoe',V(mid)+q@V((t*61,0,-16)),(115,22,4),S,.85,q)
            box(key,'Hinge',V(mid)+q@V((i*127,0,0)),(5,24,14),S,1,q)
        if ob.type=='MESH' and len(ob.data.vertices)==80:
            points=np.array([p.co for p in ob.data.vertices])
            r=points[:,0].max();h=np.ptp(points[:,2])
            axis=ob.rotation_euler.to_quaternion()@Z
            if key.endswith('Sight'):mid[2]+=16
            if part=='Greave':mid[0]-=i*10;r=88
            if part=='Cap':mid[0]+=i*np.sign(x*i-416)*6
            pin(key,label,mid,r,h,axis,m.materials[0].name.split('.')[0],12 if r<24 else 20 if r<70 else 32,ob.modifiers[0].width)
        else:
            m.calc_loop_triangles()
            f=np.array([t.vertices[:] for t in m.loop_triangles])
            ids=np.array([t.material_index for t in m.loop_triangles])
            for j in np.unique(ids):
                mat=override or (m.materials[j].name.split('.')[0] if m.materials[j] else A)
                add(key,mat,'Armor '+label,v,f[ids==j])
        ev.to_mesh_clear()
    for ob in original+panels:bpy.data.objects.remove(ob,do_unlink=True)
    # Narrow guide bed between the bottom cap and the full-size sphere.
    box('Tray','Bed',(0,0,761.7),(246,361,5.2),W,1.2)
    box('Tray','Front sill',(0,-181,762),(244,6,6),D,1.4)
    for i,side in [(1,'left'),(-1,'right')]:
        box('chest','Jamb',(i*216,-213,940),(37,12,372),D,2)
        box('chest','Guide seat',(i*142,0,759.5),(26,364,4),D,.8)
        box('Slide','Runner',(i*141,0,766),(24,360,6),S,1)
        box('Tray','Runner lip',(i*141,0,773),(22,360,5),D,.7)
        box('Tray','Return',(i*122,0,769),(10,360,13),W,1)
        box('Tray','Trim',(i*141,0,776),(10,344,2),B,.5)
        pin('chest','Hinge shaft',(i*151,-214,1159),4,73,X,S)
        pin('chest','Knuckle',(i*143,-214,1159),10,34,X,D)
        box('chest','Bracket',(i*143,-201,1154),(29,34,18),S,2)
        turned('Hatch','Hinge eye',(i*176,-214,1159),[(-13,5),(-13,9),(13,9),(13,5)],X,W,20,True)
        box('Hatch','Hinge arm',(i*176,-230,1135),(21,12,39),W,2,rot(X,-29))
        # Panel returns and fasteners. Stay within the cheek and hatch envelopes.
        for z in (1114,1062):screw('Hatch',(i*207,-308,z),-Y,6)
        for z in (1082,944):screw('Hatch',(i*28,-354,z),-Y)
        for z in (1070,1100):
            box('Hatch','Chest reveal',(i*124,-308,z),(125,3,5),S,.8)
        box('Hatch','Apron reveal',(i*123,-317.5,955),(186,3,5),D,.8)
        box('Hatch','Apron rebate',(i*123,-317.5,946),(184,3,4),S,.8)
        for t in (-1,1):
            screw('Hatch',(i*(118+79*t),-318,923),-Y,5)
            screw('head',(i*143,-196.5,1355+72*t),-Y,5)
            screw('head',(i*138,148.5,1355+72*t),Y,5)
        box('head','Casing joint',(i*182.5,0,1442),(3,219,4),S,.7)
        box('head','Rear joint',(i*79,148.5,1442),(155,3,4),S,.7)
        for j in range(4):
            box('head','Inset',(i*77,148.5,1314+14*j),(71,4,7),D,1)
        upper=side+'UpperArm'
        x=i*416
        for j in range(3):box(upper,'Elbow seam',(x,-127,868+19*j),(142,4,8),D,1)
        for t in (-1,1):
            screw(upper,(x+68*t,-127,980),-Y,7)
            box(upper,'Side joint',(i*531,5,930+t*21),(4,175,5),S,1)
        hand=side+'Hand';drum=side+'Drum';sight=side+'Sight'
        pin(side+'LowerArm','Swivel',(x,14,737),97,60,Z,S,32,3)
        pin(hand,'Swivel base',(x,14,700),94,12,Z,D,32)
        box(hand,'Sight seat',(x,-276,702),(102,119,6),W,1)
        box(sight,'Tracker',(x,-276,737.5),(119,149,61),D,10)
        for j in (-1,1):
            pin(sight,'Tilt pivot',(x+j*59,-276,735),18,8,X,S,16)
            pin(sight,'Pivot cap',(x+j*64,-276,735),9,4,X,B,8)
            box(hand,'Shroud seam',(x+j*125,-70,541),(4,422,5),D,.8)
            box(hand,'Barrel joint',(x+j*125,-267,587),(4,6,161),S,1)
            pin(hand,'Side tube',(x+j*124,-351,566),14,280,Y,W,20)
            for y in (-457,-398,-323):pin(hand,'Band',(x+j*124,y,566),16,10,Y,D,20)
            for y in (-294,141):screw(hand,(x+j*125,y,665),j*X,7)
        pin(hand,'Rotary wrist',(x,-344,587),118,43,Y,D,40,3)
        pin(drum,'Drum',(x,-417,587),107,100,Y,S,40,3)
        pin(drum,'Face',(x,-473,587),103,14,Y,W,40,2)
        for y in (-388,-446):pin(drum,'Flange',(x,y,587),109,8,Y,D,40)
        for j in range(6):
            a=pi*j/3
            p=V((x+70*sin(a),-480,587+70*cos(a)))
            turned(drum,'Mouth',p,[(-16,14),(-16,20),(-14,22),(3,22),(3,14)],Y,D,20,True)
            turned(drum,'Lip',p,[(-18,14.2),(-18,18),(-16,19),(-15,14.2)],Y,S,20,True)
            pin(drum,'Recess floor',p-Y*.55,14.5,1,Y,K,20,0)
            screw(drum,(x+89*sin(a+pi/6),-480,587+89*cos(a+pi/6)),-Y,4)
        if unit=='381':
            turned('chest','Contact',(i*87,296,998),[(-4,17),(-4,23),(4,23),(4,17)],Y,T,24,True)
        # Independent wheel cheeks on each side of the stationary tread bed.
        for j,(y,z,r) in enumerate([(-247,110,51),(-102,143,90),(91,155,98),(258,128,66)]):
            k=side+'Wheel'+str(j)
            for t in (-1,1):
                for label,d,h,ratio,mat in [('Roller',131.4,5,.98,D),('Rim',136,5,.77,W),('Axle',140,5,.46,S),('Hub',144,5,.26,B)]:
                    pin(k,label,(207*i+d*t,y,z),r*ratio,h,X,mat,24 if ratio>.5 else 16)
                for a in range(0,360,60):
                    pin(k,'Wheel socket',(207*i+139*t,y+r*.615*cos(rad(a)),z+r*.615*sin(rad(a))),r*.069,2,X,D,8,0)
        for y,z in [(-390,430),(-329,290),(-404,108)]:
            screw(side+'Foot',(325*i,y,z),i*X,7)
    return palette