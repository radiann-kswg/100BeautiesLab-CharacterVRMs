"""Second fit. Units in mm. Alter castings in the workshop only, never in motion."""
from pathlib import Path
import sys,bpy,bmesh,numpy as np,math
from mathutils import Matrix,Vector
here=Path(__file__).resolve().parent
# Keep the shared batch interface of Normal-7/build.py.
_work,out,*numbers=sys.argv[sys.argv.index('--')+1:]
out=Path(out)
if not hasattr(bpy.types.Armature,'vrm_addon_extension'):
    assert bpy.ops.preferences.addon_enable(module='bl_ext.blender_org.vrm')=={'FINISHED'}
bpy.context.preferences.filepaths.save_version=0
def motion(b):
    p=rig.pose.bones[b]
    return p.matrix@p.bone.matrix_local.inverted()
def bind(label,pts,faces,group,mat):
    i=np.array(motion(group).inverted())
    pts=(np.asarray(pts)*.001)@i[:3,:3].T+i[:3,3]
    me=bpy.data.meshes.new(label)
    me.from_pydata(pts.tolist(),[],faces);me.update()
    me.materials.append(bpy.data.materials[mat])
    ob=bpy.data.objects.new(label,me);s.collection.objects.link(ob)
    ob.vertex_groups.new(name=group).add(list(range(len(pts))),1,'REPLACE')
    ob.modifiers.new('Rigid','ARMATURE').object=rig
    return ob
def solid(label,bm,centre,mat,group=None,angle=0):
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.verts.index_update()
    r=Matrix.Rotation(math.radians(angle),3,'Y')
    pts=[(r@v.co+Vector(centre))[:] for v in bm.verts]
    faces=[[v.index for v in f.verts] for f in bm.faces]
    assert all(e.is_manifold for e in bm.edges),label
    bm.free()
    return bind(n+' '+label,pts,faces,group or panel,mat)
def box(label,x,y,z,w,d,h,mat,bevel=1.5,group=None,angle=0):
    bm=bmesh.new()
    bmesh.ops.create_cube(bm,size=1)
    bmesh.ops.scale(bm,vec=(w,d,h),verts=list(bm.verts))
    if bevel:bmesh.ops.bevel(bm,geom=list(bm.edges),offset=min(bevel,min(w,d,h)*.35),segments=2,affect='EDGES')
    return solid(label,bm,(x,y,z),mat,group,angle)
def track(b,prop,ix):
    path='pose.bones["'+b+'"].'+prop
    return curves.find(path,index=ix) or curves.new(path,index=ix,group_name=b)
def key(c,vs):
    assert not len(c.keyframe_points)
    c.keyframe_points.add(205)
    c.keyframe_points.foreach_set('co',np.column_stack((np.arange(1,206),vs)).ravel())
    c.keyframe_points.foreach_set('interpolation',[1]*205);c.update()
def ramp(start,end):
    u=np.clip((frames-start)/(end-start),0.,1.)
    return u*u*(3-2*u)

frames=np.minimum(np.arange(1,206),np.arange(205,0,-1))
# F1 cassette extension and rise. All instruments stay with their common rail.
seat={'82':(47,38),'89':(36,31),'93':(34,37),'124':(28.4,6),
      '189':(34,31),'225':(55.5,42),'280':(55.5,42)}

