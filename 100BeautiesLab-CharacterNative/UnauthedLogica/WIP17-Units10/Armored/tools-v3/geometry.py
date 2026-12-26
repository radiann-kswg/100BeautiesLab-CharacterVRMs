"""Fit the signed-off blockout and the carved proof panels to the rigid carriers."""
from source import *
A,D,S,B,W,K,T='Armor','Frame','Steel','Input','Plate','Rubber','Output'
def assemble(add):
    shift=V(({'00':-5340,'07':-2670,'11':0}[unit],0,0))
    palette={'Oxide':(.027,.032,.039,.2,.53),'Milled':(.335,.305,.265,.58,.35)}
    with bpy.data.libraries.load(str(study),link=False) as (a,b):b.collections=[unit]
    original=list(b.collections[0].objects)
    assert len(original)=={'00':614,'07':341,'11':438}[unit]
    for ob in original:
        bpy.context.scene.collection.objects.link(ob)
        for mat in ob.data.materials:
            bs=mat.node_tree.nodes.get('Principled BSDF').inputs
            palette[mat.name.split('.')[0]]=(*mat.diffuse_color[:3],bs['Metallic'].default_value,bs['Roughness'].default_value)
    cutters=[]
    if unit=='07':
        # The six original through rails slide inside the bored cradle and collars.
        for group in (60,188):
            for j in range(3):
                offset=group+20*j
                x=original[offset].location.x
                for idxs,radius in [((0,5,6,7),78.6),((2,3,4),85.6)]:
                    bpy.ops.mesh.primitive_cylinder_add(vertices=36,radius=radius,depth=1100,
                        location=(x,0,1172),rotation=(pi/2,0,0))
                    cutter=bpy.context.object
                    cutters.append(cutter)
                    for k in idxs:
                        mod=original[offset+k].modifiers.new('Slide clearance','BOOLEAN')
                        mod.operation='DIFFERENCE'
                        mod.solver='EXACT'
                        mod.object=cutter
                bpy.ops.mesh.primitive_cube_add(size=1,location=(x,-353,1260))
                slot=bpy.context.object
                slot.scale=(50,60,64)
                cutters.append(slot)
                for k in (2,3):
                    mod=original[offset+k].modifiers.new('Rib clearance','BOOLEAN')
                    mod.operation='DIFFERENCE'
                    mod.solver='EXACT'
                    mod.object=slot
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
    def tube(key,label,a,axis,depth,inner,outer,mat):
        turned(key,label,a,[(0,inner),(0,outer-1),(1,outer),(depth-1,outer),(depth,outer-1),(depth,inner)],axis,mat,24,True)

    def mark(side,i,key,x,y,z,depth,origin=O,q=Q()):
        spec=json.loads((scratch/'plates.json').read_text())
        scale=spec['scale']
        tris,gap=spec[side]
        name='Armor | '+('АМ-ЛГ 7274ИС'+unit if i>0 else '72-74 '+unit)
        def pos(u,d,h):return tuple(origin+q@V((i*(x-d),y+i*u*scale,z+h*scale)))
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
        bm=bmesh.new()
        bm.from_mesh(m)
        for pt,p in zip(bm.verts,v):pt.co=p
        bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.002)
        bmesh.ops.dissolve_degenerate(bm,edges=list(bm.edges),dist=.001)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(m)
        bm.free()
        v=np.asarray([p.co for p in m.vertices])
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

    # Below the ball, but above the lower sill. Each rail keeps 89 mm overlap.
    box('Tray','Bed',(0,0,cz-178.25),(246,348,3.5),W,.8)
    for side,i in sides:
        box('chest','Guide seat',(i*142,0,cz-179.9),(26,358,7),D,.8)
        box('CoreGuide','Runner',(i*141,0,cz-172),(24,354,6),S,1)
        box('Tray','Runner lip',(i*141,0,cz-165),(22,354,5),D,.7)
        box('Tray','Return',(i*122,0,cz-170),(10,348,18),W,1)
        for j in (-1,1):
            # Keep the visible hinge leaves, seat the spindle behind them.
            box('chest','Hinge seat',(i*219,202,cz+j*114),(22,17,51),S,2)
            pin(side+'Hatch','Hinge journal',(i*200,225,cz+j*132),7,94,Z,S)
            box('chest','Pivot block',(i*200,214,cz+j*187),(22,42,14),D,2)
        if unit=='07':mark(side,i,'chest',649,0,897,4)
        if unit=='11':mark(side,i,'chest',208,-429,879,4)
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
        if idx<43:
            if part=='Door jamb':v[:,1]=190.5+(v[:,1]-190.5)*.29
            elif part=='Hinge seat':skip=True
            elif idx in (3,6) or idx>=7:key=side+'Hatch'
            if unit=='07' and part=='Door hinge':
                v[:,:2]=mid[:2]+(v[:,:2]-mid[:2])*(12/14)
        elif unit=='00':
            if 46<=idx<80:key='head'
            if 80<=idx<580:
                j,r=divmod(idx-80,125)
                p,q=station(j)
                if r<74:
                    chain=['UpperArm','LowerArm','Hand'] if j%2==0 else ['UpperLeg','LowerLeg','Foot']
                    key=side+chain[0 if r<16 or 57<=r<64 else 1 if r<31 or r>=64 else 2]
                elif part=='Swivel':
                    skip=True
                    pin('chest','Lower hub',p-42*Z,128,74,Z,D,36,3)
                    pin('Aim'+str(j),'Upper hub',p+63*Z,128,47,Z,D,36,3)
                elif part in ('Inverter','Contact'):key='Ring'+str(j)
                else:
                    key='Aim'+str(j)
                    if r==75 and j%2==0:
                        mark(side,i,key,203,-72,197,4,p,q)
                    if part=='Collector':
                        clipped(key,label,v,m,mat,Z,p+39*Z)
                        skip=True
                    if part in ('Coupler','Seat','Pair','Ferrule','Bore','Lip'):
                        k=int((V(mid)-p).dot(q@X)>0)
                        root=p+q@V(((2*k-1)*84,0,185))
                        if part in ('Coupler','Seat'):
                            skip=True
                            y0,depth,radius=(234.5,53,78) if part=='Coupler' else (273.5,13,79)
                            tube(key,part,root-q@Y*y0,q@(-Y),depth,68,radius,mat)
                        else:
                            key='Recoil'+str(j)+str(k)
                            if part=='Pair':
                                clipped(key,label,v,m,mat,q@(-Y),root-q@Y*269)
                                skip=True
        elif unit=='07':
            if idx>=305:key='head'
            elif 45<=idx<=57 or 173<=idx<=185:key=side+'Foot'
            elif idx in (58,59,186,187):key=side+'LowerLeg'
            elif part=='Support':key=side+'UpperLeg'
            elif 60<=idx<120 or 188<=idx<248:
                j,r=divmod(idx-(60 if idx<120 else 188),20)
                key=side+['UpperArm','LowerArm','Hand'][j]
                if r==1 or r>=8:key='Recoil'+str(round((655-x)/262))
        elif unit=='11':
            if 384<=idx<418:key='head'
            if 45<=idx<384:
                j,r=divmod(idx-45,113)
                q=rot(Z,120*j)
                if r<68:
                    key=['left','Rear','right'][j]+['Upper','Lower','Foot'][0 if r<15 else 1 if r<30 or r>=56 else 2]
                    if j!=1 and not key.endswith('Foot'):key+='Leg'
                elif r==70:
                    # Keep the rotor rim below the rotating front plate.
                    skip=True
                    origin=q@V((0,-490,896))
                    axis=q@(-Y)
                    profile=[(-1.5,103),(-1.5,150),(1.5,153),(94.5,153),(97.5,150),
                             (97.5,148),(70,148),(70,103)]
                    turned(['chest','leftHand','rightHand'][j],'Rotor case',origin,profile,axis,D,36,True)
                    pin('Bundle'+str(j),'Sliding spindle',origin+axis*60,100,64,axis,D,36,2)
                elif 71<=r<=91:
                    if part in ('Triple','Sleeve','Seal','Ferrule','Bore','Lip'):key='Bundle'+str(j)
                elif 96<=r<=100:key='Bundle'+str(j)
                if r>=68 and key=='chest' and j:
                    key=('left' if j==1 else 'right')+('UpperArm' if r==68 else 'LowerArm')
                    # Relieve only the inboard corners swept by the leaves and louvers.
                    if idx in (227,263,264,340,372,373):
                        clipped(key,label,v,m,mat,i*X,(245*i,0,0))
                        skip=True
        if part=='Tread':v[abs(v[:,2])<.001,2]=0
        if not skip:raw(key,label,v,m,mat)
        ev.to_mesh_clear()
    for ob in original+cutters:bpy.data.objects.remove(ob,do_unlink=True)
    return palette
