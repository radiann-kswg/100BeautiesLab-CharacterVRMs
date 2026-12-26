"""Comparison only, no changes to the verified VRM or the base meshes."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source import *
from study_parts import preview
start()
s=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences
device=next((a for a in sys.argv[1:-4] if a in ('OPTIX','CUDA','CPU')),'OPTIX')
if device!='CPU':
    prefs.compute_device_type=device
    prefs.refresh_devices()
    for d in prefs.devices:d.use=d.type==device
    assert any(d.use for d in prefs.devices)
    print(device,[d.name for d in prefs.devices if d.use],flush=True)
s.render.engine='CYCLES'
s.cycles.device='CPU' if device=='CPU' else 'GPU'
s.cycles.samples=24
s.cycles.max_bounces=4
s.cycles.use_denoising=True
s.cycles.denoiser='OPTIX' if device=='OPTIX' else 'OPENIMAGEDENOISE'
s.cycles.denoising_use_gpu=False
s.render.use_persistent_data=True
s.render.resolution_x=1120
s.render.resolution_y=832
s.render.resolution_percentage=100
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Studio')
s.world.use_nodes=True
bg=s.world.node_tree.nodes['Background'].inputs
bg[0].default_value=(.72,.79,.91,1);bg[1].default_value=.49
for pos,power,size,color in [((-3,-4,6),520,4,(1,.94,.87)),((4,-1,3),310,3,(.78,.87,1)),((1,4,4),540,3,(.87,.95,1)),((-4,1,2),220,3,(.78,.87,1))]:
    bpy.ops.object.light_add(type='AREA',location=pos)
    light=bpy.context.object
    light.data.energy=power;light.data.color=color;light.data.size=size
    light.rotation_euler=(Z*.85-light.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add()
cam=bpy.context.object;s.camera=cam;cam.data.type='ORTHO'
direction,target,span={'124':((.75,-1,.33),(.388,-.1,.83),.97),
                       '189':((.35,-1,.24),(0,-.29,1.035),1.06),
                       '225':((.79,-1,.47),(.01,-.31,1.21),1.29)}[unit]
q=V(direction).to_track_quat('Z','Y')
cam.location=V(target)+q@Z*5;cam.rotation_euler=q.to_euler();cam.data.ortho_scale=span
folder=tools.parent/'Study'
folder.mkdir(exist_ok=True)
doc,read=decode(path('WIP.vrm'))
mats={}
for d in doc['materials']:
    m=bpy.data.materials.new(d['name'])
    m.use_nodes=True
    inp=m.node_tree.nodes.get('Principled BSDF').inputs
    p=d['pbrMetallicRoughness']
    inp['Base Color'].default_value=p.get('baseColorFactor',[1,1,1,1])
    inp['Roughness'].default_value=p.get('roughnessFactor',1)
    inp['Metallic'].default_value=p.get('metallicFactor',1)
    inp['Emission Color'].default_value=(*d.get('emissiveFactor',[0]*3),1)
    inp['Emission Strength'].default_value=1
    mats[d['name'][3:]]=m
def obj(label,mat,v,f):
    mesh=bpy.data.meshes.new(label);mesh.from_pydata(v,[],f);mesh.update()
    o=bpy.data.objects.new(label,mesh)
    s.collection.objects.link(o);mesh.materials.append(mats[mat])
    return mesh
for model0 in doc['meshes']:
    p,=model0['primitives'];a=p['attributes']
    def xyz(k):return (read(a[k])[:,[0,2,1]]*[1,-1,1]).tolist()
    me=obj(model0['name'],doc['materials'][p['material']]['name'][3:],xyz('POSITION'),read(p['indices']).reshape(-1,3).tolist())
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool))
    me.normals_split_custom_set_from_vertices(xyz('NORMAL'))
def render(k):
    s.render.filepath=str(folder/(unit+'-'+k+'.png'))
    bpy.ops.render.render(write_still=True)
render('A')
for name,metal,rough in [('Armor',0,.42),('Frame',.9,.34),('Plate',0,.48),('Steel',.92,.27),('Input',.88,.32),('Rubber',0,.72)]:
    if name not in mats:continue
    bs=mats[name].node_tree.nodes['Principled BSDF'].inputs
    bs['Metallic'].default_value=metal;bs['Roughness'].default_value=rough
def add(key,m,label,v,f):obj('Study '+key+' '+label,m,(np.array(v)*.001).tolist(),f)
preview(add)
render('B')
