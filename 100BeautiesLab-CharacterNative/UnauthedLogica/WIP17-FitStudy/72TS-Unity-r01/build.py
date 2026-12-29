"""Blender 5.3.1 • assemble TS engraving studies from the two production folders.
Uses the established Armored writer, the active design-system font and the supplied mark geometry.
"""
import ctypes,sys
if sys.platform=="win32":assert ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1),0x4000)
import ast,bmesh,bpy,numpy as np,json,sys,math,struct,hashlib,runpy,re
from pathlib import Path
from mathutils import Vector as V,Matrix as M,Quaternion as Q
from collections import defaultdict
sys.dont_write_bytecode=True
assert bpy.app.background and not bpy.data.filepath
home=Path(__file__).resolve().parent
ul=home.parents[1]
normal=home.parent/'Normal-72TS-ShohBai-r01'
armed=home.parent/'Armed37-Check-r07/symphony'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
read=lambda p:json.loads(p.read_text('utf-8-sig'))
font_path=ul/'DesignSystem/fonts/PenchantManufacture-zero-numeral.otf'
stamp=runpy.run_path(str(ul/'72TSAutomatons/Stamp/stamp.py'))
template=home.parent/'Armed-27/Models/7274IS93/7274IS93-Armored-WIP.vrm'
writer=home.parent/'Armed-27/Tools/export.py'
corefile=template
O=V((0,0,0))
code=ast.parse(writer.read_text('utf8'))
code.body=[f for f in code.body if isinstance(f,ast.FunctionDef) and f.name in ('export','mtoon')]
# Same VRM writer and expression logic, with the TS red/gold palette.
for expr in ast.walk(code):
    if isinstance(expr,ast.Assign) and isinstance(expr.targets[0],ast.Name) and expr.targets[0].id=='rgba':
        expr.value=ast.parse("list(palette[name])",mode="eval").body
ast.fix_missing_locations(code)
exec(compile(code,str(writer),'exec'))
def decode(p):
    b=p.read_bytes()
    d=json.loads(b[20:20+struct.unpack_from('<I',b,12)[0]])
    d['extensions']['VRMC_vrm']['meta'].update(version='TS-Stamp-01')
    return d,None
def path(suffix):return out/(model+'-'+suffix)
def write(suffix,obj):
    if suffix=='lights.json' and not is_arm:return
    if not is_arm:suffix='motion.json'
    path(suffix).write_text(json.dumps(obj,separators=(',',':'))+'\n','utf8')
def glow(mat):return mat in ('Lamp','Signal')
def lamp_keys():return [k for k in ('Lamp','Signal') if k in palette]
def weights(f):return [int(f>=(4 if k=='Lamp' else 58) and f<90) for i,k in enumerate(lamp_keys())]
def srgb(hexcode):
    def channel(x):
        c=int(x,16)/255.
        return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    return [channel(hexcode[i:i+2]) for i in (0,2,4)]+[1.]
swatch={k:srgb(x) for k,x in {
    'White':'EFEDEA','Porcelain':'EFEDEA','Sakura':'EFC0C7','Silver':'AAADB3','Satin silver':'AAADB3',
    'Rubber and glass':'303237','Stamp':'303237','Brass':'E7B659','Enamel':'CB1D27','Signal':'CB1D27',
    'Lamp':'FFE7BC'}.items()}
def unit_text(obj,number,pos,ink):
    data=bpy.data.curves.new('ID','FONT')
    data.font=bpy.data.fonts.load(str(font_path))
    data.body=number;data.resolution_u=5;data.size=100;data.extrude=1
    tool=bpy.data.objects.new('ID',data)
    bpy.context.collection.objects.link(tool)
    bpy.context.view_layer.update()
    me=bpy.data.meshes.new_from_object(tool.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(tool,do_unlink=True)
    bm=bmesh.new();bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.0001)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    xyz=np.array([tuple(v.co) for v in bm.verts]);c=(xyz.min(0)+xyz.max(0))/2
    scale=76/np.ptp(xyz[:,0])
    for v in bm.verts:
        v.co=V(pos)+V((np.array(v.co)-c)*[scale,scale,.32])
    bm.to_mesh(me);bm.free();me.update()
    tool=bpy.data.objects.new('Serial',me);bpy.context.collection.objects.link(tool)
    bpy.context.view_layer.update()
    stamp['engrave'](obj,tool,ink);bpy.data.objects.remove(tool,do_unlink=True)
