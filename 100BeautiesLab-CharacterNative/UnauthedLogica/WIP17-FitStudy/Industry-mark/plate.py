"""Run in Blender on the WIP17 four-unit blockout, saving a separate study."""
from pathlib import Path
import bpy,bmesh,json,sys,hashlib
from mathutils import Vector as V
from math import radians,sin,cos
here=Path(__file__).resolve().parent
work=Path(sys.argv[sys.argv.index('--')+1]).resolve()
spec=json.loads((work/'recess.json').read_text())
sc=bpy.context.scene
sc.render.engine='CYCLES'
source=Path(bpy.data.filepath)
assert source.name=='armed.blend' and sc.unit_settings.scale_length<.0011
bpy.context.preferences.filepaths.save_version=0
gpu=bpy.context.preferences.addons['cycles'].preferences
gpu.compute_device_type='OPTIX'
gpu.refresh_devices()
for d in gpu.devices:
    d.use=d.type=='OPTIX' and '5060 Ti' in d.name
devices=[d.name for d in gpu.devices if d.use]
assert devices
print('OPTIX:',devices,flush=True)
sc.cycles.device='GPU'
sc.cycles.samples=24
sc.cycles.max_bounces=4
sc.cycles.use_denoising=True
sc.cycles.denoiser='OPTIX'
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.film_transparent=False
sc.world.color=(.445,.515,.60)
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
def mat(name,rgb,metal,rough):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*rgb,1)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF').inputs
    p['Base Color'].default_value=m.diffuse_color
    p['Metallic'].default_value=metal
    p['Roughness'].default_value=rough
    return m
oxide=mat('Stamp | dark oxide',(.027,.032,.039),.20,.53)
cut=mat('Stamp | milled edge',(.335,.305,.265),.58,.35)
brass=bpy.data.materials['Input']
report={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'mark_sha256':hashlib.sha256((here.parent/'Maker-logo/LogicheskiyRomantica_Industry.svg').read_bytes()).hexdigest(),
        'GPU':devices,'test_width_mm':118,'panels':{}}
def verify(me):
    assert not me.validate(verbose=True)
    bm=bmesh.new();bm.from_mesh(me)
    assert all(e.is_contiguous and e.is_manifold for e in bm.edges)
    assert all(v.is_manifold for v in bm.verts)
    assert len(bm.verts)-len(bm.edges)+len(bm.faces)==2
    assert bm.calc_volume(signed=True)>0
    assert min(f.calc_area() for f in bm.faces)>0
    vol=bm.calc_volume()
    bm.free()
    return vol
def make(o,n):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    original=ev.data
    starting_vol=verify(original)
    front,=[f for f in original.polygons if f.normal.y<-.99999]
    verts=[tuple(v.co) for v in original.vertices]
    right=front.center.x>0
    key=n+('+' if right else '-')
    attached={(round(verts[k][0],2),round(verts[k][2],2)):k for k in front.vertices}
    face_y=front.center.y
    faces=[list(f.vertices) for f in original.polygons if f.index!=front.index]
    material=[0]*len(faces)
    unique={}
    def vertex(pt):
        x,y,z=pt
        fv=(round(x,2),round(z,2))
        if y==0 and fv in attached:return attached[fv]
        coord=(x,y+face_y,z)
        if coord not in unique:
            unique[coord]=len(verts)
            verts.append(coord)
        return unique[coord]
    tris,gap=spec['panels'][key]
    for matidx,tri in tris:
        faces.append([vertex(q) for q in tri])
        material.append(matidx)
    me=bpy.data.meshes.new('Stamp '+key)
    me.from_pydata(verts,[],faces)
    for m in [original.materials[0],oxide,cut,brass]:me.materials.append(m)
    for f,v in zip(me.polygons,material):f.material_index=v
    me.update()
    vol=verify(me)
    assert vol<starting_vol
    o.modifiers.clear()
    o.data=me
    o.name=n+(' | ЛР + АМ-ЛГ 7274ИС'+n if right else ' | 72-74 '+n)
    o['plate_face_mm']=round(face_y,3)
    o['mark_width_mm']=118 if right else 0
    o['reference']='LogicheskiyRomantica_Industry.svg / PenchantManufacture'
    me.calc_loop_triangles()
    report['panels'][key]=dict(triangles=len(me.loop_triangles),min_border_mm=gap,removed_mm3=round(starting_vol-vol,2),closed_manifold=True)
    print(key,report['panels'][key],flush=True)
    return o
names=('181','182','381','382')
origins={}
for n in names:
    g=bpy.data.collections[n]
    group=[o for o in g.objects if 'Blank nameplate' in o.name]
    assert len(group)==2
    origins[n]=group[0].location.copy()
    for o in group:make(o,n)
    bpy.context.view_layer.update()
def pose(n,xyz,span,yaw,pitch,width,height,fn):
    for k in names:
        bpy.data.collections[k].hide_render=n!=k
    bpy.data.collections['Detail views'].hide_render=True
    cam=sc.camera
    turn=radians(yaw);up=radians(pitch)
    vec=V((sin(turn)*cos(up),-cos(turn)*cos(up),sin(up)))
    cam.rotation_euler=vec.to_track_quat('Z','Y').to_euler()
    cam.location=origins[n]+V(xyz)+vec*3600
    cam.data.ortho_scale=span
    sc.render.resolution_x=width
    sc.render.resolution_y=height
    sc.render.filepath=str(here/fn)
    bpy.context.view_layer.update()
def shoot(*args):
    pose(*args)
    bpy.ops.render.render(write_still=True)
pose('181',(0,65,145),1410,12,7,1920,1200,'181-pair.png')
sc.render.filepath='//181-pair.png'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        space=area.spaces.active
        space.region_3d.view_location=origins['181']+V((0,0,110))
        space.region_3d.view_distance=1320
        space.region_3d.view_rotation=V((.05,-1,.08)).to_track_quat('Z','Y')
        space.shading.color_type='MATERIAL'
bpy.ops.wm.save_as_mainfile(filepath=str(here/'WIP17-mark-proof.blend'),compress=True)
(here/'inspection.json').write_text(json.dumps(report,indent=2)+'\n')
shoot('181',(394,-8,102),422,21,13,1560,1040,'181-detail.png')
for n in names:
    shoot(n,(0,85,145 if n[-1]=='1' else 114),1400,12,8,1920,1200,n+'-pair.png')
