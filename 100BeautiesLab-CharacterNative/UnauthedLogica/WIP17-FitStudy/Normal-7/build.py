"""WIP17 seven normal mechanisms. Fit parts once in the workshop, rigid keys only."""
from pathlib import Path
import sys,bpy,bmesh,numpy as np,math,json
from mathutils import Matrix,Vector
here=Path(__file__).resolve().parent
U=here.parents[1]
J=U/'WIP09-Blender-Shared/JointLedger/series'
cache,out,*numbers=sys.argv[sys.argv.index('--')+1:]
cache=Path(cache);out=Path(out)
fits={'82':('07',620/770),'89':('112',600/620),'93':('11',610/730),'124':('14',1.0),
      '189':('273',600/630),'225':('30',620/760),'280':('27',604/744)}
spaces=json.loads((here.parent/'host-space.json').read_text())['units']
if not hasattr(bpy.types.Armature,'vrm_addon_extension'):
    assert bpy.ops.preferences.addon_enable(module='bl_ext.blender_org.vrm')=={'FINISHED'}
bpy.context.preferences.filepaths.save_version=0
def visible(o):return o.type=='MESH' and not o.hide_render and not o.hide_viewport and len(o.data.polygons)
def extent(o):
    v=np.array([x.co[:] for x in o.data.vertices])
    m=np.array(motion(o.vertex_groups[0].name))
    p=(v@m[:3,:3].T+m[:3,3])*1000
    return p.min(0),p.max(0)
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
def disc(label,x,y,z,r,d,mat,group=None,vertical=False):
    bm=bmesh.new()
    bmesh.ops.create_cone(bm,segments=32,radius1=r,radius2=r,depth=d,cap_ends=True)
    if not vertical:bmesh.ops.rotate(bm,verts=list(bm.verts),matrix=Matrix.Rotation(math.pi/2,3,'X'))
    bmesh.ops.bevel(bm,geom=[e for e in bm.edges if e.calc_face_angle()>1],offset=min(1,d*.22),segments=2,affect='EDGES')
    return solid(label,bm,(x,y,z),mat,group)
def new_axis(name,pt,parent):
    rest=motion(parent).inverted()@(Vector(pt)*.001)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    k=rig.data.edit_bones.new(name);k.head=rest;k.tail=rest+Vector((0,.012,0))
    k.parent=rig.data.edit_bones[parent];k.use_connect=False;k.use_deform=True
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    return name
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
def slide(b,offset):
    c=track(b,'location',1)
    assert len(c.keyframe_points)==205
    for pt,v in zip(c.keyframe_points,offset):pt.co.y+=v*.001
    c.update()
