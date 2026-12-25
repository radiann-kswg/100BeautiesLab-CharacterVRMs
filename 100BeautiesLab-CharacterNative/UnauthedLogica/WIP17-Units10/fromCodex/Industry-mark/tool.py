"""Native Bezier master + closed 100 mm tool, independent from the four WIP17 examples."""
from pathlib import Path
import bpy,bmesh,sys,json
from mathutils import Vector as V
from math import pi
here=Path(__file__).resolve().parent
work=Path(sys.argv[sys.argv.index('--')+1]).resolve()
spec=json.loads((work/'recess.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
sc=bpy.context.scene
sc.unit_settings.system='METRIC'
sc.unit_settings.length_unit='MILLIMETERS'
curves=bpy.data.curves.new('ЛР • 7 closed outlines','CURVE')
curves.dimensions='2D'
curves.fill_mode='BOTH'
curves.resolution_u=12
def pt(a):return V(((a[0]-258.95)*.100/461.1,(244.25-a[1])*.100/461.1,0))
for ident,cmds in spec['curves'].items():
    cyclic=cmds[0][1][0]==cmds[-1][1][-1]
    sp=curves.splines.new('BEZIER')
    sp.use_cyclic_u=True
    sp.bezier_points.add(len(cmds)-1-int(cyclic))
    b=sp.bezier_points
    for p,(_,c) in zip(b,cmds):
        p.co=pt(c[-1])
        p.handle_left_type=p.handle_right_type='FREE'
    for i,p in enumerate(b):
        q=b[(i+1)%len(b)]
        if i+1<len(cmds) and cmds[i+1][0]=='C':
            v=cmds[i+1][1]
            p.handle_right=pt(v[0])
            q.handle_left=pt(v[1])
        else:
            p.handle_right=(2*p.co+q.co)/3
            q.handle_left=(p.co+2*q.co)/3
assert sum(len(s.bezier_points) for s in curves.splines)==79
master=bpy.data.objects.new('ЛР | SVG • editable • 100 mm',curves)
master.rotation_euler.x=pi/2
sc.collection.objects.link(master)
master.hide_set(True)
master.hide_render=True
master['source']='LogicheskiyRomantica_Industry.svg'
# Triangulation via Blender for the front and back caps, joined with a closed perimeter.
verts=[];faces=[]
for path in spec['tool']:
    i0=len(verts);n=len(path)
    for y in (-.0006,.0006):
        for x,z in path:verts.append((x/1000,y,z/1000))
    faces.append(list(range(i0,i0+n)))
    faces.append(list(range(i0+n,i0+n*2)))
    for j in range(n):
        a=i0+j;b=i0+(j+1)%n
        faces.append((a,b,b+n,a+n))
me=bpy.data.meshes.new('ЛР • 7 solids')
me.from_pydata(verts,[],faces)
bm=bmesh.new()
bm.from_mesh(me)
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4],ngon_method='BEAUTY')
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
assert len(bm.verts)-len(bm.edges)+len(bm.faces)==14
assert bm.calc_volume(signed=True)>0
bm.to_mesh(me);bm.free()
cutter=bpy.data.objects.new('ЛР | cut • 100 × 1.2 mm',me)
sc.collection.objects.link(cutter)
cutter['source']=master['source']
cutter['face']='-Y'
cutter['depth at y=0 (mm)']=.6
m=bpy.data.materials.new('Graphite')
m.diffuse_color=(.027,.032,.039,1)
me.materials.append(m)
bpy.context.view_layer.update()
assert abs(cutter.dimensions.x-.100)<.00001
bpy.context.view_layer.objects.active=cutter
cutter.select_set(True)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active
        sp.overlay.show_overlays=False
        sp.clip_start=.0001
        sp.shading.color_type='MATERIAL'
        sp.region_3d.view_distance=.174
        sp.region_3d.view_rotation=V((0,-1,0)).to_track_quat('Z','Y')
        sp.region_3d.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=str(here/'LR-stamp-tool.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(here/'LR-stamp-tool.glb'),export_format='GLB',use_selection=True,
                          export_yup=True,export_animations=False,export_extras=True)
print('Tool / mm:',list(cutter.dimensions*1000),'closed',len(spec['tool']),flush=True)