def crown(sc,num,src):
    # Recess the two marks into the existing 350 mm core, retaining the original equator and eye.
    core=sc.objects[num+'R Core']
    c=core.matrix_world.translation.copy()
    assert abs(c.y-40)<.1
    mesh=bpy.data.meshes.new_from_object(core.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    mesh.transform(core.matrix_world);core.modifiers.clear();core.data=mesh
    core.matrix_world=M.Identity(4)
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.0001,
        plane_co=c+V((0,0,161)),plane_no=V((0,0,1)),clear_outer=True)
    edge=[e for e in bm.edges if e.is_boundary]
    rim=sorted(set(v for e in edge for v in e.verts),key=lambda v:math.atan2(v.co.y-c.y,v.co.x-c.x))
    assert len(rim)>=36
    mesh.materials.clear()
    for name in ('TS White','TS Silver','TS Sakura'):
        mesh.materials.append(bpy.data.materials[name])
    for face in bm.faces:
        face.smooth=True;face.material_index=2 if -31<face.calc_center_median().z-c.z<-6 else 0
    for r,h,idx in [(65,162,1),(63.5,162,1),(62,161.6,1),(60,161.6,0)]:
        new=[]
        for v in rim:
            n=v.co-c;n.z=0;n.normalize()
            new.append(bm.verts.new(c+n*r+V((0,0,h))))
        for i in range(len(rim)):
            face=bm.faces.new([rim[i-1],rim[i],new[i],new[i-1]])
            face.material_index=idx
        rim=new
    bm.faces.new(rim);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold for e in bm.edges)
    bm.to_mesh(mesh);bm.free();mesh.update()
    bpy.context.view_layer.update()
    ink=bpy.data.materials['Stamp']
    vv,tr=stamp['triangles']()
    assert len(tr)==672
    assert [[[round(v,7) for v in vv[j]] for j in face] for face in tr]==read(ul/'72TSAutomatons/Stamp/ShohBai-triangles.json')
    tool=stamp['die'](vv,tr,54.)
    tool.scale=(1000,)*3
    top=c+V((0,11,161.6));tool.location=top
    bpy.context.view_layer.update()
    stamp['engrave'](core,tool,ink);bpy.data.objects.remove(tool,do_unlink=True)
    unit_text(core,num,c+V((0,-32,161.6)),ink)
    bpy.context.view_layer.update()
    stamp['check'](core,2)
    for a,b,d in [(0,0,.32),(0,.42,.32),(0,.2,0),(0,-.2,0),(.173,.1,0),(.173,-.1,0),(-.173,.1,0),(-.173,-.1,0)]:
        ok,p,_,i=core.ray_cast(top+V((a*54,b*54,10)),(0,0,-1))
        assert ok and abs(top.z-p.z-d)<.003 and (core.data.materials[core.data.polygons[i].material_index].name=='Stamp')==bool(d)
    return list(c),list(top)
