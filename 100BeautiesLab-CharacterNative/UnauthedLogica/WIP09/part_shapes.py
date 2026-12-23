"""Closed mesh helpers. Executed with build_series globals in Blender."""
from math import sin,cos,pi,sqrt
extra_binds={}
mats={m.name:m for m in bpy.data.materials}
def paint(n,key):
    parts[n].data.materials[0]=mats[key]

def insert(n,obj,key,track,assembly):
    obj.name=n
    obj.data.name=n
    obj.data.materials.clear()
    obj.data.materials.append(mats[key])
    obj["Assembly"]=assembly
    obj["Material"]=key
    parts[n]=obj
    for pose in poses.values():
        pose[n]=pose[track].copy()

def finish(key,col,metal=.08):
    m=mats.get(key)
    if not m:
        m=bpy.data.materials.new(key)
        m.use_nodes=True
        mats[key]=m
    m.diffuse_color=tuple(col)+(1,)
    m.metallic=metal
    m.roughness=.46
    bsdf=m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value=m.diffuse_color
    bsdf.inputs["Roughness"].default_value=.46
    bsdf.inputs["Metallic"].default_value=metal

def drop(n):
    bpy.data.objects.remove(parts.pop(n), do_unlink=True)
    for pose in poses.values():
        del pose[n]

def shell(n, key, vertices, faces, track=None, bevel=0, facet=False):
    bm=bmesh.new()
    pts=[bm.verts.new(mm(*v)) for v in vertices]
    for face in faces:
        bm.faces.new([pts[i] for i in face])
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel*.001, segments=2,
                        affect='EDGES', clamp_overlap=True)
    # Split non-planar facets explicitly for consistent normals in GLB and VRM.
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method="BEAUTY",ngon_method="BEAUTY")
    if n not in parts:
        data=bpy.data.meshes.new(n)
        obj=bpy.data.objects.new(n,data)
        scene.collection.objects.link(obj)
        insert(n,obj,key,track,parts[track].get('Assembly',track) if track in parts else track)
        extra_binds[n]=track
    else:
        data=parts[n].data
        data.clear_geometry()
        paint(n,key)
    bm.to_mesh(data)
    bm.free()
    data.update()
    parts[n]['Material']=key
    parts[n]['Faceted']=facet

def join_rings(n,key,rings,track=None,bevel=0,facet=False):
    m=len(rings[0])
    pts=[p for row in rings for p in row]
    faces=[list(range(m))[::-1],list(range(len(pts)-m,len(pts)))]
    for j in range(len(rings)-1):
        for k in range(m):
            a=j*m+k
            b=j*m+(k+1)%m
            faces.append((a,b,b+m,a+m))
    shell(n,key,pts,faces,track,bevel,facet)

def profile(n,key,rows,track=None,steps=16,power=1,bevel=0,facet=False):
    def sp(t):
        return math.copysign(abs(t)**power,t)
    angles=[(i+.5)*2*pi/steps for i in range(steps)]
    norm=sp(cos(pi/steps))
    rings=[[(x+w*sp(cos(a))/norm,y+d*sp(sin(a))/norm,z) for a in angles]
           for z,x,y,w,d in rows]
    join_rings(n,key,rings,track,bevel,facet)

def prism(n,key,path,y0,y1,track=None,bevel=0):
    join_rings(n,key,[[(x,y,z) for x,z in path] for y in (y0,y1)],track,bevel,True)

def box(n,key,x,y,z,w,d,h,track=None,r=0):
    prism(n,key,[(x-w/2,z-h/2),(x+w/2,z-h/2),(x+w/2,z+h/2),(x-w/2,z+h/2)],
          y-d/2,y+d/2,track,r)

def rod(n,key,a,b,r,track,steps=12,r2=None):
    axis=(Vector(b)-Vector(a)).normalized()
    u=axis.orthogonal().normalized()
    v=axis.cross(u)
    rings=[[Vector(pt)+rad*(cos(i*2*pi/steps)*u+sin(i*2*pi/steps)*v)
            for i in range(steps)] for pt,rad in ((a,r),(b,r2 or r))]
    join_rings(n,key,rings,track)

def face_ring(n,key,x,y,z,outer,inner,depth,track):
    pts=[]
    for i in range(48):
        a=i*2*pi/48
        for rad,yy in [(inner,y),(outer,y),(outer,y-depth),(inner,y-depth)]:
            pts.append((x+rad*cos(a),yy,z+rad*sin(a)))
    faces=[]
    for i in range(48):
        for j in range(4):
            a=4*i+j
            b=4*i+(j+1)%4
            faces.append((a,b,(b+4)%192,(a+4)%192))
    shell(n,key,pts,faces,track)