def graphics():
    panel_ob=s.objects['V2_motif panel']
    lo,hi=extent(panel_ob)
    z=(lo[2]+hi[2])/2
    y=lo[1]-(2.95 if n in ('89','93','189','280') else 2.0)
    old=s.objects['V2_breast display']
    l,h=extent(old);q=(l[2]+h[2])/2
    for o in list(s.objects):
        if o.name.startswith(('V2_motif ','V2_no '+donor)) or o.name in ['V2_breast display','V2_state lamp']:
            bpy.data.objects.remove(o,do_unlink=True)
    # Extend only the front tips of the four existing display rods to meet the new backs.
    # The rods keep their original guides. The moving clearance of the sleeves is tested separately.
    for rail in [v for v in s.objects if v.name.startswith('Rail display rod')]:
        assert rail.vertex_groups[0].name==panel
        m=motion(panel);inv=m.inverted()
        pts=[m@p.co for p in rail.data.vertices]
        low=min(v.y for v in pts)
        for v,p in zip(rail.data.vertices,pts):
            if p.y<low+.00035:
                p.y=(y+1.12)*.001+(p.y-low)
                v.co=inv@p
        # Return the spindle to its original socket. Offset the forward segment
        # through the actual aperture of each door, keeping the rear end straight.
        if n in ('82','89','93','189','280') and int(rail.name.split()[3])>400:
            bm=bmesh.new()
            bm.from_mesh(rail.data)
            for v in bm.verts:v.co=m@v.co
            back=-.096
            front=-.117
            for depth in (back,front):
                bmesh.ops.bisect_plane(bm,geom=list(bm.faces)+list(bm.edges)+list(bm.verts),
                    plane_co=(0,depth,0),plane_no=(0,1,0),dist=.0000001)
            for v in bm.verts:
                p=v.co.copy()
                t=max(0,min(1,(p.y-back)/(front-back)))
                if n!='82':p.x-=math.copysign(.018*t,p.x)
                p.z+=.006*t
                v.co=inv@p
            bm.to_mesh(rail.data);bm.free()
        rail.data.update()
    box('Display housing',0,y,q,136,2.6,34,dark,2)
    box('Pilot socket',-26,y-1,q,34,3.5,17,steel,2)
    box('Pilot lamp',-26,y-3,q,27,2.4,10,cyan,1)
    # Solid type anchored to the front. Retain the counter openings.
    t=tiles['_label'];v,idx=np.unique(t.reshape(-1,2),axis=0,return_inverse=True)
    f=idx.reshape(-1,3).tolist();m=len(v)
    edges={(i,j) for tri in f for i,j in zip(tri,tri[1:]+tri[:1])}
    faces=f+[[i+m for i in reversed(tri)] for tri in f]+[[j,i,i+m,j+m] for i,j in edges if (j,i) not in edges]
    bind(n+' chest ID',[[x,d,q+a] for d in (y-2.35,y-.8) for x,a in v],faces,panel,white)
    if n=='82':
        for k in (-1,1):
            box('Adder bank',0,y,z+41*k,205,2.6,74,dark,3)
            box('Sum surround',0,y-2,z+41*k,130,5,54,steel,3)
            box('Sum',0,y-4.4,z+41*k,119,4,42,ivory,2)
            for x in (-82,82):disc('Operand',x,y-2,z+41*k,8,5,brass)
        for x in [-99]:
            box('Right carry',x,y-4,z,7,7,89,brass,2)
            for k in (-1,1):disc('Carry coupling',x,y-4,z+44*k,7,7,steel)
        return
    height=min(hi[2]-lo[2]-2,154)
    box('Control bed',0,y,z,204,2.6,height,dark,3)
    if n in ('89','189','280'):
        count=3 if n=='280' else 4
        pitch=(height-12)/count
        for row in range(count):
            for col in range(count):
                x=(col-(count-1)/2)*(47 if count==3 else 36)
                zz=z+(row-(count-1)/2)*pitch
                box('Cell %02d'%(1+row*count+col),x,y-2,zz,42 if count==3 else 31,5,pitch-4,ivory,2)
        for i in (-1,1):
            box('Bus',i*87,y-2,z,6,5,height-25,brass)
        if n=='189':
            box('Bus return',0,y-2,z-height/2+10,174,5,4,brass)
            for i in (-1,1):
                x=i*87
                for dz in (-21,0,21):disc('Detent',x,y-5,z+dz,5,3,steel)
                axis=new_axis('Output selector '+str(i),(x,y-9.1,z),panel)
                box('Output shutter',x,y-9.1,z,17,5,19,white,2,axis)
                box('Output status',x,y-11.7,z,11,2,5,cyan,1,axis)
                key(track(axis,'location',2),(ramp(47,59)+ramp(64,80)-1)*.021)
            for leg in ('LF','RF','LH','RH'):
                sign=-1 if leg[1]=='F' else 1
                host=s.objects['V2_'+leg+' window']
                anchor=s.objects['V2_'+leg+' cell0']
                group=anchor.vertex_groups[0].name
                lo1,hi1=extent(host)
                x=(lo1[0]+hi1[0])/2
                face=(lo1[1] if sign==-1 else hi1[1])
                # Anchor on the first cell. A guide along its edge leaves both flags clear.
                # The left-front and right-rear banks are mirrored in this chassis.
                x0=math.copysign(104 if leg in ('LF','RH') else 116,x)
                box('Bit track '+leg,x0,face+2.65*sign,143,4,5.3,62,dark,.45,group)
                axis=new_axis('Output gate '+leg,(x,face+7.15*sign,165),group)
                box('Bit gate '+leg,x,face+7.15*sign,165,59,3.6,16,steel,1.2,axis)
                box('Gate edge '+leg,x,face+8.95*sign,165,45,1.8,4,brass,.7,axis)
                key(track(axis,'location',2),.021*(ramp(48,60)+ramp(65,81)-2))
    if n=='280':
        # Three physical intake slots on each of the three pod mouths.
        for i,deg in enumerate((0,120,240),1):
            name='V2_gate'+str(i)
            obj=s.objects[name+' NOR inputs']
            group=s.objects[name+' intake'].vertex_groups[0].name
            lo1,hi1=extent(s.objects[name+' intake'])
            zc=(lo1[2]+hi1[2])*.5
            bpy.data.objects.remove(obj,do_unlink=True)
            R=Matrix.Rotation(math.radians(deg),3,'Z')
            def vent(label,x,y,w,d,h,mat):
                ob=box(label,x,y,zc,w,d,h,mat,.85,group)
                m=motion(group)
                ob.data.transform(m.inverted()@R.to_4x4()@m)
            vent('Intake plate',0,-229,32,5.2,19,steel)
            for x in (-9,0,9):
                vent('Throat',x,-231.7,6.5,2.0,14,dark)
                vent('Vane',x,-232.6,2,1.1,10,cyan)
    elif n=='93':
        disc('Single',-67,y-3,z+41,16,5,cyan)
        for j in range(3):
            box('Ripple '+str(j+1),10,y-2,z+43-j*43,34*2**j,6,23,ivory,2.5)
        box('Clear line',-85,y-2,z-10,6,6,105,brass)
        box('Clear jumper',-76,y-2,z+42,20,6,6,brass)
    elif n=='124':
        for i in (-1,1):
            x=i*49
            # The dial case rides on two 50 mm rocker arms. First swing
            # forward, then return with the face pointing into the chest.
            g=y-7.5
            name=str(i)
            arm=new_axis('VCO rocker '+name,(x,g,z-28),panel)
            dial=new_axis('VCO drum '+name,(x,g,z+22),arm)
            for sgn in (-1,1):
                a=x+sgn*45.8
                # Two bored eyes and matching pins. Radial gap 0.2 mm,
                # lateral clearance 0.3 mm, including inward-facing stow.
                box('Bearing foot',a-sgn*3.1,y-4.8,z-28,1.8,8,9,steel,.5)
                box('Rocker',a,g,z-3,3.8,4.5,44.6,steel,.6,arm)
                box('Trunnion',a-sgn*3.1,g+1.5,z+22,1.8,6,6,steel,.4,dial)
                for level,host in ((z-28,panel),(z+22,dial)):
                    bm=bmesh.new()
                    rings=[]
                    for r,dx in [(3.2,-1.9),(3.2,1.9),(1.6,1.9),(1.6,-1.9)]:
                        rings.append([bm.verts.new((dx,r*math.cos(t*math.pi/12),r*math.sin(t*math.pi/12))) for t in range(24)])
                    for row,last in zip(rings,rings[1:]+rings[:1]):
                        for t in range(24):bm.faces.new((row[t-1],row[t],last[t],last[t-1]))
                    solid('Journal',bm,(a,g,level),steel,arm)
                    bm=bmesh.new()
                    bmesh.ops.create_cone(bm,segments=24,radius1=1.4,radius2=1.4,depth=6,cap_ends=True)
                    solid('Axle',bm,(a-sgn*.7,g,level),brass,host,90)
            up=ramp(57,69);down=ramp(69,81)
            # The drum is a child of the rocker. Relative rotation completes the flip.
            for b,theta in ((arm,(up-down)*math.pi/2),(dial,(1-up)*math.pi)):
                for j,a in enumerate([np.cos(theta/2),np.sin(theta/2),np.zeros(205),np.zeros(205)]):
                    key(track(b,'rotation_quaternion',j),a)
            disc('Back cap',x,g+4.7,z+22,36,1.7,dark,dial)
            disc('Back boss',x,g+5.49,z+22,16,.9,steel,dial)
            for label,r,dy,mat in [('Rim',43,3,steel),('Dial',38,1,ivory),('Pivot',6,-3,brass)]:
                disc(label,x,g+dy,z+22,r,5,mat,dial)
            for a in range(-120,121,30):
                r=math.radians(a)
                box('Scale',x+32*math.sin(r),g-2,z+22+32*math.cos(r),2,1.6,5,dark,.4,dial,a)
            axis=new_axis('VCO needle '+str(i),(x,g-3,z+22),dial)
            box('Hand',x,g-3,z+38.5,4,2,20.6,dark,.5,axis)
            angles=np.deg2rad((-86+119*ramp(68,84)) if i<0 else (94-154*ramp(73,87)))
            for j,a in enumerate([np.cos(angles/2),np.zeros(205),np.sin(angles/2),np.zeros(205)]):
                key(track(axis,'rotation_quaternion',j),a)
            for dz in (-37,-52):box('Capacitor',x,y-2,z+dz,71,6,7,brass,1)
            box('Oscillator out',x,y-2,z-66,24,5,6,cyan)
        # Two nested members bridge a 40 mm head travel.
        axis=new_axis('Neck lift',(0,6,585),'Guide000')
        bm=bmesh.new()
        rings=[]
        for r,h in [(22,581),(22,606),(20,608),(14.5,608),(14.5,581)]:
            rings.append([bm.verts.new((r*math.cos(i*math.pi/16),r*math.sin(i*math.pi/16),h)) for i in range(32)])
        for row,last in zip(rings,rings[1:]+rings[:1]):
            for i in range(32):bm.faces.new((row[i-1],row[i],last[i],last[i-1]))
        solid('Neck sleeve',bm,(0,6,0),steel,'Guide000')
        disc('Neck post',0,6,598,14,20.8,steel,axis,True)
        key(track(axis,'location',2),.0202*ramp(60,86))
        disc('Collar',0,6,583,32,8,dark,'Guide000',True)
    elif n=='225':
        for j in range(-2,3):
            x=j*32
            box('FIFO channel',x,y-2,z,23,5,130,ivory)
            box('Write port',x,y-5,z+57,19,3.5,12,brass)
            box('Read port',x,y-5,z-57,19,3.5,12,cyan)
            for i in (-1,1):box('Flow',x+4*i,y-5,z,3,2,12,steel,.5,None,i*44)
        for i in (-1,1):disc('Ready',i*89,y-2,z+i*46,8,6,cyan)
