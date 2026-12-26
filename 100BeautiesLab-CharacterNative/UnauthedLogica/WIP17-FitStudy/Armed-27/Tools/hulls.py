"""Fit the signed-off blockout and the carved proof panels to the rigid carriers."""
from source import *
A,D,S,B,W,K,T='Armor','Frame','Steel','Input','Plate','Rubber','Output'
def assemble(add):
    shift=V((offset,0,0))
    palette={'Oxide':(.027,.032,.039,.2,.53),'Milled':(.335,.305,.265,.58,.35)}
    with bpy.data.libraries.load(str(study),link=False) as (a,b):b.collections=[unit]
    original=list(b.collections[0].objects)
    for ob in original:
        bpy.context.scene.collection.objects.link(ob)
        for mat in ob.data.materials:
            bs=mat.node_tree.nodes.get('Principled BSDF').inputs
            palette[mat.name.split('.')[0]]=(*mat.diffuse_color[:3],bs['Metallic'].default_value,bs['Roughness'].default_value)
    for k in lamp_keys():palette[k]=(.018,.026,.038,.1,.45)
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

    if unit=='06':
        box('Tray','Bed',(0,0,cz-178.25),(328,300,3.5),W,.8)
    else:
        box('Tray','Bed',(0,0,cz-178.25),(248,346,3.5),W,.8)
    for side,i in sides:
        if unit=='06':continue
        box('chest','Guide seat',(i*142,0,cz-180),(26,358,7),D,.8)
        box('Slide','Runner',(i*141,0,cz-172),(24,354,6),S,1)
        box('Tray','Runner lip',(i*141,0,cz-165),(31,354,5),D,.7)
        box('Tray','Return',(i*122,0,cz-170),(10,346,18),W,1)
        if series==4:continue
        for j in (-1,1):
            p=hinge(i)+Z*(104*j)
            pin('chest','Hinge pin',p,5,72,Z,S,28)
            for k,key in [(1,'chest'),(-1,side+'Door')]:
                q=p+Z*(16*k)
                if k==1:pin(key,'Fixed knuckle',q,11,26,Z,W,28)
                else:tube(key,'Hinge eye',q-Z*13,Z,26,6,11,W)
                box(key,'Knuckle link',q+V((i*k*15,-6,0)),(16,16,24),W,2)

    from hardware import fit
    fit(add,palette,original,shift,dg,box,pin,tube,piece)
    for ob in original:bpy.data.objects.remove(ob,do_unlink=True)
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
