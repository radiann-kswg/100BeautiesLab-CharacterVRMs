"""Non-destructive service fittings for the second armed roughs. Millimetres, front -Y."""
import bpy,bmesh,hashlib,json,sys,math
from math import cos,sin,pi
from mathutils import Vector as V,Quaternion as Q
from mathutils.bvhtree import BVHTree
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from studio import shoot
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
groups={'r1':['82','89','189','225','280'],'r2':['00','07','11','93','124'],'r3':['20','27','30','112','273']}
def create(src,out,n,k,idx):
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    sc=bpy.context.scene
    group=bpy.data.collections[n]
    group.hide_render=False
    group.hide_viewport=False
    org=V(((idx-2)*(2670 if k=='r2' else 2200),0,0))
    for o in list(sc.objects):
        if o.name not in group.objects:bpy.data.objects.remove(o,do_unlink=True)
        else:o.location-=org
    sc.camera=None
    base=list(group.objects)
    for ob in base:
        ob.hide_render=False
        ob.hide_viewport=False
        ob.hide_set(False)
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active
            v.region_3d.view_distance=2750
            v.region_3d.view_location=V((0,0,760))
            v.region_3d.view_perspective='ORTHO'
            v.region_3d.view_rotation=V((.55,-1,.34)).to_track_quat('Z','Y')
            v.overlay.show_overlays=False
            v.shading.color_type='MATERIAL'
    details=[]
    col=bpy.data.collections.new(n+' | Service fittings')
    sc.collection.children.link(col)
    mats={m.name:m for m in bpy.data.materials}
    A,D,S,W=[mats[x] for x in ('Armor','Frame','Steel','Plate')]
    def add(label,mat,at,bm,b=0,q=None):
        if b:bmesh.ops.bevel(bm,geom=list(bm.edges),offset=b,segments=1,affect='EDGES',clamp_overlap=True)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        me=bpy.data.meshes.new(label)
        bm.to_mesh(me);bm.free()
        assert not me.validate()
        me.update()
        me.materials.append(mat)
        obj=bpy.data.objects.new(label,me)
        col.objects.link(obj)
        obj.location=at
        obj.rotation_mode='QUATERNION'
        obj.rotation_quaternion=q or Q()
        obj['mount']=host
        details.append(obj)
    def plate(label,mat,p,d,b=1,q=None):
        bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
        for v in bm.verts:v.co=V([a*w for a,w in zip(v.co,d)])
        add(label,mat,p,bm,b,q)
    def disc(label,mat,p,axis,r,h,count=12,b=0):
        bm=bmesh.new()
        bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=count,radius1=r,radius2=r,depth=h)
        add(label,mat,p,bm,b,Z.rotation_difference(axis))
    def latch(p,axis,w,h,num):
        # Five surfaces: a recessed gasket, cap, captive handle, pivots and a seam.
        q=Z.rotation_difference(axis)
        a,b=(w,h) if axis== -Y else (h,w)
        def pos(x,y,z):return V(p)+q@V((x,y,z))
        plate('Seat',D,pos(0,0,1),(a,b,7),2,q)
        plate('Tongue',W,pos(0,0,5),(a-9,b-9,6),1.6,q)
        for j in (-1,1):
            disc('Flush fixing',D,pos(j*(a/2-14),0,8),axis,6,4,8)
            plate('Lock witness',S,pos(j*(a/2-14),0,10),(7,2,1),.2,q)
        for j in range(num):
            plate('Gasket channel',D,pos(0,(j-(num-1)/2)*9,8),(a-54,4,3),.8,q)
    def lock(p,axis,r,count):
        q=Z.rotation_difference(axis)
        for j in range(count):
            a=(j+(0 if n=="112" else .5))*2*pi/count
            u=q@V((cos(a),sin(a),0))
            v=V(p)+u*r
            plate('Keeper',S,v+axis*1,(r*.42,r*.53,7),1.4,q@Q(Z,a))
            disc('Cap screw',D,v+axis*5,axis,5,4,8)
            plate('Witness',W,v+axis*7,(6,2,1),.25,q@Q(Z,a))
    for i in (-1,1):
        if n=='82':
            host='Shin cap'
            latch((180*i,-180,255),-Y,127,76,2)
            for a in (-1,1):
                plate('Slide key',S,(180*i+a*60,-183,347),(17,10,70),2)
                disc('Stop pin',D,(180*i+a*60,-189,366),-Y,6,6)
            target,span=(0,-160,284),720
        elif n=='89':
            host='Contact rail'
            for row in range(4):
                z=801+row*106
                plate('Channel seat',W,(i*299,-416,z),(22,11,69),2)
                plate('Open contact',D,(i*299,-422,z),(13,5,46),1)
                for t in (-1,1):plate('Split tip',S,(i*299,-426,z+t*14),(9,5,16),.9)
            target,span=(179,-396,961),771
        elif n=='189':
            host='Shutter track'
            for j in range(4):
                z=750+140*j
                # The bearing surround is on the fixed cheek, outside the shutter ends.
                plate('Bearing strap',S,(i*332,-470,z),(10,62,48),3)
                disc('Anchor',D,(i*338,-460,z),i*X,8,6,8)
                for t in (-1,1):
                    disc('Lock stud',W,(i*338,-491,z+t*14),i*X,6,6,8)
            target,span=(261,-485,954),787
        elif n=='225':
            host='Magazine cheek'
            for y,z in [(-297,1326),(-148,1394),(115,1394),(228,1326)]:
                p=V((293*i,y,z))
                disc('Guide boss',D,p+i*X*3,i*X,32,10,20,1.8)
                disc('Roller keeper',S,p+i*X*10,i*X,23,9,16,1)
                disc('Hex stop',W,p+i*X*16,i*X,12,6,6,1)
            for y in (-59,24):
                plate('End support',S,(i*294,y,1394),(10,95,25),2)
                disc('Lock nut',D,(i*300,y,1394),i*X,8,5,6)
            target,span=(175,-61,1250),1090
        elif n=='280':
            host='Matrix housing'
            for j in (-1,0,1):
                y=-294;z=817+j*142
                plate('Cooling seat',D,(272*i,y,z),(8,122,58),2)
                for h in (-1,0,1):plate('Fin cleat',S,(278*i,y,z+h*14),(10,104,6),1)
            target,span=(181,-287,861),838
        elif n=='00':
            host='Apron'
            latch((264*i,-385,1048),-Y,91,44,2)
            target,span=(0,-365,994),1040
        elif n=='07':
            host='Knee plate'
            latch((440*i,-222,586),-Y,143,108,4)
            for j in (-1,1):plate('Knee rib',W,(440*i+j*97,-224,626),(18,13,91),3)
            target,span=(437,-186,504),674
        elif n=='11':
            host='Tower base'
            latch((i*155,-278,712),-Y,129,65,3)
            target,span=(0,-233,661),760
        elif n=='93':
            host='Carriage'
            if i==1:latch((i*220,-354,807),-Y,76,119,4)
            for j in (-1,1):
                plate('Rib',S,(i*197,-356,807+j*88),(36,13,27),3)
                disc('Rib pin',D,(i*197,-364,807+j*88),-Y,7,5,8)
            target,span=(0,-375,802),739
        elif n=='124':
            host='Rim'
            lock((356*i,293,190),i*X,109,7)
            target,span=(247,259,217),645
        elif n=='20':
            host='Shoe'
            for y in (-171,129):
                latch(((612 if y<0 else 606)*i,y,172),X*i,108,81,3)
            target,span=(461,6,347),763
        elif n=='27':
            host='Downward nozzle'
            if i==1:
                for obj in base:
                    if 'Downward nozzle' not in obj.name or abs(obj.location.z-143)>1:continue
                    for t in range(9):
                        a=2*pi*t/9
                        p=obj.location+V((cos(a)*224,sin(a)*224,0))
                        plate('Skirt key',S,p,(12,55,29),2,Q(Z,a))
                        disc('Retainer',D,p+V((6*cos(a),6*sin(a),0)),V((cos(a),sin(a),0)),6,6,8)
            target,span=(452,-240,247),912
        elif n=='30':
            host='Rim'
            for j in range(4):lock((i*486,-435+286*j,138),X*i,83,5)
            target,span=(407,-240,167),1140
        elif n=='112':
            host='Leg trunnion'
            for t in (-1,1):lock((i*(425+22*t+101),t*253,371),X*i,51,4)
            target,span=(410,-231,346),592
        elif n=='273':
            host='Axle'
            for t in (-1,1):lock((i*652,t*474,139),X*i,84,5)
            target,span=(513,-462,211),670
    assert details
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    def tree(o):
        ev=o.evaluated_get(dg);me=ev.to_mesh()
        try:
            v=[ev.matrix_world@p.co for p in me.vertices]
            return BVHTree.FromPolygons(v,[list(p.vertices) for p in me.polygons]),sum(len(p.vertices)-2 for p in me.polygons),min(p.z for p in v),max(p.z for p in v)
        finally:ev.to_mesh_clear()
    probes=[tree(o) for o in details]
    attached=set();contacts=set()
    core=V((0,0,group['Core center mm'][2]))
    clear=min(t[0].find_nearest(core)[3] for t in probes)
    refs=[(o,tree(o)) for o in base if o.type in ('MESH','CURVE')]
    for o,(t,*rest) in refs:
        for j,(a,*_) in enumerate(probes):
            if t.overlap(a):
                attached.add(j)
                contacts.add(o.name.split('.',1)[0])
    count=-1
    while len(attached)!=count:
        count=len(attached)
        for j,t in enumerate(probes):
            if j not in attached and any(t[0].overlap(probes[v][0]) for v in attached):attached.add(j)
    b=sum(t[1] for _,t in refs)
    lo=min(t[2] for _,t in refs)
    hi=max(t[3] for _,t in refs)
    baseclear=min(t[0].find_nearest(core)[3] for _,t in refs)
    result=dict(source=src.name,hash=hashlib.sha256(src.read_bytes()).hexdigest(),base=b,added=sum(t[1] for t in probes),
                bottom=lo,top=hi,clearance=min(baseclear,clear),mounts=sorted(contacts),detached=[o.name for j,o in enumerate(details) if j not in attached])
    assert all(t[2]>=lo-.01 and t[3]<=hi+.01 for t in probes) and clear>181
    print('FIT',n,b,result['added'],len(result['detached']),result['mounts'],round(result['clearance'],1),flush=True)
    out.mkdir(exist_ok=True,parents=True)
    (out/'fit.json').write_text(json.dumps(result,indent=2),encoding='utf8')
    if len(attached)!=len(details) or 'proof' in sys.argv or (b+result['added'])>120000:return
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(n+'-service.blend')),copy=True,compress=True)
    shoot(sc,out,n,target,span,1,details,True)
if __name__=='__main__':
    root,out,mode,*ids=sys.argv[sys.argv.index('--')+1:]
    for k,units in groups.items():
        file=Path(root)/k/(k+'.blend')
        if file.exists():
            for j,n in enumerate(units):
                if not ids or n in ids:create(file,Path(out).resolve()/n,n,k,j)