frames=np.minimum(np.arange(1,206),np.arange(205,0,-1))
dark,steel,ivory,cyan,white,brass=['v2_'+k for k in ['dark','steel','ivory','cyan','white','brass']]
for n in numbers:
    donor,scale=fits[n]
    tag='7274IS'+n
    folder=out/tag
    assert not folder.exists(),folder
    bpy.ops.wm.open_mainfile(filepath=str((J/donor/('7274IS'+donor+'-jointed.blend')).resolve()),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.frame_set(88)
    rig,=[o for o in s.objects if o.type=='ARMATURE']
    rig.name=rig.data.name=tag
    meta=rig.data.vrm_addon_extension.vrm1.meta
    meta.vrm_name=tag+' / WIP17';meta.version='WIP17'
    curves=rig.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
    def bone(k):return s.objects[k].vertex_groups[0].name
    panel=bone('V2_motif panel')
    extra=json.loads((cache/(n+'.json')).read_text())
    tiles=np.load(cache/(n+'.npz'))
    for k,t in tiles.items():
        if k=='_label':continue
        if k in extra:host,mat=extra[k];b=bone(host)
        else:b=bone(k);mat=s.objects[k].active_material.name
        if k.endswith(' face ID') and n not in ('93','124'):mat=white
        if k in s.objects:bpy.data.objects.remove(s.objects[k],do_unlink=True)
        pts,ix=np.unique(t.reshape(-1,3).round(6),axis=0,return_inverse=True)
        f=ix.reshape(-1,3);f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,0]!=f[:,2])]
        bind(k,pts,f.tolist(),b,mat)
    s.objects['Seat no '+donor].name='Seat no '+n
    graphics()
    # No scale keys. Bake the dimensions into the manufactured solids, pivots and displacements.
    objects=[o for o in s.objects if visible(o)]
    assert len(set(o.data.name for o in objects))==len(objects)
    for o in objects:
        assert np.max(abs(np.array(o.matrix_world)-np.eye(4)))<1e-5
        if scale!=1:o.data.transform(Matrix.Scale(scale,4))
    if scale!=1:
        rig.data.transform(Matrix.Scale(scale,4))
        for c in curves:
            if not c.data_path.endswith('.location'):continue
            for pt in c.keyframe_points:pt.co.y*=scale
            c.update()
    if n=='124':slide('head',40*ramp(60,86))
    lift=np.zeros(205)
    for frame,h in spaces[n]['sampled_lift_mm'].items():
        for i in {math.floor(float(frame)),math.ceil(float(frame))}:
            lift[frames==i]=np.maximum(lift[frames==i],(h+.004)*scale)
    if n=='280':lift+=16*(1-scale)*ramp(35,80)
    slide('hips',lift)
    s['donor']=donor;s['fabrication_ratio']=scale
    s.frame_set(88);bpy.context.view_layer.update()
    folder.mkdir(parents=True)
    print('CREATED',tag,len(objects),len(rig.pose.bones),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str((folder/(tag+'-jointed.blend')).resolve()),compress=True)