def cut_corners(o,offset):
    # Plane each outer corner against the actual folded radius. Close each cut.
    bm=bmesh.new();bm.from_mesh(o.data)
    center=Vector((0,0,.1747))-Vector(offset)*.001
    m=motion(panel)
    bm.transform(m)
    for _ in range(16):
        v=max(bm.verts,key=lambda v:(v.co-center).length)
        if (v.co-center).length<=.17455:break
        N=(v.co-center).normalized()
        cut=bmesh.ops.bisect_plane(bm,geom=list(bm.faces)+list(bm.edges)+list(bm.verts),
                   plane_co=center+N*.1738,plane_no=N,dist=1e-8,clear_outer=True)
        edges=[e for e in cut['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
        assert edges,o.name
        bmesh.ops.holes_fill(bm,edges=edges,sides=0)
    assert all(e.is_manifold for e in bm.edges),o.name
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.transform(m.inverted());bm.to_mesh(o.data);bm.free()
    o.data.update()

def shift(group,delta):
    # Basis offsets for a constant world axis. No double translation of descendants.
    p=rig.pose.bones[group]
    assert p.parent and not p.bone.use_connect, group
    delta=np.array(delta)*.001
    local=np.empty((205,3))
    rest=p.parent.bone.matrix_local.inverted()@p.bone.matrix_local
    if group.startswith('Guide') and n=='189' and group!=panel:
        # All register parent axes are stationary in orientation over the offset range.
        times=[0,16,31,32,33,34,172,173,174,188,204]
        for j in times:
            s.frame_set(j+1)
            basis=(p.parent.matrix@rest).to_3x3().inverted()
            if j==0:b0=basis
            if np.max(abs(np.array(basis)-np.array(b0)))>1e-6:break
        else:
            local=delta@np.array(b0).T
            times=[]
    else:times=[0]
    for j in (range(205) if times else []):
        s.frame_set(j+1)
        local[j]=(p.parent.matrix@rest).to_3x3().inverted()@Vector(delta[j])
    for j in range(3):
        c=track(group,'location',j)
        if not len(c.keyframe_points):key(c,local[:,j])
        else:
            assert len(c.keyframe_points)==205,group
            for pt,x in zip(c.keyframe_points,local[:,j]):pt.co.y+=x
            c.update()

def slides():
    # Machine the sockets in the backplate before animating the complete cassette.
    # 124 carries the readout on a pair of uprights, above the upper guide.
    beds={'124':{'352':(32,0),'528':(32,-60)},'82':{'352':(5,12)},
          '225':{'352':(5,0)},'280':{'360':(50,22)}}
    mat=s.objects[n+' Display housing'].active_material.name
    if n=='124':
        for sign in (-1,1):
            box('Dial bridge',sign*32,-125.86,522.6,7,1.9,15.8,mat,.42)
    for o in s.objects:
        if not o.name.startswith('Rail display rod '):continue
        level=o.name.split()[3]
        if level not in beds.get(n,{}):continue
        rx,dz=beds[n][level]
        m=motion(panel);axis=m.to_3x3().inverted()
        x=float(np.mean([(m@v.co).x for v in o.data.vertices]))*1000
        shift=axis@Vector((math.copysign(rx,x)-x,0,dz))*.001
        o.data.transform(Matrix.Translation(shift))

def collars():
    # Aperture of the moving lower helmet over the coaxial neck bearing.
    o=s.objects['Armour helmet G001']
    bpy.ops.mesh.primitive_cylinder_add(vertices=64,radius=.034,depth=.20,location=(0,.005,.61))
    cutter=bpy.context.object
    mod=o.modifiers.new('Collar relief','BOOLEAN')
    o.modifiers.move(len(o.modifiers)-1,0)
    mod.operation='DIFFERENCE';mod.solver='EXACT';mod.object=cutter
    bpy.context.view_layer.objects.active=o
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter,do_unlink=True)
    assert len(o.data.vertices)>120
    o.vertex_groups[0].add(list(range(len(o.data.vertices))),1,'REPLACE')

def pipe():
    # Sweep the carry tube around the right edge, joining the two existing sockets.
    old=s.objects['82 Right carry'];mat=old.active_material.name
    bpy.data.objects.remove(old,do_unlink=True)
    raw=[(-79.7,-109,343.8),(-89,-109,343.8),(-96,-105,343.8),(-102,-99,343.8),
         (-102,-99,414.7),(-96,-105,414.7),(-89,-109,414.7),(-79.7,-109,414.7)]
    raw=list(map(Vector,raw))
    pts=[raw[0]]
    for a,b,c in zip(raw,raw[1:],raw[2:]):
        p=b+(a-b).normalized()*4;q=b+(c-b).normalized()*4
        for u in np.linspace(0.,1.,6).tolist():pts.append(p*(1-u)**2+2*u*(1-u)*b+q*u*u)
    pts.append(raw[-1])
    bm=bmesh.new();rings=[];X=Vector((0,0,1))
    for i,p in enumerate(pts):
        T=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        Y=T.cross(X).normalized();X=Y.cross(T).normalized()
        rings.append([bm.verts.new(p+2.65*(math.cos(t)*X+math.sin(t)*Y)) for t in np.arange(16)*math.pi/8])
    for a,b in zip(rings,rings[1:]):
        for i in range(16):bm.faces.new([a[i-1],a[i],b[i],b[i-1]])
    bm.faces.new(rings[0]);bm.faces.new(rings[-1])
    solid('Right carry tube',bm,(0,0,0),mat)

def orient():
    # One near-zero, reversed closed island in the pelvis. Leave open trim alone.
    o=s.objects['Armour pelvis plate G052']
    bm=bmesh.new();bm.from_mesh(o.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
    left=set(bm.faces)
    while left:
        island=[left.pop()]
        for f in island:
            for e in f.edges:
                for g in e.link_faces:
                    if g in left:left.remove(g);island.append(g)
        if not all(e.is_manifold for f in island for e in f.edges):continue
        ctr=island[0].verts[0].co
        vol=0
        for f in island:
            v=[x.co-ctr for x in f.verts]
            vol+=sum(v[0].dot(v[j].cross(v[j+1])) for j in range(1,len(v)-1))
        if vol<0:
            print('REVERSE',len(island),vol)
            bmesh.ops.reverse_faces(bm,faces=island)
    bm.to_mesh(o.data);bm.free();o.data.update()
    o.vertex_groups[0].add(list(range(len(o.data.vertices))),1,'REPLACE')

for n in numbers:
    tag='7274IS'+n;folder=out/tag
    assert not folder.exists(),folder
    src=here.parent/'Normal-7'/'Models'/tag/(tag+'-jointed.blend')
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.frame_set(88)
    rig,=[o for o in s.objects if o.type=='ARMATURE']
    meta=rig.data.vrm_addon_extension.vrm1.meta
    meta.vrm_name=tag+' / WIP17-B';meta.version='WIP17-B'
    curves=rig.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
    def bone(k):return s.objects[k].vertex_groups[0].name
    panel=bone(n+' Display housing')
    if n=='124':collars()
    if n=='280':orient()
    if n=='82':pipe()
    slides()
    if n=='189':
        # Stagger only the two register carriers on each shank, with the gate on its parent.
        for leg in ['LF','LH','RF','RH']:
            banks={bone('V2_'+leg+' '+k) for k in ['window','cell0','cell1','D0','D1','Q0','Q1']}
            sep=8*(1-ramp(32,35))*(-1 if leg.endswith('F') else 1)
            for group in sorted(banks):
                if not any(p.name in banks for p in rig.pose.bones[group].parent_recursive):
                    shift(group,sep[:,None]*[0,1,0])
    s.frame_set(1)
    dy,dz=seat[n]
    if n in ('124','189','89'):
        for k in ('Control bed','Display housing'):cut_corners(s.objects[n+' '+k],(0,-dy,dz))
    fwd=np.full(205,dy)
    lift=np.full(205,dz)
    if n in ('89','189'):
        stroke=1-ramp(16,25)
    elif n=='124':
        stroke=1-ramp(59,69)
    else:
        stroke=1-ramp(57,69) if n=='82' else 1-ramp(50,67)
        lift=lift*(1-ramp(15,34))
        fwd=fwd+({'82':54,'93':26,'225':42,'280':40}[n])*(ramp(4,22) if n=='280' else ramp(9,29))
    shift(panel,np.c_[np.zeros(205),-fwd*stroke,lift*stroke])
    s.frame_set(88);bpy.context.view_layer.update()
    folder.mkdir(parents=True)
    print('FIT',tag,len(rig.pose.bones),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str((folder/(tag+'-jointed.blend')).resolve()),compress=True)
