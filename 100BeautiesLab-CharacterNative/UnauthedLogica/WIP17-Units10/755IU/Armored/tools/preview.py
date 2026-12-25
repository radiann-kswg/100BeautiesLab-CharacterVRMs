import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import *
from read import Model
start()
x=Model()
s=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type='OPTIX'
prefs.refresh_devices()
for d in prefs.devices:d.use=d.type=='OPTIX' and '5060 Ti' in d.name
devices=[d.name for d in prefs.devices if d.use]
assert devices
print('OPTIX GPU ONLY',devices,flush=True)
s.render.engine='CYCLES'
s.cycles.device='GPU'
s.cycles.samples=36
s.cycles.max_bounces=4
s.cycles.transparent_max_bounces=60
s.cycles.use_denoising=True
s.cycles.denoiser='OPTIX'
s.render.use_persistent_data=True
s.render.image_settings.file_format='PNG'
s.render.resolution_percentage=100
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Studio')
s.world.use_nodes=True
bg=s.world.node_tree.nodes['Background'].inputs
bg[0].default_value=(.65,.77,1,1);bg[1].default_value=.55
for pos,power,size,color in [((-3,-4,6),530,4,(1,.94,.87)),((4,-1,3),305,3,(.78,.87,1)),((1,4,4),540,3,(.87,.95,1)),((-4,1,2),220,3,(.78,.87,1))]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    light=bpy.context.object
    light.data.energy=power;light.data.color=color;light.data.size=size
    light.rotation_euler=(Z*.75-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=200)
plane=bpy.context.object
floor=bpy.data.materials.new('Ground')
floor.use_nodes=True
floor.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.095,.135,.186,1)
plane.data.materials.append(floor)
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
texfile=scratch/'readback.png'
texfile.write_bytes(x.image)
tex=bpy.data.images.load(str(texfile))
colors=[]
mats=[]
for desc in x.doc['materials']:
    pbr=desc['pbrMetallicRoughness']
    base=pbr['baseColorFactor']
    mat=bpy.data.materials.new(desc['name']);mat.use_nodes=True
    nt=mat.node_tree
    bs=nt.nodes['Principled BSDF'].inputs
    toon=desc.get('extensions',{}).get('VRMC_materials_mtoon')
    if toon:
        # Diffuse approximation of MToon in Cycles. No glossy Fresnel on glass.
        assert toon['specVersion']=='1.0' and not toon['transparentWithZWrite']
        bs['Specular IOR Level'].default_value=0
        if not desc.get('doubleSided',False) and desc.get('alphaMode')=='BLEND':
            geo=nt.nodes.new('ShaderNodeNewGeometry')
            transparent=nt.nodes.new('ShaderNodeBsdfTransparent')
            mix=nt.nodes.new('ShaderNodeMixShader')
            nt.links.new(geo.outputs['Backfacing'],mix.inputs[0])
            nt.links.new(nt.nodes['Principled BSDF'].outputs[0],mix.inputs[1])
            nt.links.new(transparent.outputs[0],mix.inputs[2])
            nt.links.new(mix.outputs[0],nt.nodes['Material Output'].inputs['Surface'])
    bs['Base Color'].default_value=base
    bs['Metallic'].default_value=pbr['metallicFactor']
    bs['Roughness'].default_value=pbr['roughnessFactor']
    bs['Alpha'].default_value=base[3]
    bs['Emission Strength'].default_value=1
    if 'emissiveTexture' in desc:
        node=nt.nodes.new('ShaderNodeTexImage');node.image=tex
        mix=nt.nodes.new('ShaderNodeVectorMath');mix.operation='MULTIPLY'
        nt.links.new(node.outputs[0],mix.inputs[0]);nt.links.new(mix.outputs[0],bs['Emission Color'])
        colors.append(mix.inputs[1])
    else:colors.append(bs['Emission Color'])
    mats.append(mat)
objects=[]
for name,(bone,v,f,idx,normals,uv) in x.parts.items():
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(v.tolist(),[],f.tolist());mesh.update()
    mesh.polygons.foreach_set('use_smooth',np.ones(len(f),bool))
    mesh.normals_split_custom_set_from_vertices(normals.tolist())
    if uv is not None:
        layer=mesh.uv_layers.new()
        layer.data.foreach_set('uv',np.array(uv[f.ravel()]*[1,-1]+[0,1],'f').ravel())
    mesh.materials.append(mats[idx])
    obj=bpy.data.objects.new(name,mesh)
    s.collection.objects.link(obj)
    objects.append((obj,bone))
def view(label,clip,frame,direction,focus,scale,w,h):
    transforms=x.matrices(clip,frame)
    for obj,bone in objects:obj.matrix_world=M(transforms[bone].tolist())
    weights=x.lights['weights'][frame-1] if clip=='TurretCycle' else [0]*10
    rgba,emission=x.colors(weights)
    for mat,base,node,rgb in zip(mats,rgba,colors,emission):
        inputs=mat.node_tree.nodes['Principled BSDF'].inputs
        inputs['Base Color'].default_value=base
        inputs['Alpha'].default_value=base[3]
        node.default_value=(*rgb,1) if len(node.default_value)==4 else rgb
    q=V(direction).to_track_quat('Z','Y')
    cam.location=V(focus)+q@Z*8
    cam.rotation_euler=q.to_euler();cam.data.ortho_scale=scale
    s.render.resolution_x=w;s.render.resolution_y=h
    s.render.filepath=str(scratch/(label+'.png'))
    assert bpy.ops.render.render(write_still=True)=={'FINISHED'}

if 'detail' in sys.argv:
    s.view_settings.look='None'
    s.view_settings.view_transform='Standard'
    for digit in order:
        view('tube'+str(digit),'TurretCycle',24*(order.index(digit)+1),
             (.32,-1,.36),(0,-.408,1.115),.94,800,800)
    view('leak','TurretCycle',144,(0,-1,.18),(0,-.75,.76),.5,1200,410)
    view('plate','CoreTray',1,(0,-1,.06),(0,-1.38,.56),.46,960,350)
else:
    view('stand','CoreTray',1,(.65,-1,.62),(0,-.02,.68),3.48,1072,1100)
    view('tray','CoreTray',88,(-.58,1,.49),(0,1.19,.86),1.54,940,1100)
    view('five','TurretCycle',144,(.075,-1,.305),(0,-.59,1.01),1.52,1072,1100)
