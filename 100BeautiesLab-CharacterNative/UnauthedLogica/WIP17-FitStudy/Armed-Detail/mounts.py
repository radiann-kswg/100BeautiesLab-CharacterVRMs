"""WIP17 removable service fittings. Coordinates in millimetres, front -Y."""
import math,sys,hashlib,json
from pathlib import Path
from math import pi,cos,sin
import bpy,bmesh
from mathutils import Vector as V,Quaternion as Q
from mathutils.bvhtree import BVHTree
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
def make(root,out,n):
    northern=not n.isdigit()
    folder=root/('Armored/7274IS'+n if not northern else '755IU/Armored/'+n)
    src=next(folder.glob('*jointed.blend'))
    out=out/n
    out.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    sc=bpy.context.scene
    sc.frame_set(1)
    rig,=[o for o in sc.objects if o.type=='ARMATURE']
    base=[o for o in sc.objects if o.type=='MESH']
    colors={o.data.materials[0].name.split(' ',1)[-1]:o.data.materials[0] for o in base if o.data.materials and not 'Core' in o.name}
    if northern:
        shell,black,rim,silver=[colors[k] for k in ('Ivory','Black ceramic','Graphite','Ivory' if n=='ID1' else 'Brass')]
    else:
        shell,black,rim,silver=[colors[k] for k in ('Armor','Frame','Steel','Plate')]
    col=bpy.data.collections.new('Service fittings '+n)
    sc.collection.children.link(col)
    details=[]
    def part(key,m,name,bm,at,rot=None,b=0):
        if b:bmesh.ops.bevel(bm,geom=list(bm.edges),offset=b,segments=1,affect='EDGES',clamp_overlap=True)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
        for v in bm.verts:v.co=(V(at)+(rot or Q())@v.co)*.001
        mesh=bpy.data.meshes.new(name)
        bm.to_mesh(mesh);bm.free()
        assert not mesh.validate()
        mesh.update()
        obj=bpy.data.objects.new('Service '+name,mesh);col.objects.link(obj)
        obj.data.materials.append(m)
        obj['mount']=key
        assert key in rig.data.bones
        obj.vertex_groups.new(name=key).add(list(range(len(mesh.vertices))),1,'REPLACE')
        obj.modifiers.new('Rigid','ARMATURE').object=rig
        obj.parent=rig
        obj.matrix_parent_inverse=rig.matrix_world.inverted()
        details.append(obj)
    def box(key,m,name,at,dims,b=1,rot=None):
        bm=bmesh.new();bmesh.ops.create_cube(bm,size=1)
        for v in bm.verts:v.co=V(a*d for a,d in zip(v.co,dims))
        part(key,m,name,bm,at,rot,b)
    def cap(key,m,name,at,axis,r,h,count=12,b=0):
        bm=bmesh.new()
        bmesh.ops.create_cone(bm,cap_ends=True,cap_tris=False,segments=count,radius1=r,radius2=r,depth=h)
        part(key,m,name,bm,at,Z.rotation_difference(axis),b)
    def hub(key,s,x,y,z,r,num,phase=0):
        # Axial seal, stepped bearing and radial lock plates leave the existing bolt visible.
        org=V((s*x,y,z))
        for j in range(num):
            a=(j+.5)*2*pi/num+phase
            unit=V((0,cos(a),sin(a)))
            pt=org+r*unit
            box(key,rim,'Keeper',pt+X*s*2,(6,r*.32,r*.55),1.2,Q(X,a))
            cap(key,silver,'Pin',pt+X*s*5,s*X,max(4,r*.085),4,8)
    def grille(key,x,y,z,w,h,count):
        box(key,rim,'Raised lip',(x,y,z),(w,10,h),3)
        box(key,black,'Recess',(x,y-5,z),(w-10,6,h-10),1.5)
        for j in range(count):
            box(key,shell,'Louver',(x,y-9,z+(j-(count-1)/2)*(h-17)/count),(w-19,8,6),1.3,Q(X,.2))
    for s,prefix in [(1,'left'),(-1,'right')]:
        f=prefix+'Foot'
        if n=='ID1':
            # Only the outboard hubs. Leave all ten turrets, number windows and deck alone.
            for rear in (-1,1):
                k=prefix+('Rear' if rear>0 else '')+'Foot'
                for y in (607,1115):
                    for j in range(5):
                        a=(j+.75)*2*pi/5
                        cap(k,shell,'Hub stud',(s*869,rear*y+53*cos(a),132+53*sin(a)),s*X,8,7,6)
                    cap(k,black,'Dust seal',(s*883,rear*y,132),s*X,26,6,8)
                    cap(k,silver,'Hub nut',(s*887,rear*y,132),s*X,16,5,6)
            target,span=(756,-864,185),1030
        elif n=='LD1':
            k='Shin'+('L' if s==1 else 'R')
            # Keep these ribs on the original left/right armor sets in every action.
            for sign in (-1,1):
                grille(k,s*155+sign*32,-111,381,45,107,5)
            for z in (336,425):
                cap(k,silver,'Latch pin',(s*155,-114,z),-Y,5.5,4,8)
            target,span=(0,-80,381),719
        elif n in ('LE2','LR1','LR3'):
            arms={'LE2':[(f,383,4,446,234,-183)],'LR1':[(f,383,311,438,297,-321)],
                  'LR3':[(f,595,-176,470,456,-402),('Rear'+('L' if s>0 else 'R'),595,504,470,456,371)]}
            for k,x,y,z,toe,front in arms[n]:
                for j in range(6):
                    a=(j+.5)*pi/3
                    cap(k,shell,'Weather seal stud',(s*x,y+69*cos(a),z+69*sin(a)),s*X,7,7,8)
                # Ribbed toe skid mounted on the front edge of the existing sole.
                w={'LE2':194,'LR1':144,'LR3':102}[n]
                box(k,rim,'Boot guard',(s*toe,front-2,80),(w,10,29),2)
                for j in range(-2,3):
                    box(k,black,'Tread insert',(s*toe+j*w*.16,front-8,80),(w*.087,5,22),0)
            if n=='LE2':grille(f,234*s,-79,271,126,88,4)
            if n=='LR1':
                box(f,rim,'Heel stop',(s*297,138,78),(132,25,8),1)
                for j in range(4):
                    box(f,shell,'Clasp',(s*417,-64+26*cos(j*pi*.5),127+26*sin(j*pi*.5)),(9,8,8),1)
            target,span={'LE2':((247,-57,300),775),'LR1':((304,65,288),968),'LR3':((426,97,309),1248)}[n]
        elif n in ('181','381'):
            for j,(y,z,r) in enumerate([(-247,110,31),(-102,143,56),(91,155,60),(258,128,39)]):
                hub(prefix+'Wheel'+str(j),s,345,y,z,r,5)
            target,span=(272,-57,216),1000
        elif n in ('182','382'):
            for k,x,y in [(prefix+'LowerArm',317,-409),(prefix+'LowerLeg',565,317)]:
                cap(k,black,'Seal',(s*x,y,564),X,29,7,20,1)
                cap(k,rim,'Plug',(s*(x+6),y,564),X,20,8,12,1)
                box(k,black,'Keyway',(s*(x+10),y,564),(3,25,6),.6,Q(X,.65))
                for j in (-1,1):
                    box(k,rim,'Oil mark',(s*(x+1),y+j*30,564+j*19),(4,7,12),1)
            target,span=(248,-376,582),488
        elif n=='05':
            for x in (232,372):
                for j in range(3):
                    box(f,rim,'Claw plate',(s*x,-232+62*j,117),(87,31,9),2)
                    for i in (-1,1):cap(f,black,'Claw pin',(s*x+i*32,-232+62*j,122),Z,5,4,6)
            target,span=(285,-144,103),710
        elif n=='06':
            for j in range(3):hub(prefix+'Wheel'+str(j),s,619,(j-1)*598,285,108,6)
            target,span=(566,-400,311),1150
        elif n=='14':
            hub(prefix+'Wheel',s,393,286,174,59,5)
            hub(prefix+'LowerLeg',s,449,-209,518,36,4)
            target,span=(331,164,210),685
        else:raise ValueError(n)
    bpy.context.view_layer.update()
    def tree(o):
        return BVHTree.FromPolygons([(o.matrix_world@v.co)*1000 for v in o.data.vertices],[list(p.vertices) for p in o.data.polygons])
    objtree=[tree(o) for o in details]
    # Each connected group must touch a host mesh of its assigned rigid bone at rest.
    assigned=set();other=set()
    for o in base:
        if not o.vertex_groups or o.vertex_groups[0].name.lower().startswith('core'):continue
        host=tree(o)
        for j,t in enumerate(objtree):
            if t.overlap(host):
                if o.vertex_groups[0].name==details[j]['mount']:assigned.add(j)
                else:other.add((details[j].name,o.vertex_groups[0].name))
    count=-1
    while len(assigned)!=count:
        count=len(assigned)
        for j,t in enumerate(objtree):
            if j in assigned:continue
            if any(details[m]['mount']==details[j]['mount'] and t.overlap(objtree[m]) for m in assigned):assigned.add(j)
    def tris(objects):return sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in objects)
    stats=dict(source=src.name,hash=hashlib.sha256(src.read_bytes()).hexdigest(),base=tris(base),added=tris(details),
               mounts=sorted({o['mount'] for o in details}),other=sorted(other),detached=[o.name for j,o in enumerate(details) if j not in assigned])
    print('FIT',n,stats['base'],stats['added'],len(details)-len(assigned),stats['detached'][:3],stats['other'][:3],flush=True)
    (out/'fit.json').write_text(json.dumps(stats,indent=2),encoding='utf8')
    if 'proof' in sys.argv or other or len(assigned)!=len(details):return
    bpy.ops.wm.save_as_mainfile(filepath=str(out/(n+'-service.blend')),copy=True,compress=True)
    from studio import shoot
    shoot(sc,out,n,target,span,.001,details)
if __name__=='__main__':
    sys.dont_write_bytecode=True
    sys.path.insert(0,str(Path(__file__).parent))
    root,out,mode,*ids=sys.argv[sys.argv.index('--')+1:]
    for n in ids:make(Path(root).resolve(),Path(out).resolve(),n)
