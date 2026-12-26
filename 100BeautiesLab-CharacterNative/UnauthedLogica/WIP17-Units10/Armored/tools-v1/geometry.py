"""Fit the signed-off blockout and the carved proof panels to the rigid carriers."""
from source import *
A,D,S,B,W,K,T='Armor','Frame','Steel','Input','Plate','Rubber','Output'
def assemble(add):
    shift=V(({'82':-4400,'89':-2200,'189':0}[unit],0,0))
    palette={'Oxide':(.027,.032,.039,.2,.53),'Milled':(.335,.305,.265,.58,.35)}
    with bpy.data.libraries.load(str(study),link=False) as (a,b):b.collections=[unit]
    original=list(b.collections[0].objects)
    assert len(original)=={'82':314,'89':451,'189':837}[unit]
    for ob in original:
        bpy.context.scene.collection.objects.link(ob)
        for mat in ob.data.materials:
            bs=mat.node_tree.nodes.get('Principled BSDF').inputs
            palette[mat.name.split('.')[0]]=(*mat.diffuse_color[:3],bs['Metallic'].default_value,bs['Roughness'].default_value)
    if unit!='82':
        # Make blind seats for the port bodies, leaving 1 mm to the housing at full recoil.
        bm=bmesh.new()
        for xx in (-210,-70,70,210):
            for zz in (750,890,1030,1170):
                bmesh.ops.create_cone(bm,cap_ends=True,segments=40,radius1=58.5,radius2=58.5,depth=30,
                    matrix=M.Translation(shift+V((xx,-398,zz)))@M.Rotation(pi/2,4,'X'))
        me=bpy.data.meshes.new('Bores')
        bm.to_mesh(me);bm.free()
        cutter=bpy.data.objects.new('Bores',me)
        bpy.context.scene.collection.objects.link(cutter)
        matrix=next(o for o in original if o.name==unit+' Matrix')
        mod=matrix.modifiers.new('Slides','BOOLEAN')
        mod.operation='DIFFERENCE';mod.object=cutter;mod.solver='EXACT'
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

    stamps=json.loads((scratch/'plates.json').read_text())
    def stamp(key,side,i,v,m):
        name='Armor | '+('АМ-ЛГ 7274ИС'+unit if i>0 else '72-74 '+unit)
        part,axis,u,p=field(i)
        face=max(m.polygons,key=lambda f:f.area if f.normal.dot(axis)>.999 else 0)
        m.calc_loop_triangles()
        add(key,A if unit=='82' else W,name,v,[t.vertices[:] for t in m.loop_triangles if t.polygon_index!=face.index])
        for idx,mat in enumerate([A if unit=='82' else W,'Oxide','Milled',B]):
            pts=[tuple(p+u*x+Z*h-axis*d) for kind,tri in stamps[side][0] if kind==idx for x,d,h in tri]
            if pts:add(key,mat,name,pts,np.arange(len(pts)).reshape(-1,3))
    def trim(key,label,v,m,mat,normal,point):
        bm=bmesh.new()
        bm.from_mesh(m)
        for pt,p in zip(bm.verts,v):pt.co=p
        bmesh.ops.bisect_plane(bm,geom=[*bm.verts,*bm.edges,*bm.faces],plane_co=point,plane_no=normal,clear_inner=True,dist=.0001)
        edges=[e for e in bm.edges if e.is_boundary]
        if edges:bmesh.ops.holes_fill(bm,edges=edges)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        bm.verts.index_update()
        add(key,mat,label,[tuple(p.co) for p in bm.verts],[[p.index for p in face.verts] for face in bm.faces])
        bm.free()
    box('Tray','Bed',(0,0,cz-178.25),(248,346,3.5),W,.8)
    for side,i in sides:
        box('chest','Guide seat',(i*142,0,cz-180),(26,358,7),D,.8)
        box('Slide','Runner',(i*141,0,cz-172),(24,354,6),S,1)
        box('Tray','Runner lip',(i*141,0,cz-165),(31,354,5),D,.7)
        box('Tray','Return',(i*122,0,cz-170),(10,346,18),W,1)
        for j in (-1,1):
            p=hinge(i)+Z*(104*j)
            pin('chest','Hinge pin',p,5,72,Z,S,28)
            for k,key in [(1,'chest'),(-1,side+'Door')]:
                q=p+Z*(16*k)
                if k==1:pin(key,'Fixed knuckle',q,11,26,Z,W,28)
                else:tube(key,'Hinge eye',q-Z*13,Z,26,6,11,W)
                box(key,'Knuckle link',q+V((i*k*15,-6,0)),(16,16,24),W,2)
    if unit=='82':
        tube('Carry','Carry joint',(-701,-426,704),Z,44,16,21,S)
        for z in (677,869):
            tube('rightHand','Stage sleeve',(-501,-537.5,z),Y,133,92,96,W)
            tube('rightHand','Lock ring',(-501,-559.5,z),Y,27,92,94,S)
    palette['Signal']=(.85,.43,.067,0,.37)
    for idx,ob in enumerate(original):
        label=ob.name.split(' ',1)[1];part=label.split('.')[0]
        ev=ob.evaluated_get(dg)
        m=ev.to_mesh()
        v=np.array([(ev.matrix_world@p.co)-shift for p in m.vertices])
        if unit=='189':v[abs(v[:,2])<.0001,2]=0.0
        mid=(v.min(0)+v.max(0))*.5
        x,y,z=mid
        i=1 if x>0 else -1
        side='left' if i>0 else 'right'
        key='chest'
        mat=m.materials[0].name.split('.')[0]
        skip=False
        if idx<49:
            if part in ('Knuckle','Hinge pin'):skip=True
            elif part=='Hinge bracket':
                v[:,1]=211+(v[:,1]-211)*1.16
            elif idx in (2,5) or idx>=7:
                key=side+'Door'
                if part=='Toggle':v[:,0]=x+(v[:,0]-x)*.98
        elif part==field(i)[0]:
            stamp(side+'Shoulder' if unit=='82' else 'chest',side,i,v,m);skip=True
        elif part in ('Lens','Aux lamp','Cranium','Roof','Horn','Temple','Visor frame','Dark band','Cheek guard','Split mask','Horn insert','Aux bezel','Rear seam','Roof joint','Chin joint','Ear groove') and z>1235:
            key='head'
            if mat=='Heat':mat='Signal'
        elif unit=='82':
            if part=='Stage':
                trim('Low' if z<770 else 'High',label+' slide',v,m,mat,-Y,(0,-547,0))
                trim('rightHand',label+' seat',v,m,mat,Y,(0,-502,0))
                skip=True
            elif part in ('Stage sleeve','Lock ring'):skip=True
            elif part in ('Muzzle','Contact','Breech','Bore liner','Well'):key='Low' if z<770 else 'High'
            elif part=='Elbow spar':
                trim('leftLowerArm',label,v,m,mat,-Y,(0,-173,0))
                skip=True
            elif part in ('Blade heel','Blade spine','Forearm edge','Heater','Channel') or (part=='Terminal' and i>0) or (part=='Cooling slot' and x>400 and y<-360):key='leftHand'
            elif part=='Neck':key='neck'
            elif part=='Shoulder':key=side+'Shoulder'
            elif abs(x)>335:
                key=side+('LowerArm' if i<0 and part in ('Elbow bridge','Forearm breech') else 'Hand' if y<-160 else 'UpperArm')
            elif z<751:
                key=side+('Foot' if z<160 else 'LowerLeg' if z<530 else 'UpperLeg')
            if part=='Input':mat='Signal'
        else:
            if part in ('Muzzle','Breech','Well','Bore liner') or (part=='Contact' and z>650):
                j=round((1170-z)/140);k=round((x+210)/140)
                key='Port%02d'%(j*4+k) if unit=='89' else 'Row'+str(j)
            elif unit=='189' and part=='Shutter shaft':
                for d in (-1,1):pin('chest','Shutter shaft',(d*305,y,z),12,43,X,S,28)
                skip=True
            elif unit=='189' and (part in ('Shutter','Insulated edge','Gate contact') or (part in ('Socket','Hex') and abs(x)<270 and y<-460)):
                key='Gate'+str(round((1170-z)/140))
            elif z<723 and abs(x)>90:
                key=side+(('Hand' if y<0 else 'Foot') if z<215 else ('LowerArm' if y<0 else 'LowerLeg') if z<440 else ('UpperArm' if y<0 else 'UpperLeg'))
        if not skip:
            m.calc_loop_triangles()
            add(key,mat,'Armor '+label,v,np.array([t.vertices[:] for t in m.loop_triangles]))
        ev.to_mesh_clear()
    for ob in original:bpy.data.objects.remove(ob,do_unlink=True)
    if unit!='82':bpy.data.objects.remove(cutter,do_unlink=True)
    return palette