def machined(data,part,key,xyz):
    # Blunt, concentric retaining rings. Preserve the stamp receiver and its silhouette.
    low=xyz.min(0);high=xyz.max(0);c=(low+high)/2
    def ring(kind,axis,r0,r1,height,thickness,n=32,shape=1):
        axis=V(axis);u=V((0,0,1)) if abs(axis.z)<.5 else V((1,0,0))
        v=axis.cross(u)
        points=[];faces=[]
        for r,t in ((r0,0),(r1,0),(r1,thickness*.64),(r1-.20*thickness,thickness),(r0,thickness)):
            for i in range(n):
                a=i*math.tau/n
                points.append(tuple(V(c)+axis*(height+t)+(u*math.cos(a)*shape+v*math.sin(a))*r))
        for j in range(5):
            for i in range(n):
                a=j*n+i;b=j*n+(i+1)%n;h=(j+1)%5*n
                faces.extend([(a,b,h+(i+1)%n),(a,h+(i+1)%n,h+i)])
        data[part,kind].append((key+' retaining ring',np.array(points),np.array(faces)))
    def stud(kind,axis,r,d,l,n=12):
        ring(kind,axis,r*.21,r,d,l,n)
    def stripe(kind,origin,axes):
        points=[np.array(origin)+np.array(axes).T@(np.array([i&1,(i>>1)&1,i>>2])-.5) for i in range(8)]
        faces=[]
        for a,b,j,k in [(0,2,3,1),(4,5,7,6),(0,1,5,4),(3,2,6,7),(1,3,7,5),(2,0,4,6)]:faces.extend([(a,b,j),(a,j,k)])
        if np.linalg.det(axes)<0:faces=[(x,z,y) for x,y,z in faces]
        data[part,kind].append((key+' index',np.array(points),np.array(faces)))
    if key=='TS dial':
        sig=1 if c[0]>0 else -1
        axis=(sig,0,0);d=(high[0]-low[0])*.5;r=(high[2]-low[2])*.5
        ring('Gasket',axis,.438*r,.56*r,d-.7,1.1)
        ring('Rim',axis,.43*r,.494*r,d-.4,1.4)
        ring('Rim',axis,.85*r,.91*r,d-.86,1.14)
        for j in range(12):
            t=j*math.tau/12
            radial=np.array([0,math.sin(t),math.cos(t)])
            tan=np.array([0,math.cos(t),-math.sin(t)])
            stripe('Brass' if j==0 else 'Gasket',c+np.array(axis)*d+radial*.73*r,
                   [np.array(axis)*.65,tan*.058*r,radial*r*(.19 if j%3==0 else .097)])
    if key=='TS screen':
        h=(high[2]-low[2]);w=(high[0]-low[0])
        for sig in (-1,1):
            p=c.copy();p[0]=sig*w*.413;p[1]=low[1]
            for j in range(3):
                stripe('Rim',p+[0,0,(j-1)*h*.118],[[w*.026,0,0],[0,.9,0],[0,0,h*.032]])
    if key=='TS front':
        for x in (-175,175):
            for dz in (-95,135):
                orig=c.copy()
                c+=np.array([x,0,dz])
                d=(high[1]-low[1])*.5
                ring('Gasket',(0,-1,0),6,10,d-1.1,1.55,20)
                ring('Rim',(0,-1,0),3.2,7.8,d-.5,1.65,12)
                stud('Gasket',(0,-1,0),3.25,d-.35,1.04,6)
                c=orig
        if model.endswith(('-C','-D','-E','-F')) and not (model=='72TS4030-Armored-C'):return
        for x in (-1,1):
            for j in range(3):
                stripe('Rim', [x*137,low[1],c[2]-30-j*30],[[25,0,0],[0,1.1,0],[0,0,6]])
    if key=='Core eye':
        ring('Gasket',(0,1,0),19,26,4.5,2.7)
        ring('Rim',(0,1,0),20,23,5.7,1.8)

