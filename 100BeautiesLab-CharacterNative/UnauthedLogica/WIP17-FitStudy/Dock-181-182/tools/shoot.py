"""書き出した VRM を読み戻して撮る（Cycles / OptiX）。
blender -b --factory-startup -P shoot.py -- <出力の頭> <幅> <高さ> <samples> <視点> <F,F,.. または a-b>"""
import sys,json,struct
from pathlib import Path
import numpy as np,bpy
from mathutils import Matrix as M,Vector as V,Quaternion as Q
out,w,h,spp,view,fr=sys.argv[sys.argv.index('--')+1:]
src=Path(__file__).resolve().parent.parent/'7274IS181-182-Docked-WIP.vrm'
raw=src.read_bytes();n=struct.unpack_from('<I',raw,12)[0];d=json.loads(raw[20:20+n]);off=28+n
def get(i):
    a=d['accessors'][i];k={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[a['type']]
    return np.frombuffer(raw,{5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']],a['count']*k,off+d['bufferViews'][a['bufferView']]['byteOffset']).reshape(-1,k)
C=M(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
pf=bpy.context.preferences.addons['cycles'].preferences;pf.compute_device_type='OPTIX';pf.refresh_devices()
for x in pf.devices:x.use=x.type=='OPTIX'
assert any(x.use for x in pf.devices)
s.render.engine='CYCLES';s.cycles.device='GPU';s.cycles.samples=int(spp);s.cycles.max_bounces=4;s.cycles.use_denoising=True;s.cycles.denoiser='OPTIX';s.render.use_persistent_data=True
s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('w');s.world.use_nodes=True;bg=s.world.node_tree.nodes['Background'].inputs;bg[0].default_value=(.65,.77,1,1);bg[1].default_value=.6
for p,e,z,c in [((-3.5,-4.5,6),700,4,(1,.94,.87)),((4.5,-1,3.5),420,3,(.78,.87,1)),((1.5,5,4.5),760,3,(.87,.95,1)),((-4.5,2,2.5),340,3,(.78,.87,1))]:
    bpy.ops.object.light_add(type='AREA',location=p);l=bpy.context.object;l.data.energy=e;l.data.size=z;l.data.color=c;l.rotation_euler=(V((0,.3,.8))-l.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.mesh.primitive_plane_add(size=200);g=bpy.data.materials.new('g');g.use_nodes=True;g.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.095,.135,.186,1);bpy.context.object.data.materials.append(g)
mats=[]
for x in d['materials']:
    m=bpy.data.materials.new(x['name']);m.use_nodes=True;b=m.node_tree.nodes['Principled BSDF'].inputs;p=x['pbrMetallicRoughness'];b['Base Color'].default_value=p['baseColorFactor'];b['Metallic'].default_value=p['metallicFactor'];b['Roughness'].default_value=p['roughnessFactor'];b['Alpha'].default_value=p['baseColorFactor'][3]
    b['Emission Color'].default_value=(*x.get('emissiveFactor',[0,0,0]),1);b['Emission Strength'].default_value=1;mats.append(m)
nodes=d['nodes'];par={c:i for i,x in enumerate(nodes) for c in x.get('children',[])};sk=d['skins'][0];ib={j:M(m.reshape(4,4).T.tolist()) for j,m in zip(sk['joints'],get(sk['inverseBindMatrices']))};obs=[]
for x in nodes:
    if 'mesh' not in x:continue
    p,=d['meshes'][x['mesh']]['primitives'];a=p['attributes'];me=bpy.data.meshes.new(x['name']);me.from_pydata((get(a['POSITION'])[:,[0,2,1]]*[1,-1,1]).tolist(),[],get(p['indices']).reshape(-1,3).tolist());me.update()
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),bool));me.normals_split_custom_set_from_vertices((get(a['NORMAL'])[:,[0,2,1]]*[1,-1,1]).tolist());me.materials.append(mats[p['material']])
    o=bpy.data.objects.new(x['name'],me);s.collection.objects.link(o);obs.append((o,sk['joints'][get(a['JOINTS_0'])[0,0]]))
an=d['animations'][0];tr={(c['target']['node'],c['target']['path']):get(an['samplers'][c['sampler']]['output']) for c in an['channels']}
bpy.ops.object.camera_add();cam=s.camera=bpy.context.object;cam.data.type='ORTHO'
VIEW={'front':((.55,-1,.28),(0,.30,.82),2.55),'rear':((-.95,1,.42),(0,.35,.82),2.6),'side':((1,0,.06),(0,.55,.80),2.75),'face':((0,-1,.05),(0,0,.9),2.5),'top':((0,-.01,1),(0,.35,.8),2.7),'film':((1,-.62,.36),(0,.60,.78),3.3),'low':((-.75,1,-.02),(0,.32,.62),1.3)}
dr,fo,sc=VIEW[view];q=V(dr).to_track_quat('Z','Y');cam.location=V(fo)+q@V((0,0,9));cam.rotation_euler=q.to_euler();cam.data.ortho_scale=sc
s.render.resolution_x=int(w);s.render.resolution_y=int(h);s.render.resolution_percentage=100
fs=range(*(lambda a,b:(int(a),int(b)+1))(*fr.split('-'))) if '-' in fr else [int(v) for v in fr.split(',')]
for f in fs:
    W={}
    for j in sk['joints']:
        t=tr[j,'translation'][f-1] if (j,'translation') in tr else nodes[j]['translation'];r=tr[j,'rotation'][f-1] if (j,'rotation') in tr else (0,0,0,1)
        W[j]=(W[par[j]] if j in par else M.Identity(4))@M.LocRotScale(V([float(v) for v in t]),Q((float(r[3]),*map(float,r[:3]))),None)
    for o,j in obs:o.matrix_world=C@W[j]@ib[j]@C.transposed()
    s.render.filepath=f'{out}{view}_{f:03d}.png';bpy.ops.render.render(write_still=True)
