import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import *
from read import Model
start()
x=Model()
render_dir=scratch/hashlib.sha256(path('WIP.vrm').read_bytes()).hexdigest()[:16]
render_dir.mkdir(exist_ok=True)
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
s.cycles.samples=40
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
    colors.append(bs['Emission Color'])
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
    weights=x.lights['weights'][frame-1] if clip=='ArmsCycle' else [0]*len(lamp_keys())
    rgba,emission=x.colors(weights)
    for mat,base,node,rgb in zip(mats,rgba,colors,emission):
        inputs=mat.node_tree.nodes['Principled BSDF'].inputs
        inputs['Base Color'].default_value=base
        inputs['Alpha'].default_value=base[3]
        node.default_value=(*rgb,1) if len(node.default_value)==4 else rgb
    q=V(direction).to_track_quat('Z','Y')
    vs=np.vstack([v@transforms[b][:3,:3].T+transforms[b][:3,3] for b,v,*_ in x.parts.values()])
    local=vs@np.array(q.to_matrix())
    lo,hi=local.min(0),local.max(0)
    focus=q@V((lo+hi)*.5)
    scale=max(hi[0]-lo[0],(hi[1]-lo[1])*w/h)*1.12*max(1,h/w)
    cam.location=V(focus)+q@Z*8
    cam.rotation_euler=q.to_euler();cam.data.ortho_scale=scale
    s.render.resolution_x=w;s.render.resolution_y=h
    s.render.filepath=str(render_dir/(label+'.png'))
    assert bpy.ops.render.render(write_still=True)=={'FINISHED'}



view('stand','ArmsCycle',1,((-.48 if unit=='82' else .57),-1,.25),None,None,1180,1180)
view('back','CoreTray',1,(-.78,1,.34),None,None,1180,1180)
view('tray','CoreTray',88,(.84,1,.36),None,None,1180,1180)