def support(data,add):
    # Find first contact on the final F1 triangles, keeping a 0.04 mm numerical gap.
    def tree(t):
        flat=np.vstack(t).reshape(-1,3)
        return BVHTree.FromPolygons(flat.tolist(),np.arange(len(flat)).reshape(-1,3).tolist(),all_triangles=True)
    body=tree([v[f] for (key,_,_),items in data.items() if key=='Core' for _,v,f in items])
    seats=[]
    for j,(x,y) in enumerate([(-75,-45),(75,-45),(0,83)]):
        def pad(h):
            n=16
            v=np.array([(x+12*cos(k*pi/8),y+12*sin(k*pi/8),cz+z) for z in (-177,h) for k in range(n)])
            f=[]
            for k in range(n):
                l=(k+1)%n
                f.extend([(k,l,l+n),(k,l+n,k+n)])
                if 0<k<n-1:f.extend([(0,l,k),(n,k+n,l+n)])
            return v,np.array(f)
        def touches(h):
            v,f=pad(h)
            return bool(body.overlap(tree([v[f]])))
        lo,hi=-175.,-65.
        assert touches(hi) and not touches(lo)
        for _ in range(18):
            m=(lo+hi)/2
            if touches(m):hi=m
            else:lo=m
        add('Tray',D,'Pad '+str(j),*pad(lo-.04))
        seats.append([x,y,lo-.04,hi-lo+.04])
    bpy.context.scene['support_mm']=json.dumps(seats)
