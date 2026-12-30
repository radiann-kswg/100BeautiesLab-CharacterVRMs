"""Blender 5.3. Standalone stamp and impressions in copies of four 72IUS crown plates."""
from pathlib import Path
import sys
import bpy
import bmesh
import json
import hashlib
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
IUS = ROOT.parent
sys.path.insert(0, str(IUS.parent / '72TSAutomatons/Stamp'))
from stamp import triangles, die, material, apply, check

KEY = 'TeapotBerry-Computing'
ART = IUS.parent / 'DesignSystem/components/Nameplate/TeapotBerry'
SVG = ART / (KEY + '-stamp.svg')
UNITS = ('8214', '8216', '6264', '62256')
HEIGHT, CENTER, DEPTH = 21., -27., .32  # millimetres in the plate frame
OUT = Path(sys.argv[sys.argv.index('--')+1]).resolve() if '--' in sys.argv else ROOT
OUT.mkdir(exist_ok=True, parents=True)
sha = lambda file: hashlib.sha256(file.read_bytes()).hexdigest()
assert sha(SVG) == json.loads((ART/'check.json').read_bytes())['stamp']
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.context.preferences.filepaths.file_preview_type = 'NONE'
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.length_unit = 'MILLIMETERS'
vv, faces = triangles(SVG, [0]*8)
template = die(vv, faces, 24, KEY, 8, 0)
template.data.materials.append(material('Stamp', (.012,.014,.016)))
template.select_set(True)
bpy.context.view_layer.objects.active = template
tool = OUT/(KEY+'-tool.glb')
bpy.ops.export_scene.gltf(filepath=str(tool), use_selection=True, export_format='GLB',
                          export_normals=False, export_texcoords=False)
flat = [[[round(v,7) for v in vv[i]] for i in face] for face in faces]
tri_file = OUT/(KEY+'-triangles.json')
tri_file.write_text(json.dumps(flat,separators=(',',':'))+'\n', encoding='utf8', newline='\n')
report = dict(stamp=sha(SVG), tool=sha(tool), triangles=sha(tri_file), planarFaces=len(faces),
              solids=8, height_mm=HEIGHT, centerY_mm=CENTER, depthZ_mm=DEPTH, plates={})
bpy.data.objects.remove(template, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(tool), merge_vertices=False)
back, = [o for o in scene.objects if o.type=='MESH']
check(back,16)
assert abs(back.dimensions.y-.024)<1.e-7
report['toolFaces'] = len(back.data.polygons)
bpy.data.objects.remove(back,do_unlink=True)


