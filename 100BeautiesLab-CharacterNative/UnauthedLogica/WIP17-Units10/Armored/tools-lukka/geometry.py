"""Fit the signed-off blockout and the carved proof panels to the rigid carriers."""
from source import *
A,D,S,B,W,K,T='Armor','Frame','Steel','Input','Plate','Rubber','Output'
def assemble(add):
    ref=json.loads(fixed.read_text())['units'][unit]
    shift=V((785 if unit=='182' else 2355,0,0))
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
    assert len(panels)==2 and len(original)==(207 if unit=='182' else 217)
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
    def rod(key,label,a,b,r,mat,n=20):
        pin(key,label,(a+b)*.5,r,(b-a).length,(b-a).normalized(),mat,n)
    def tube(key,label,a,axis,depth,inner,outer,mat):
        turned(key,label,a,[(0,inner),(0,outer-1),(1,outer),(depth-1,outer),(depth,outer-1),(depth,inner)],axis,mat,24,True)
    def hydraulic(i,t):
        # The two parallel shafts enter a common sleeve. The oblong bore
        # encloses their projected circles throughout the stroke.
        hip,knee=points(i,t)
        upper,lower,foot=limb(i,t)
        u=(knee-hip).normalized()
        offset=V((53*i,0,-21))
        delta=offset-u*offset.dot(u)
        x=delta.normalized();y=u.cross(x)
        lip=hip.lerp(knee,.54)
        tail=lip-u*37
        rod(upper,'Thigh',hip,tail-u,45,D)
        rod(upper,'Sleeve',hip.lerp(knee,.14),tail,62,W,32)
        rod(upper,'Ram',hip+offset,tail+delta,30,A)
        for f in (.17,.2,.37):
            pin(upper,'Crimp',hip.lerp(knee,f),63,5,u,S if f!=.2 else D,32)
        # Matched rings sampled by common outward normals.
        def oval(d,outer):
            pts=[]
            for j in range(32):
                a=2*pi*j/32
                normal=x*cos(a)+y*sin(a)
                p=lip+d*u
                r=62 if outer else 48
                h=32 if outer else 23
                pts.append(p+(delta+h*normal if delta.dot(normal)>r-h else r*normal))
            return pts
        rows=[oval(-38,False),oval(-38,True),oval(0,True),oval(0,False)]
        faces=[(k*32+j,k*32+(j+1)%32,((k+1)%4)*32+(j+1)%32,((k+1)%4)*32+j)
               for k in range(4) for j in range(32)]
        piece(upper,'Plate','Sleeve throat',sum(rows,[]),faces,1)
        rod(lower,'Slide shaft',lip-7*u,knee,45,D,28)
        rod(lower,'Piston',lip+delta-7*u,knee+offset,19,S)
        pin(lower,'Seal',lip+delta+36*u,31,13,u,B,24)
        pin(lower,'Seal rim',lip+delta+45*u,28,5,u,D,24)
        for d in (35,43):
            pin(lower,'Gland',lip+d*u,46,4,u,S,24)
        if t>0:
            # Keep the square strut on the original centreline. Split it
            # on planes normal to the slide to clear the full stroke.
            a=V((396*i,33,844));b=V((437*i,269,640))
            d=(b-a).normalized()
            q=Z.rotation_difference(d)
            offsets=[q@V((j*36.5,k*36.5,0)) for j,k in ((-1,-1),(1,-1),(1,1),(-1,1))]
            def cut(h):
                return [a+v+d*((lip-a-v).dot(u)+h)/d.dot(u) for v in offsets]
            faces=[(0,3,2,1),(4,5,6,7)]+[(j,(j+1)%4,(j+1)%4+4,j+4) for j in range(4)]
            piece(upper,D,'Rear strut',[a+v-d*8 for v in offsets]+cut(-36),faces,8)
            piece(lower,D,'Rear strut end',cut(30)+[b+v+d*8 for v in offsets],faces,6)
        # Subtle steps on the two knee faces, inset fasteners on the blade.
        for j in (-1,1):
            tube(lower,'Knee ring',knee+j*X*93,j*X,4,36,46,W)
            for a in range(0,360,90):
                pin(lower,'Ring socket',knee+j*X*97+V((0,41*cos(rad(a)),41*sin(rad(a)))),3,2,X,D,8,0)
        q=rot(Z,-i*t*18)
        origin=V((knee.x,knee.y,0))
        def local(a,b,c):return origin+q@V((i*a,t*b,c))
        for a,z in ((-34,482),(38,482),(14,256),(-25,286)):
            screw(foot,local(a,72.5,z),q@(t*Y),4)
        for z in (318,350,382):
            box(foot,'Blade rebate',local(0,72,z),(39,3,5),S,.8,q)
        for a,z in ((-62,467),(61,464),(-54,251),(56,215)):
            screw(foot,local(a,-53,z),q@(-t*Y),6)
        for z in (269,280):
            box(foot,'Back panel',local(0,-53,z),(111,3,4),D,.6,q)
    def cable(points_,i,t,r,idx,slip):
        # Existing heater wire, interrupted only by the sliding contact.
        hip,knee=points(i,t)
        u=(knee-hip).normalized()
        upper,lower,foot=limb(i,t)
        mat='carry'+str(idx)
        p=V(slip)
        def run(key,vs):
            for a,b in zip(vs,vs[1:]):
                d=(b-a).normalized()
                rod(key,'Lead',a-d*2,b+d*2,r,mat,12)
        run(lower,points_[:3]+[p+u*39])
        rod(lower,'Contact',p+u*41,p-u*7,r,mat,12)
        run('chest',[p-u*40]+points_[3:])
        pin('chest','Lead ferrule',p-u*39,r+5,6,u,S)
        tube('chest','Lead sleeve',p-u*42,u,42,r+4,r+8,D)
        tube('chest','Lead cuff',p-u*6,u,6,r+4,r+9,B)
    def wires(ob,part):
        vs=[V(pt.co[:3]) for pt in ob.data.splines[0].points]
        i=1 if vs[0].x>0 else -1
        if part=='Inter-leg':
            j=0 if i<0 else 2
            cable(vs[:4],i,-1,9,j,(i*390,-293,691))
            cable(vs[6:][::-1],i,1,9,j,(i*530,278,685))
            for a,b in zip(vs[3:6],vs[4:7]):
                rod('chest','Hip lead',a,b,9,'carry'+str(j),12)
        elif part=='Rear link':
            cable(vs[:3]+vs[4:],i,1,8,1,(i*319,319,640))
        else:
            vs[-1].z-=44
            cable(vs,i,-1,7,3,(110,-350,635))
    for ob in original+panels:
        label=ob.name[4:]
        part=label.split('.')[0]
        if part in ('Strut','Thigh','Sleeve','Ram','Seal','Piston'):continue
        if part in ('Inter-leg','Rear link','End lamps'):
            wires(ob,part)
            continue
        ev=ob.evaluated_get(dg)
        m=ev.to_mesh()
        v=np.array([(ev.matrix_world@p.co)-shift for p in m.vertices])
        mid=(v.min(0)+v.max(0))*.5
        x,y,z=mid
        i=1 if x>0 else -1
        side='left' if i>0 else 'right'
        key='chest';override=None
        if label in ref['moving']:
            key='Hatch';v[:,1]-=36;mid[1]-=36
            if part in ('Rounded head','Chin split','Visor','Brow','Bezel','Glass','Ear','Slot'):key='head'
            if part=='Bridge':key='neck'
        elif part in ('Lamp','Indicators','Cn+4','OVR'):
            v[:,2]-=44;mid[2]-=44
            if part=='Lamp':override='cn4' if i<0 else 'ovr'
        elif part in ('Wedge','Shoulder axle','Shoulder vent','Shoulder cuff') or ob in panels or (part in ('Seat','Bolt') and abs(x)>555 and z>900):key=side+'Shoulder'
        elif part=='Hip':key='hips'
        elif part=='Pivot':key=limb(i,np.sign(y))[0]
        elif z<650:
            t=-1 if y<0 else 1
            _,lower,foot=limb(i,t)
            key=lower if part in ('Knee','Hinge') or (part in ('Seat','Bolt') and z>500) else foot
            if part=='Heater' and unit=='382':override='carry'+str(legs.index((i,t)))
        if ob.type=='MESH' and len(ob.data.vertices)==80:
            points_local=np.array([p.co for p in ob.data.vertices])
            r=points_local[:,0].max();h=np.ptp(points_local[:,2])
            axis=ob.rotation_euler.to_quaternion()@Z
            pin(key,label,mid,r,h,axis,override or m.materials[0].name.split('.')[0],16 if r<24 else 24 if r<70 else 32,ob.modifiers[0].width)
        else:
            m.calc_loop_triangles()
            f=np.array([t.vertices[:] for t in m.loop_triangles])
            ids=np.array([t.material_index for t in m.loop_triangles])
            for j in np.unique(ids):
                mat=override or (m.materials[j].name.split('.')[0] if m.materials[j] else A)
                add(key,mat,'Armor '+label,v,f[ids==j])
        ev.to_mesh_clear()
    for ob in original+panels:bpy.data.objects.remove(ob,do_unlink=True)
    for i,t in legs:hydraulic(i,t)
    if unit=='382':
        box('chest','Lamp mount',(0,-209,716),(152,31,37),S,4)
        box('chest','Lamp support',(0,-186,723),(152,30,19),D,3)
    box('Tray','Bed',(0,0,759.8),(246,360,3.6),W,.8)
    box('Tray','Front sill',(0,-181,760),(244,6,4),D,.8)
    for i,side in [(1,'left'),(-1,'right')]:
        box('chest','Jamb',(i*216,-211.5,940),(37,5,372),D,2)
        box('chest','Guide seat',(i*142,0,759.5),(26,364,4),D,.8)
        box('Slide','Runner',(i*141,0,766),(24,360,6),S,1)
        box('Tray','Runner lip',(i*141,0,773),(22,360,5),D,.7)
        box('Tray','Return',(i*122,0,768),(10,360,15),W,1)
        box('Tray','Trim',(i*141,0,776),(10,344,2),B,.5)
        pin('chest','Hinge shaft',(i*151,-214,1158),4,73,X,S)
        pin('chest','Knuckle',(i*143,-214,1158),10,34,X,D)
        box('chest','Bracket',(i*143,-201,1153),(29,34,18),S,2)
        turned('Hatch','Hinge eye',(i*176,-214,1158),[(-13,5),(-13,9),(13,9),(13,5)],X,W,20,True)
        box('Hatch','Hinge arm',(i*176,-230,1134),(21,12,39),W,2,rot(X,-29))

        for z in (944,1092):
            screw('Hatch',(i*211,-356,z),-Y,5)
            box('Hatch','Reveal',(i*88,-356,z),(121,3,4),S,.7)
        for z in (919,997):
            screw('head',(i*83,-544.5,z),-Y,4)
        box('head','Shell seam',(i*131,-437,1014),(3,110,4),S,.65)
        for z in (1287,1198):
            box('chest','Spine seam',(i*251,221,z),(3,287,5),S,.8)
            for y in (98,337):screw('chest',(i*251,y,z-14),i*X,6)
        for x in (69,205):
            screw('chest',(i*x,392,1252),Y,6)
            screw('chest',(i*x,64,1304),-Y,6)
        box('chest','Rear split',(i*137,392,1288),(186,3,6),S,1)
        box('chest','Front split',(i*137,64,1271),(186,3,6),S,1)
        for z in (1183,1197,1211):
            box('chest','Front vent',(i*137,64,z),(102,5,6),D,1)
        for z in (813,906):
            for y in (-77,30):screw(side+'Shoulder',(i*462.5,y,z),i*X,6)
        for y in (-34,-18,-2):
            box(side+'Shoulder','Cuff seam',(i*462.5,y,859),(3,5,69),D,.8)
    return palette
