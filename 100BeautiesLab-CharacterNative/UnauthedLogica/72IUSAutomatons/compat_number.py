"""Blender 5.3. Rebuild just the crown and fit a second numeral to the Helm."""
import ast, sys, runpy, json, math, hashlib
from pathlib import Path
import bpy, bmesh
from mathutils import Vector, Matrix
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from vrm_io import sha, js, dump, info
from stamp_normal import validate, surface
sys.path.insert(0,str(root.parent/'72TSAutomatons/Stamp'))
from stamp import triangles, die, apply

def functions(path, names, env):
    """Reuse original geometry recipes without executing their scene resets or file writes."""
    tree=ast.parse(path.read_bytes())
    tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in names]
    assert len(tree.body)==len(names)
    exec(compile(tree,str(path),'exec'),env)
    return env

def impress(base):
    svg=root.parent/'DesignSystem/components/Nameplate/TeapotBerry/TeapotBerry-Computing-stamp.svg'
    assert sha(svg)==js(root/'Stamp/checks.json')['stamp']
    vv,faces=triangles(svg,[0]*8)
    old=surface(base.data)
    recess=functions(root/'Stamp/build_stamp.py',['recess'],globals())['recess']
    shadow=base.copy()
    shadow.data=base.data.copy()
    bpy.context.scene.collection.objects.link(shadow)
    shadow.location.z=-.32
    tool=die(vv,faces,21,'Curved mark',8,0)
    tool.parent=base.parent
    for v in tool.data.vertices:
        v.co=(v.co.x*1000,v.co.y*1000-27,178 if v.co.z>0 else 165)
    tool.data.update()
    white=base.data.materials[1]
    tool.data.materials.append(white)
    recess(tool,shadow,'EXACT')
    bpy.data.objects.remove(shadow,do_unlink=True)
    for f in tool.data.polygons:
        f.material_index=0
        f.use_smooth=False
    tool.data.materials.clear()
    tool.data.materials.append(white)
    recess(base,tool,'MANIFOLD')
    bpy.data.objects.remove(tool,do_unlink=True)
    return old

def small(env,serial,size):
    # Cut the lettering at the actual lathe rings and meridians before projecting
    # each vertex. Both units use the porcelain below the eye.
    sc=bpy.context.scene
    helmet=sc.objects['Helm • Helmet']
    tree=surface(helmet.data)
    c=bpy.data.curves.new(serial,'FONT')
    c.body=serial
    c.font=env['F']
    c.size=size
    c.align_x=c.align_y='CENTER'
    c.extrude=.1
    ob=bpy.data.objects.new('type',c)
    sc.collection.objects.link(ob)
    bpy.context.view_layer.update()
    bm=bmesh.new()
    me=bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.001)
    low,high=min(v.co.y for v in bm.verts),max(v.co.y for v in bm.verts)
    for v in bm.verts:v.co.y+=41.5-(low+high)/2
    def split(x,y,nx,ny):
        bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),
                               dist=.00002,plane_co=(x,y,0),plane_no=(nx,ny,0))
    rings=[(30,33),(37,37),(46,39.7),(56,40.4)]
    for z,_ in rings[1:-1]:split(0,z,0,1)
    for k in range(-5,6):
        s=math.sin(math.pi*k/28)*.94
        for (z0,r0),(z1,r1) in zip(rings,rings[1:]):
            split(r0*s,z0,1,s*(r0-r1)/(z1-z0))
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.verts.index_update()
    verts=[]
    for v in bm.verts:
        x,z,t=v.co
        p=tree.ray_cast((x,-60,z),(0,1,0),60)[0]
        assert p is not None and rings[0][0]<z<rings[-1][0],(x,z,t,p,low,high)
        verts.append((x,p.y-.115-t,z))
    faces=[[v.index for v in f.verts] for f in bm.faces]
    bm.free()
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.meshes.remove(me)
    bpy.data.curves.remove(c)
    env.update(name='Helm',collection=helmet.users_collection[0])
    label=env['mesh'](serial,verts,faces,env['U'])
    assert not surface(label.data).overlap(tree)
    return label