def geometry(sc,num):
    global palette,pivots,axes
    pivots={};axes={}
    palette={'Gasket':[.028,.035,.042,1.],'Rim':[.47,.51,.57,1.],'Brass':[.78,.47,.127,1.]}
    graph=bpy.context.evaluated_depsgraph_get()
    data=defaultdict(list)
    for ob in sc.objects:
        if ob.type not in ('MESH','CURVE','FONT') or ob.hide_render:continue
        key=ob.name.split(' ',1)[-1].split('.')[0]
        ev=ob.evaluated_get(graph)
        m=ev.to_mesh()
        v=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',v)
        T=np.array(ev.matrix_world)
        xyz=v.reshape(-1,3)@T[:3,:3].T+T[:3,3]
        m.calc_loop_triangles()
        ids=np.empty(3*len(m.loop_triangles),dtype='i')
        m.loop_triangles.foreach_get('vertices',ids)
        ids=ids.reshape((-1,3))
        if np.linalg.det(T[:3,:3])<0:ids=ids[:,::-1]
        face_m=np.empty(len(ids),dtype='i');m.loop_triangles.foreach_get('material_index',face_m)
        # Fixed mount groups follow the 19-bone VRM reference. Never shear a logo across bones.
        mean=xyz.mean(axis=0);x,y,z=mean
        part='Hull'
        side=('L' if x>=0 else 'R')+('B' if y>0 else 'F')
        if key.startswith('Core'):part='Tray'
        elif not is_arm and ('AM-LG' in ob.name or 'Plate support' in ob.name):part='Crown'
        elif key in ('TS head','TS head base','TS head belt','TS bezel','TS screen','TS eye','TS dial seat','TS dial','TS dial cap','TS handle') or key=='TS belt' and not is_arm and abs(y-head[1])<10 and abs(z-head[2])<50 or key=='TS vent' and abs(z-head[2])<60:part='Crown'
        elif key in ('Side armor','Door','Bay wall','TS hip cover'):part='Flank'+side[0]
        elif key.startswith(('TS sole','TS foot','TS scissor','Scissor','TS tie','TS elbow','TS hip','TS claw','TS pivot','Track','TS cover','Shoe','Road wheel','Wheel','Rim','TS fender','Damper','Knuckle','Bogie','TS arm','Cap','Arm','Lift ','Crank','TS breech','Barrel','Muzzle','Bore')):part='Unit'+side
        elif key.startswith(('Leaf','Wiper','Rotor','Stage','Joint','TS leaf','Blade','Race','Shaft','TS drum','Spoke','Oscillator','Gimbal')):part='Register'+side
        if is_arm:
            if num=='4030' and key in ('Crank hub','Crank pointer'):
                k=int(ob.name.rsplit('.',1)[1]) if '.' in ob.name else 0
                part=('Drive' if key=='Crank hub' else 'Input')+str(k)
                pivot=sc.objects[num+'R Crank hub'+('.%03d'%k if k else '')]
                pc=np.mean([tuple(pivot.matrix_world@V(pt)) for pt in pivot.bound_box],axis=0)
                a,b,_=sc.objects[num+'R Crank stop'+('.%03d'%(k*3+1))].matrix_world.translation - V(pc)
                pivots[part]=pc;axes[part]=V((a,b,0)).normalized()
            if num=='4052' and key.startswith('Hand wheel'):
                part='Drive' if key=='Hand wheel hub' else 'Input'
                pivots[part]=(0,-300,872);axes[part]=V((0,-1,0))
            if num=='4060' and key in ('Pendulum','Pendulum pin','Gimbal','Bob','Gimbal pin'):
                part=('Drive' if key=='Pendulum pin' else 'Input')+side[0]
                pivots[part]=(0,60,1040);axes[part]=V((1 if x>0 else -1,0,0))
        machined(data,part,key,xyz)
        for j in np.unique(face_m):
            mat=m.materials[j];kind=mat.name.removeprefix('TS ').split('.')[0]
            bs=mat.node_tree.nodes.get('Principled BSDF') if mat.node_tree else None
            rgba=list(bs.inputs['Base Color'].default_value if bs else mat.diffuse_color)
            if kind=='Red':
                kind='Signal' if key in ('Out','Contact','TS button','Wiper tip','Leaf seat') or (key=='Q' and not is_arm) else 'Enamel'
            if kind.startswith('Gold'):kind='Brass'
            rgba=swatch.get(kind,rgba)
            palette[kind]=[min(1.,max(0.,c)) for c in rgba]
            faces=ids[face_m==j]
            a,b,c=xyz[faces].transpose(1,0,2)
            faces=faces[np.linalg.norm(np.cross(b-a,c-a),axis=1)>1.e-6]
            local=xyz.astype('f')*.001
            a,b,c=local[faces].transpose(1,0,2)
            faces=faces[np.linalg.norm(np.cross(b-a,c-a),axis=1)>2e-12]
            if len(faces):data[part,kind].append((ob.name,xyz,faces))
        ev.to_mesh_clear()
    if is_arm:
        # Keep the 350 mm service envelope. Set the trim into the seam and recess the eye.
        c=np.array(core_center)
        for (joint,mat),patches in data.items():
            if joint!='Tray':continue
            for name,xyz,fs in patches:
                d=xyz-c
                r=np.linalg.norm(d,axis=1)
                if 'Core seam' in name:
                    # Keep the exterior within the nominal sphere.
                    r2=np.minimum(r*174.99/181,174.99)
                elif 'Core eye' in name:
                    r2=np.minimum(174.98,174.9+(r-179)*.63)
                else:
                    rim=np.maximum(0.,1.-np.abs(d[:,2])/10.5)
                    recess=np.maximum(0,1.-np.maximum(np.hypot(d[:,0],d[:,2])-27.,0.)/10.)*(d[:,1]>0)
                    r2=np.minimum(174.99,r-np.maximum(1.8*rim,7.4*recess))
                xyz[:]=c+d*(r2/np.maximum(1e-6,r))[:,None]
    return data

