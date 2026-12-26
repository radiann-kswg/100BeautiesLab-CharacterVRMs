from source import *
D,S='Frame','Steel'
def primitives(add):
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
    return box,pin,tube,screw,turned