def make(num):
    serial={'8214':'414','8216':'416'}[num]
    folder,model,vrm,path=info(num,False)
    src=root/'Normal/r02'/folder.name/path.name
    assert sha(src)==js(src.parent/'stamp.json')['blend']
    path.parent.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    sc=bpy.context.scene
    sc.frame_set(1)
    parent='Medallion' if num=='8214' else 'Canopy'
    plate=sc.objects[parent+' • Crown disc']
    prior=sc.objects[parent+' • '+num]
    env=dict(vars(math),bpy=bpy,bmesh=bmesh,V=Vector,M=Matrix,rad=math.radians,ID=Matrix.Identity(4),
             name=parent,parts=sc.objects,collection=plate.users_collection[0],data={parent:[],'Helm':[]},
             F=bpy.data.fonts.load(str(root.parent/'DesignSystem/fonts/PenchantManufacture-zero-numeral.otf')),
             U=plate.data.materials[0],A=prior.data.materials[0])
    functions(folder/'build.py',['polar','sphere','mesh','grid','plate','band','pocket','number'],env)
    for obj in (prior,plate):
        me=obj.data
        bpy.data.objects.remove(obj,do_unlink=True)
        assert me.users==0
        bpy.data.meshes.remove(me)
    plate=env['band']('Crown disc',0,180,0,18.64,173.75,env['U'],3.8,48,9)
    plate.data.materials.append(env['A'])
    for face in plate.data.polygons:
        if face.normal.dot(face.center)<-100:face.material_index=1
    env['number'](46,env['ID'],env['A'],plate,serial)
    label=env['data'][parent][-1]
    label.name=parent+' • '+serial
    label.data.name=serial
    # The centre stroke cuts away the former 560 mm high point of 8216.
    # Blend the new cut lip up to the original apex plane, tapering over
    # 2.5 mm along the cut. Do not modify the original dome vertices.
    finish=[]
    if num=='8216':
        rim=[v for v in plate.data.vertices if abs(v.co.x+1.8335)<.001 and abs(v.co.y)<2.5 and v.co.z>173.68]
        apex=max(rim,key=lambda v:v.co.z)
        lift=173.75-apex.co.z
        assert abs(apex.co.y)<.0001 and .033<lift<.034
        for v in rim:
            finish.append(list(v.co))
            v.co.z+=lift*(1+math.cos(math.pi*v.co.y/2.5))/2
        plate.data.update()
    old=impress(plate)
    front=small(env,serial,26)
    pn,ln,fn=plate.name,label.name,front.name
    sc.frame_set(88)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    objects=bpy.context.scene.objects
    audit=validate(old,objects[pn],objects[ln],num)
    assert objects[fn].parent.name=='Helm'
    audit.update(rimBeforeMm=finish,source=sha(src),blend=sha(path),centerMm=[0,-27],heightMm=21,
                 compatibility=serial,size=46,frontLabel=fn,frontBone='Helm',frontSize=26,frontSurface='Helmet',frontMaterial=objects[fn].data.materials[0].name)
    dump(path.parent/'stamp.json',audit,True)
    print('COMPAT',audit,flush=True)

def inspect(num):
    folder,_,_,path=info(num,False)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    sys.path.insert(0,str(folder))
    runpy.run_path(str(folder/f'inspect{num}.py'))['check'](path.parent)
    report=js(path.parent/'inspection.json')
    assert not any(report[k] for k in ('edge_or_volume_issues','moving_hits','possible_containment')),report['edge_or_volume_issues']
    assert report['tested_frames']==205 and report['triangles']<=300000
    support=folder/'supports.py'
    exec(compile(support.read_bytes(),str(support),'exec'),{'__file__':str(path.parent/support.name),'__name__':'__main__'})
    assert not js(path.parent/'supports.json')['above_3']
    sys.path.pop(0)

def dock(num):
    sys.path.insert(0,str(root/'Armed/r02'))
    import dock_check
    from vrm_io import version
    from read_rig import Rig
    _,_,_,src=info(num,True)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    # The r02 checker predates mixed normal revisions. Bind its version lookup
    # to this unit without changing the archived armed release.
    lookup=dock_check.version
    try:
        dock_check.version=lambda armed: version(armed,num)
        fit=dock_check.audit(num,Rig(num,True),bpy.context.scene)
    finally:
        dock_check.version=lookup
    dump(info(num,False)[3].parent/'dock.json',fit,True)
    print('DOCK',num,fit,flush=True)

if __name__=='__main__':
    step,*nums=sys.argv[sys.argv.index('--')+1:]
    for num in nums:
        assert num in ('8214','8216')
        {'make':make,'inspect':inspect,'dock':dock}[step](num)