def topology(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    info = dict(openEdges=sum(not e.is_manifold for e in bm.edges),
                inverted=sum(not e.is_contiguous for e in bm.edges if e.is_manifold),
                zeroFaces=sum(f.calc_area()<=0 for f in bm.faces),
                componentsEuler=len(bm.verts)-len(bm.edges)+len(bm.faces))
    bm.free()
    return info


def surface(mesh):
    return BVHTree.FromPolygons([p.co.copy() for p in mesh.vertices],
                                [f.vertices[:] for f in mesh.polygons])


def hit(tree, x, y):
    pos, _, face, _ = tree.ray_cast(Vector((x,y,180)),Vector((0,0,-1)),25)
    assert pos is not None, (x,y)
    return pos.z,face


def recess(base, punch, solver):
    bpy.context.view_layer.update()
    mod=base.modifiers.new('TeapotBerry recess','BOOLEAN')
    mod.operation='DIFFERENCE'
    mod.solver=solver
    mod.object=punch
    mod.material_mode='TRANSFER'
    apply(base,mod)


def plate(num, offset):
    src=IUS/'Normal'/('72IUS'+num)/('72IUS'+num+'.blend')
    with bpy.data.libraries.load(str(src),link=False) as (data,dest):
        disc, = [n for n in data.objects if n.endswith('Crown disc')]
        label=disc.replace('Crown disc',num)
        assert label in data.objects
        dest.objects=[disc,label]
    base,serial=dest.objects
    # Imported parts keep their local coordinates. No keys or source files are changed.
    for obj in (base,serial):
        obj.parent=None
        obj.animation_data_clear()
        obj.location=(0,0,0)
        obj.rotation_mode='XYZ'
        obj.rotation_euler=(0,0,0)
        obj.scale=(1,1,1)
        scene.collection.objects.link(obj)
    initial=topology(base.data)
    old=surface(base.data)
    enamel,white=base.data.materials
    y_high=CENTER+HEIGHT/2
    gap=min(p.co.y for p in serial.data.vertices)-y_high
    edge=max((v*HEIGHT+Vector((0,CENTER))).length for v in vv)
    assert gap>5 and edge<45
    # The second surface is an exact copy of the plate, 0.32 mm below the first.
    # Trim the long cutter with this surface so its floor follows the dome's facets.
    shadow=base.copy()
    shadow.data=base.data.copy()
    scene.collection.objects.link(shadow)
    shadow.location.z=-DEPTH
    # die() creates shapes in metres. The source Blender models use mm coordinates.
    cutter=die(vv,faces,HEIGHT,'Curved mark',8,0)
    for v in cutter.data.vertices:
        v.co.x*=1000
        v.co.y=v.co.y*1000+CENTER
        v.co.z=178 if v.co.z>0 else 165
    cutter.data.update()
    cutter.data.materials.append(white)
    recess(cutter,shadow,'EXACT')
    bpy.data.objects.remove(shadow,do_unlink=True)
    for p in cutter.data.polygons:
        p.material_index=0
        p.use_smooth=False
    cutter.data.materials.clear()
    cutter.data.materials.append(white)
    recess(base,cutter,'MANIFOLD')
    bpy.data.objects.remove(cutter,do_unlink=True)
    now=topology(base.data)
    print('MESH',num,initial,now,flush=True)
    assert initial==now and not any(now[k] for k in ('openEdges','inverted','zeroFaces')), (num,initial,now)
    new=surface(base.data)
    depths=[]
    for face in faces:
        c=sum((vv[i] for i in face),Vector((0,0)))*(HEIGHT/3.)
        x,y=c.x,c.y+CENTER
        z,idx=hit(new,x,y)
        depths.append(hit(old,x,y)[0]-z)
        assert base.data.polygons[idx].material_index==1
    assert max(abs(h-DEPTH) for h in depths)<.0001
    # Probe uncut enamel in the tight gaps as well as the perimeter.
    for sx,sy in [(106,213),(241,230),(279,200),(200,311),(271,325),
                  (280,239),(347,293),(353,244),(431,246),(244,125),(246,362)]:
        x=(sx-248.43)*HEIGHT/221.504
        y=(248.549-sy)*HEIGHT/221.504+CENTER
        assert abs(hit(new,x,y)[0]-hit(old,x,y)[0])<.0001,(sx,sy)
    report['plates'][num]=dict(source=sha(src),old=initial,new=now,
                                numberGap_mm=gap,outerRadiusXY_mm=edge,
                                depthRange_mm=[min(depths),max(depths)])
    print('DEPTH',num,min(depths),max(depths),gap,flush=True)
    for obj in (base,serial):
        obj.name='72IUS'+num+' '+obj.name.split(' • ')[-1]
        obj.scale=(.001,)*3
        obj.location.x=offset*.001
    return base


for i,num in enumerate(UNITS):
    plate(num,(i-1.5)*123)
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,.16))
bpy.context.object.data.materials.append(material('Graphite',(.022,.032,.054)))
scene.world=bpy.data.worlds.new('Studio')
scene.world.color=(.30,.335,.40)
for x,y,z,power,size in [(-.09,.47,.49,9.4,.19),(.18,-.28,.47,4,.34),(-.05,.01,.64,1.6,.45)]:
    bpy.ops.object.light_add(type='AREA',location=(x,y,z))
    lamp=bpy.context.object
    lamp.visible_glossy = y > .45
    lamp.rotation_euler=(Vector((0,0,.17))-lamp.location).to_track_quat('-Z','Y').to_euler()
    lamp.data.energy, lamp.data.shape, lamp.data.size=power,'DISK',size
bpy.ops.object.camera_add(location=(0,-.12,.96))
cam=bpy.context.object
cam.rotation_euler=(Vector((0,0,.17))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type,cam.data.ortho_scale,cam.data.clip_start='ORTHO',.512,.001
scene.camera=cam
scene.render.engine='CYCLES'
scene.cycles.samples=20
scene.cycles.use_denoising=True
scene.cycles.denoiser='OPTIX'
scene.cycles.denoising_use_gpu=True
scene.cycles.device='GPU'
scene.render.resolution_x,scene.render.resolution_y=2048,584
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.filepath='//'+KEY+'-proof.png'
scene.render.threads_mode='FIXED'
scene.render.threads=1
scene.view_settings.view_transform='AgX'
scene.view_settings.exposure=-.22
scene.view_settings.look='AgX - Medium High Contrast'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/(KEY+'-proof.blend')),compress=True)
if '--render' in sys.argv:
    prefs=bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type='OPTIX'
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use=dev.type=='OPTIX'
    report['gpu']=[dev.name for dev in prefs.devices if dev.use]
    assert report['gpu']
    print('OptiX',report['gpu'],flush=True)
    bpy.ops.render.render(write_still=True)
(OUT/'checks.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf8',newline='\n')