def assemble(num,arm,candidate=''):
    global model,is_arm,out,head,core_center
    is_arm=arm
    model='72TS'+num+('-Armored'+candidate if arm else '-Normal'+candidate)
    out=home/'Models'/model;out.mkdir(exist_ok=True,parents=True)
    nd=normal if not candidate or arm else home.parent/'Normal-72TS-ShohBai-r02'
    src=armed/('72TS'+num+'R-XVI'+candidate+'.blend') if arm else nd/('72TS'+num+'-Normal-ShohBai.blend')
    rec=read(src.with_suffix('.json')) if arm else read(nd/('models-A.json' if candidate else 'checks.json'))['units'][num+'LH']
    if candidate and not arm:
        assert rec['variant']=='A' and sha(src)=={'4030':'e9cd9344ea1b32ccb0fc274b0f9144c9662c3425312003d7a2c6c04bab85da0f','4052':'446db1bf367daf8f46847876f971b0434c585a4a3995504eaeb01b70db2d2adc','4060':'aa4cffc515ff0168b4b50c0a0063a3df8d50aa7fe565c85da6eae01f1be748fc'}[num]
    else:assert sha(src)==(rec['sha256'][src.name] if arm else rec['sha256'])
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    info={'model':model,'source':src.relative_to(home.parent).as_posix(),'sourceSha':sha(src),'writerSha':sha(writer),'metaSha':sha(template)}
    head_ob=next(o for o in sc.objects if o.name.endswith(' TS head'))
    head=np.mean([tuple(head_ob.matrix_world@V(q)) for q in head_ob.bound_box],axis=0)
    if arm:
        center,top=crown(sc,num,src)
        core_center=center
        if candidate=='-F':
            flank=next(x for x in rec['faces'] if x['side']=='left')
            mark=flank['marks'][0]
            assert mark['label']=='Symphony.XVI'
            info.update(flank=[flank['origin'][0],mark['u'],mark['z']],flankHeight=mark['h'])
        left=next(x for x in rec['faces'] if x['side']==('front' if candidate in ('-C','-D','-E','-F') else 'left'))
        logo=left['marks'][0]
        assert logo['label']=='Symphony.XVI'
        info.update(outer=([logo['u'],left['origin'][1],logo['z']] if candidate in ('-C','-D','-E','-F') else [left['origin'][0],logo['u'],logo['z']]),height=logo['h'],cap=top,tray=center,stroke=450)
    elif candidate:
        x,y,z=rec['center'];info.update(outer=[x-48,y-2.5,z],height=38)
    else:info.update(outer=rec['center'],height=28)
    data=geometry(sc,num)
    if arm:
        info['radiusMm']=max(float(np.max(np.linalg.norm(xyz-np.array(center),axis=1))) for (j,m),parts in data.items() if j=='Tray' for _,xyz,_ in parts)
        assert info['radiusMm']<=175.0001
    bind={};parents={}
    def joint(n,p,parent):
        bind[n]=V(p)*.001;parents[n]=parent
    size=rec['dimensions_mm'][2] if arm else rec['mm'][2]
    def human(n,x,z,p):joint(n,(x*size,0,z*size),p)
    for n,z,p in [('hips',.39,None),('spine',.50,'hips'),('chest',.66,'spine'),('neck',.78,'chest'),('head',.87,'neck')]:human(n,0,z,p)
    for side,sign in [('left',1),('right',-1)]:
        for n,x,z,p in [('Shoulder',.107,.69,'chest'),('UpperArm',.21,.69,side+'Shoulder'),('LowerArm',.33,.69,side+'UpperArm'),('Hand',.46,.69,side+'LowerArm'),('UpperLeg',.09,.37,'hips'),('LowerLeg',.12,.22,side+'UpperLeg'),('Foot',.15,.055,side+'LowerLeg')]:
            human(side+n,x*sign,z,p)
    for g in sorted(set(k for k,m in data)):
        joint(g,pivots[g] if g in pivots else center if g=='Tray' else head if g=='Crown' else np.mean([v.mean(0) for (k,m),group in data.items() if g==k for _,v,_ in group],axis=0),'hips')
    def pan(f,n):return Q((0,0,1),.16*math.sin(math.tau*f/(n-1)))
    if arm:
        u=np.clip((np.minimum(np.arange(205),204-np.arange(205))-12)/76,0,1)
        slide=[V((0,.45*t*t*(3-2*t),0)) for t in u]
        if num=='4052':
            # Keep the adopted rotor fixed. After the 450 mm release, examine the removed core
            # on the same axis. This is a service presentation, not an extension of the guide.
            n=np.minimum(np.arange(205),204-np.arange(205))
            def ease(v):
                t=np.clip(v,0,1)
                return t*t*(3-2*t)
            slide=[V((0,y,0)) for y in .45*ease((n-6)/40)+.465*ease((n-54)/40)]
            info.update(stroke=915,releaseMm=450,freeMm=465)
        clips=[('CoreTray',205,{('Tray','translation'):slide}),('ArmsCycle',96,{('Crown','rotation'):[pan(f,96) for f in range(96)]})]
        for name,axis in axes.items():
            def turn(f):
                start=12 if name.startswith('Input') else 30
                t=min(max((f-start)/20,0),max((89-f)/19,0),1)
                scale={'4030':.29,'4052':.54,'4060':.105}[num]
                return Q(axis,scale*t*t*(3-2*t))
            clips[1][2][name,'rotation']=[turn(f) for f in range(96)]
        info['movingParts']=sorted(pivots.keys())
    else:
        clips=[('MarkInspection',205,{('Crown','rotation'):[pan(f,205) for f in range(205)]})]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    sc=bpy.context.scene
    sc.render.fps=24
    sc.unit_settings.system='METRIC'
    sc.unit_settings.length_unit='MILLIMETERS'
    arm=bpy.data.objects.new(model,bpy.data.armatures.new(model))
    sc.collection.objects.link(arm)
    bpy.context.view_layer.objects.active=arm
    arm.select_set(True)

    bpy.ops.object.mode_set(mode='EDIT')
    for name,head in bind.items():
        b=arm.data.edit_bones.new(name)
        b.head=head;b.tail=head+V((0,.025,0))
        if parents[name]:b.parent=arm.data.edit_bones[parents[name]]
    bpy.ops.object.mode_set(mode='OBJECT')
    arm.data.display_type='STICK'
    mats={}
    for kind,rgba in palette.items():
        mat=bpy.data.materials.new('TS '+kind)
        mat.use_nodes=True
        mat.diffuse_color=rgba
        bs=mat.node_tree.nodes['Principled BSDF'].inputs
        bs['Base Color'].default_value=rgba
        metal,rough={'Enamel':(.13,.31),'Rim':(.58,.35),'Gasket':(.0,.72),'White':(.03,.55),'Silver':(.48,.35),'Brass':(.48,.35),'Rubber and glass':(.12,.4),'Stamp':(.02,.58),'Sakura':(.08,.46)}.get(kind,(.08,.46))
        bs['Metallic'].default_value=metal
        bs['Roughness'].default_value=rough
        if kind=='Lamp' and not is_arm:
            bs['Emission Color'].default_value=rgba
            bs['Emission Strength'].default_value=.65
        mats[kind]=mat
    objs=[]
    for (bone,kind),parts in data.items():
        verts=[];faces=[];ranges=[]
        for name,xyz,fs in parts:
            used,remap=np.unique(fs,return_inverse=True)
            ranges.append([name,len(faces),len(fs)])
            faces.extend((remap.reshape(-1,3)+len(verts)).tolist())
            verts.extend(xyz[used].tolist())
        mesh=bpy.data.meshes.new(bone+' '+kind)
        mesh.from_pydata((np.array(verts,dtype='f')*.001).tolist(),[],faces)
        mesh.update()
        mesh.polygons.foreach_set('use_smooth',np.full(len(faces),kind!='Stamp',dtype=bool))
        mesh.set_sharp_from_angle(angle=.71)
        mesh.materials.append(mats[kind])
        obj=bpy.data.objects.new(mesh.name,mesh)
        sc.collection.objects.link(obj)
        obj['parts']=json.dumps(ranges)
        obj.vertex_groups.new(name=bone).add(range(len(verts)),1,'REPLACE')
        obj.modifiers.new('Rigid','ARMATURE').object=arm
        objs.append(obj)
    for (bone,prop),values in clips[0][2].items():
        pb=arm.pose.bones[bone]
        attr='location' if prop=='translation' else 'rotation_quaternion'
        for f,value in enumerate(values,1):
            setattr(pb,attr,value)
            pb.keyframe_insert(attr,frame=f,group=bone)
    action=arm.animation_data.action
    action.name=clips[0][0]
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for p in fc.keyframe_points:p.interpolation='LINEAR'
    sc.frame_start=1;sc.frame_end=205;sc.frame_set(1)
    sc['source']=info['source'];sc['unit']=model
    for frame,name in [(1,'Start'),(103,'Inspection'),(205,'Return')]:sc.timeline_markers.new(name,frame=frame)
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            sp=a.spaces.active;sp.overlay.show_overlays=False;sp.shading.color_type='MATERIAL'
            sp.region_3d.view_location=V((0,0,size*.0005));sp.region_3d.view_distance=size*.00185
            sp.region_3d.view_rotation=V((1,-.65,.54) if arm else (.55,-1,.86)).to_track_quat('Z','Y')
            sp.region_3d.view_perspective='ORTHO'
    bpy.ops.wm.save_as_mainfile(filepath=str(path('WIP.blend')),compress=True)
    export(objs,bind,parents,clips)
    d,_=decode(path('WIP.vrm'))
    info.update(sha=sha(path('WIP.vrm')),triangles=sum(len(o.data.polygons) for o in objs),bones=len(bind),meshes=len(objs),materials=list(palette),humanBones=len(d['extensions']['VRMC_vrm']['humanoid']['humanBones']),nominalMm=size)
    assert info['triangles']<=(250000 if arm else 300000)
    assert 'Stamp' in palette and 'Crown' in bind and info['humanBones']==19
    path('check.json').write_text(json.dumps(info,indent=2)+'\n','utf8')
    print(model,info['triangles'],info['materials'],flush=True)
for number in ([a for a in sys.argv[sys.argv.index('--')+1:] if not a.startswith('--')] or ['4030','4052','4060']):
    if '--front-side' in sys.argv:
        assemble(number,True,'-F')
        continue
    if '--service' in sys.argv:
        assert number=='4052'
        for suffix in ('','-C'):assemble(number,True,suffix)
        continue
    if '--new' in sys.argv:
        assemble(number,False,'-A')
        assemble(number,True,'-C')
        if number=='4052':assemble(number,True)
        continue
    for arm in (False,True):assemble(number,arm)
    assemble(number,False,'-A')
    assemble(number,True,'-C')
    assemble(number,True,'-F')
    if number=='4030':assemble(number,True,'-B2')
