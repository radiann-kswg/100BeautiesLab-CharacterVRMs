"""Fit the signed-off blockout and the carved proof panels to the rigid carriers."""
from source import *
A,D,S,B,W,K,T='Armor','Frame','Steel','Input','Plate','Rubber','Output'
def assemble(add):
    shift=V(({'05':-3570,'06':-1190,'14':5950}[unit],0,0))
    palette={'Oxide':(.027,.032,.039,.2,.53),'Milled':(.335,.305,.265,.58,.35)}
    with bpy.data.libraries.load(str(study),link=False) as (a,b):b.collections=[unit]
    original=list(b.collections[0].objects)
    assert len(original)=={'05':248,'06':351,'14':278}[unit]
    for ob in original:
        bpy.context.scene.collection.objects.link(ob)
        for mat in ob.data.materials:
            bs=mat.node_tree.nodes.get('Principled BSDF').inputs
            palette[mat.name.split('.')[0]]=(*mat.diffuse_color[:3],bs['Metallic'].default_value,bs['Roughness'].default_value)
        for mod in ob.modifiers:
            if ' Foot' in ob.name:mod.width=4
            if mod.type=='BEVEL':mod.segments=min(2,mod.segments) if mod.width>=15 else 1
        if ob.type=='CURVE':ob.data.bevel_resolution=1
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

    def mark(side,i,key,x,y,z,depth):
        spec=json.loads((scratch/'plates.json').read_text())
        scale=spec['scale']
        tris,gap=spec[side]
        name='Armor | '+('АМ-ЛГ 7274ИС'+unit if i>0 else '72-74 '+unit)
        def pos(u,d,h):return (i*(x-d),y+i*u*scale,z+h*scale)
        corners=[(-128,-77),(128,-77),(128,77),(-128,77)]
        v=[pos(a,d,b) for d in (0,depth) for a,b in corners]
        f=[(4,6,5),(4,7,6)]
        for j in range(4):
            k=(j+1)%4
            f.extend([(j,j+4,k),(k,j+4,k+4)])
        add(key,A,name,v,f)
        for idx,material in enumerate([A,'Oxide','Milled',B]):
            v=[pos(*p) for m,tri in tris if m==idx for p in tri]
            if v:add(key,material,name,v,np.arange(len(v)).reshape(-1,3))
    def raw(key,label,v,m,mat):
        m.calc_loop_triangles()
        f=np.array([t.vertices[:] for t in m.loop_triangles])
        add(key,mat,'Armor '+label,v,f)
    def clipped(key,label,v,m,mat,normal,point):
        bm=bmesh.new()
        bm.from_mesh(m)
        for pt,p in zip(bm.verts,v):pt.co=p
        cut=bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],plane_co=point,plane_no=normal,clear_inner=True,dist=.0001)
        edges=[e for e in bm.edges if e.is_boundary]
        if edges:bmesh.ops.holes_fill(bm,edges=edges)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.verts.index_update()
        add(key,mat,'Armor '+label,[tuple(p.co) for p in bm.verts],[[p.index for p in face.verts] for face in bm.faces])
        bm.free()
    def common():
        box('Hatch','Seal panel',(0,-219,cz),(378,12,356),D,5)
        box('Tray','Bed',(0,0,cz-178.25),(246,348,3.5),W,.8)
        for side,i in sides:
            box('chest','Guide seat',(i*142,0,cz-179),(26,358,5),D,.8)
            box('Slide','Runner',(i*141,0,cz-172),(24,354,6),S,1)
            box('Tray','Runner lip',(i*141,0,cz-165),(22,354,5),D,.7)
            box('Tray','Return',(i*122,0,cz-170),(10,348,18),W,1)
            box('Tray','Trim',(i*141,0,cz-162),(10,344,2),B,.5)
            pin('chest','Hinge shaft',pivot+X*(i*146),4,68,X,S)
            pin('chest','Knuckle',pivot+X*(i*133),10,28,X,D)
            box('chest','Bracket',pivot+V((i*133,15,-10)),(26,37,26),S,2)
            turned('Hatch','Hinge eye',pivot+X*(i*165),[(-13,5),(-13,10),(13,10),(13,5)],X,W,20,True)
            box('Hatch','Hinge arm',pivot+V((i*165,-4,-28)),(20,10,46),W,2)
            for dz in (-125,125):
                screw('Hatch',(i*163,-225,cz+dz),-Y)
            for z in (cz-138,cz+134):
                box('chest','Rear split',(i*95,246,z),(122,3,4),D,.7)
            for y in (-96,85):
                screw('Tray',(i*109,y,cz-176.5),Z,4)
    for idx,ob in enumerate(original):
        label=ob.name[3:];part=label.split('.')[0]
        ev=ob.evaluated_get(dg)
        m=ev.to_mesh()
        v=np.array([(ev.matrix_world@p.co)-shift for p in m.vertices])
        mid=(v.min(0)+v.max(0))*.5
        x,y,z=mid
        i=1 if x>0 else -1
        side='left' if i>0 else 'right'
        key='chest'
        mat=m.materials[0].name.split('.')[0]
        skip=False
        if unit=='06':
            if idx==14:
                skip=True
                box('Hatch','Ceiling',(0,0,1021),(462,366,12),S,4)
            elif idx>=324:
                key='Hatch'
                if part=='Hood':v[:,2]=np.maximum(v[:,2],1015+.05*(v[:,2]-1015))
            elif 30<=idx<=41:key='head'
            elif part=='Floor':v[:,0]*=.92
            elif 51<=idx<183 or 192<=idx<324:
                j,r=divmod(idx-(51 if idx<183 else 192),44)
                if r==0:
                    skip=True
                    pin('hips','Axle',(i*247,y,285),105,212,X,D,28)
                    box('hips','Yoke',(i*244,y,385),(100,172,92),S,10)
                if 1<=r<=15:
                    key=side+'Wheel'+str(j)
                    if r==1:
                        skip=True
                        pin(key,'Tread',mid,284.9998,224,X,K,190,24)
                elif 19<=r<=25:skip=True
            if part=='Pod':key=side+('UpperArm','LowerArm','Hand')[j]
        elif idx==1:skip=True
        elif unit=='05':
            if 25<=idx<=41 and part not in ('Yoke','Vent well','Louvre'):
                key='Hatch' if idx<=27 else 'head'
                if part=='Nape':
                    front=v.copy()
                    front[:,2]-=.93*np.maximum(front[:,2]-cz-210,0)
                    clipped('neck',label,front,m,mat,-Y,(0,-222,0))
                    v[:,2]=np.maximum(v[:,2],cz+182+.06*(v[:,2]-cz-182))
                    clipped('chest','Neck socket',v,m,mat,Y,(0,-207,0))
                    skip=True
                if part=='Breast':v[:,1]=np.minimum(v[:,1],-215)
            if idx>=48:
                k=(idx-48)%100
                if k<31:key=side+('UpperLeg' if k<6 else 'LowerLeg' if k<15 else 'Foot')
                else:
                    j,r=divmod(k-31,23)
                    if r<5:
                        v[:,0]=i*(222+(abs(v[:,0])-222)*.70)
                    else:
                        key=side+'Wing'+str(j)
                        cy=186+j*105
                        v[:,1]=cy+(v[:,1]-cy)*.79
                        if part in ('Vane','Edge'):
                            clipped(key,label,v,m,mat,i*X,(i*358,0,0))
                            skip=True
                        elif part in ('Open loop','Open contact'):
                            v[:,0]+=i*42
        elif unit=='14':
            if 25<=idx<=43:
                key='Hatch' if idx<30 else 'head'
                if part=='Chest':v[:,1]=np.minimum(v[:,1],-215)
                if part=='Blank nameplate':skip=True
            if idx>=44:
                k=(idx-44)%117
                if 4<=k<=8:key=side+'UpperLeg'
                if 9<=k<=16:key=side+'LowerLeg'
                if 17<=k<=20:
                    key=side+'Foot'
                    skip=True
                    if k==17:
                        # The axle was inside a solid wheel. Keep both visible cheeks and the end bolt.
                        for sign in (-1,1):
                            p=V((i*310,204,212))+sign*X*99
                            pin(key,'Ankle cheek',p,86,10,X,D,36)
                            pin(key,'Ankle bearing',p+sign*X*6,65,5,X,S,32)
                            box(key,'Ankle tie',(i*310+sign*84,134,265),(35,36,39),D,5)
                        pin(key,'Ankle bolt',(i*422,204,212),27,14,X,S,6)
                        a=V((i*397,-186,515))
                        b=V((i*420,214,222))
                        rod(side+'LowerLeg','Piston end',a.lerp(b,.48)+i*X*9,b,20,S,24)
                if k==14:skip=True
                if 21<=k<=35:
                    key=side+'Wheel'
                    v[:,0]=i*310+(v[:,0]-i*310)*.755
                    if k==21:
                        skip=True
                        pin(key,'Tread',mid,173.9998,137.41,X,K,190,24)
                if 36<=k<=38:key=side+'Foot'
                if k in (13,15,16,36):
                    normal=V((0,-.84,.54)).normalized()
                    p=V((i*310,286,174))+normal*176
                    clipped(key,label,v,m,mat,normal,p)
                    skip=True
                if k>=39:
                    j,r=divmod(k-39,26)
                    if r<5:
                        key=side+('UpperArm','LowerArm','Hand')[j]
                    else:
                        key=side+('Blade' if r<=12 else 'Tip')+str(j)
                        if r<=12:
                            p=np.array([134+88*j,988-104*j])
                            end=np.array([547+71*j,1242-164*j])
                            d=end-p
                            length=np.linalg.norm(d)
                            axis=d/length
                            u=(v[:,1:]-p)@axis
                            if r<=6:
                                h=np.interp(u,[-50,0,length*.48,length,length+50],[66,71,length*.48,length-64,length-60])
                            else:
                                h=length*.5+.78*(u-length*.5)
                            v[:,1:]+=(h-u)[:,None]*axis
                        if r in (24,25):
                            v[:,0]-=i*3
        if not skip:
            if ob.type=='MESH' and len(ob.data.vertices)==80 and key in ('chest','head','Hatch') and not (unit=='05' and idx>=79):
                pts=np.array([p.co for p in ob.data.vertices])
                r=pts[:,0].max();h=np.ptp(pts[:,2])
                axis=ob.rotation_euler.to_quaternion()@Z
                pin(key,label,mid,r,h,axis,mat,16 if r<24 else 24 if r<70 else 32,ob.modifiers[0].width)
            else:raw(key,label,v,m,mat)
        ev.to_mesh_clear()
    for ob in original:bpy.data.objects.remove(ob,do_unlink=True)
    if unit=='06':
        box('Tray','Bed',(0,0,cz-178.25),(328,300,3.5),W,.8)
        for side,i in sides:
            mark(side,i,'chest',640,-598,636,6)
            box('chest','Lift guide',(i*183,131,814),(14,38,356),D,2)
            box('chest','Anchor',(i*185,131,638),(17,38,18),S,2)
            box('Slide','Slide',(i*170,131,815),(9,34,352),S,1)
            box('Tray','Lift riser',(i*159,131,805),(9,28,338),D,1)
            box('Tray','Rail trim',(i*159,117,805),(4,3,288),B,.6)
            pin('chest','Hinge shaft',pivot+X*(i*146),4,68,X,S)
            pin('chest','Knuckle',pivot+X*(i*133),10,28,X,D)
            box('chest','Bracket',pivot+V((i*133,0,-22)),(26,28,46),S,2)
            turned('Hatch','Hinge eye',pivot+X*(i*165),[(-13,5),(-13,10),(13,10),(13,5)],X,W,20,True)
            box('Hatch','Hinge arm',pivot+V((i*165,-13,22)),(20,12,36),W,2,rot(X,31))
            for j in range(3):
                p=V((i*490,(j-1)*598,896))
                q=rot(Z,i*(14+j*56))
                axis=q@(-Y)
                key=side+'Recoil'+str(j)
                # A separate annular collar allows the sleeve to retreat inside it.
                tube('chest','Cuff',p+axis*201,axis,54,87,106,D)
                tube('chest','Inversion',p+axis*232,axis,36,87,95,'Logic')
                tube(key,'Outer sleeve',p+axis*241,axis,87,46,85,S)
                tube(key,'Lip',p+axis*315,axis,22,46,77,W)
                tube(key,'Socket',p+axis*332,axis,14,46,61,D)
                tube(key,'Milled rim',p+axis*344,axis,5,49,57,S)
                pin(key,'Bore',p+axis*262,50,5,axis,K,32)
                for a in (-1,1):
                    screw('chest',p+q@V((a*111,-208,77)),axis,5)
                    screw('chest',(i*636,p.y+a*211,636),i*X,7)
                    box('chest','Fender seam',(i*636,p.y+a*175,636),(3,5,52),D)
                for dz in (-24,24):
                    box('chest','Housing rebate',p+q@V((i*141,173,dz)),(3,29,6),S,.6,q)
            for j in range(4):
                box('Hatch','Vent',(i*229,261+60*j,1390),(3,36,8),D,1)
    else:common()
    if unit=='05':
        for side,i in sides:
            mark(side,i,'chest',241,-65,1045,6)
            for x in (-88,88):
                for z in (807,873):screw('Hatch',(x,-360,z),-Y,4)
            for y in (-272,-236,-200):
                box(side+'Foot','Toe grooves',(i*437,y,75),(3,9,26),S)
            for y in (-132,-110,-88):
                box(side+'UpperLeg','Vent',(i*393,y,785),(3,9,52),D)
            for z in (1002,1122):
                screw('head',(i*76,-588,z),-Y,5)
            for j in range(3):
                pin(side+'Wing'+str(j),'Root journal',(i*377,186+j*105,1108-j*80),31,78,Y,S,32)
                p=V((i*319,186+j*105,1108-j*80))
                pin('chest','Root coupling',p-X*(i*8),33,19,X,D,24)
                for sign in (-1,1):
                    pin('chest','Pivot face',p+sign*Y*35,23,7,Y,S,24)
                    screw('chest',p+sign*Y*39,sign*Y,7)
    if unit=='14':
        for side,i in sides:
            mark(side,i,'Hatch',222,-350,890,14)
            for y in (-405,-295):
                for z in (834,946):screw('Hatch',(i*212,y,z),i*X,4)
            for y in (-323,-296,-269):
                box(side+'Foot','Toe notch',(i*427,y,67),(3,11,27),S)
            for y in (-105,-79,-53):
                box(side+'UpperLeg','Intake',(i*415,y,733),(4,10,73),D)
            for y in (382,417,452):
                box('chest','Spine rebate',(i*218,y,1338),(3,11,66),S)
            screw('head',(i*116,-805,930),-Y,5)
            for j in range(3):
                x=i*(384+j*111)
                p=V((x,134+j*88,988-j*104))
                key=side+('UpperArm','LowerArm','Hand')[j]
                tube(key,'Bearing rim',p+i*X*52,i*X,5,38,48,W)
    return palette
