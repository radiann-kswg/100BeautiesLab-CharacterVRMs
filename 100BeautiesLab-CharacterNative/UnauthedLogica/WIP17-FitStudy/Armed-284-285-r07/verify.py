"""Read saved blend, VRM and Unity JSON independently. Does not write to the project or change either model."""
import sys,json,bpy,hashlib
import numpy as np
from pathlib import Path
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'Armed-27/Tools'))
from packet import File
hashes=json.loads((here/'hashes.json').read_text('utf8'))
assert all(hashlib.sha256((here/p).read_bytes()).hexdigest()==v for p,v in hashes['artifacts'].items())
record={}
for key in ('284','285'):
    base='7274IS'+key+'-Armored'
    path=here/(base+'-WIP.vrm')
    vrm=File(path)
    doc=vrm.doc
    ext=doc['extensions']['VRMC_vrm']
    human=ext['humanoid']['humanBones']
    assert len(human)==19 and len(vrm.skin['joints'])==25
    bpy.ops.wm.open_mainfile(filepath=str(path.with_suffix('.blend')),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    rig,=[o for o in scene.objects if o.type=='ARMATURE']
    assert len(rig.data.bones)==25
    assert scene['source']==hashes['inputs']['armed.py']
    points=[];count=0
    for m in doc['meshes']:
        p,=m['primitives']
        att=p['attributes']
        w=vrm.get(att['WEIGHTS_0'])
        assert (w[:,0]==1).all() and not w[:,1:].any()
        v=vrm.get(att['POSITION'])
        normals=vrm.get(att['NORMAL'])
        assert np.isfinite(v).all() and np.allclose(np.linalg.norm(normals,axis=1),1,atol=.001)
        points.append(v)
        count+=vrm.get(p['indices']).size//3
        obj=scene.objects[m['name']]
        assert len(obj.data.polygons)==vrm.get(p['indices']).size//3
        j,=np.unique(vrm.get(att['JOINTS_0'])[:,0])
        assert obj.vertex_groups[0].name==vrm.nodes[vrm.joints[j]]['name']
    track=json.loads((here/(base+'-tray.json')).read_text('utf8'))
    assert track['frames']==205 and track['fps']==24 and len(track['tracks'])==4
    anim,=doc['animations']
    err=0
    for ch,js in zip(anim['channels'],track['tracks'],strict=True):
        i=ch['target']['node']
        k=vrm.nodes[i]['name']
        assert js['bone']==k
        rot=js['rotation']
        raw=vrm.get(anim['samplers'][ch['sampler']]['output'])
        assert np.max(np.abs(np.array(js['data']).reshape(raw.shape)-raw*([1,-1,-1,1] if rot else [-1,1,1])))<1e-6
        assert np.allclose(raw,raw[::-1],atol=1e-6)
        for f,vals in enumerate(raw,1):
            scene.frame_set(f)
            b=rig.pose.bones[k]
            if rot:
                q=b.rotation_quaternion
                ref=[q.x,q.z,-q.y,q.w]
            else:
                t=b.location
                ref=np.array([t.x,t.z,-t.y])+vrm.nodes[i]['translation']
            err=max(err,float(np.max(np.abs(ref-vals))))
    assert err<1e-5
    dims=np.ptp(np.vstack(points),axis=0)[[0,2,1]].astype(float)*1000
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.preferences.addon_enable(module='bl_ext.blender_org.vrm')=={'FINISHED'}
    assert bpy.ops.import_scene.vrm(filepath=str(path),extract_textures_into_folder=False)=={'FINISHED'}
    arm,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    ext=arm.data.vrm_addon_extension
    hb=ext.vrm1.humanoid.human_bones.human_bone_name_to_human_bone()
    mapping={k.value:v.node.bone_name for k,v in hb.items() if v.node.bone_name}
    assert ext.spec_version=='1.0' and len(set(mapping.values()))==19
    toon=[m.name for m in bpy.data.materials if m.vrm_addon_extension.mtoon1.enabled]
    assert toon
    n=sum(o.type=='MESH' for o in bpy.context.scene.objects)
    assert n==len(doc['meshes'])
    record[key]=dict(blender=bpy.app.version_string,version=ext.spec_version,mm=dims.round(3).tolist(),meshes=n,
        triangles=count,bones=len(arm.data.bones),human=len(mapping),mtoon=toon,frames=205,channels=4,maxTrackError=err)
    print('CHECK',key,record[key],flush=True)
(here/'checks.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
