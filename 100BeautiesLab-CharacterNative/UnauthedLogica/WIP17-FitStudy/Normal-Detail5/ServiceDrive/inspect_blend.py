import bpy,sys,hashlib,json
import numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent
tmp=Path.cwd()/'.cache/service-drive/edit'
for n in sys.argv[sys.argv.index('--')+1:]:
    tag='7274IS'+n
    path=here/'Blender'/(tag+'-Service.blend')
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    meshes=[o for o in scene.objects if o.type=='MESH']
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    act=rig.animation_data
    rec=dict(sha=scene['source_sha256'],blend=hashlib.sha256(path.read_bytes()).hexdigest(),bones=len(rig.data.bones),
             objects=len(meshes),actions={a.name:list(a.frame_range) for a in bpy.data.actions},active=act.action.name)
    assert rec['sha']==hashlib.sha256((here/'Models'/tag/(tag+'-WIP.vrm')).read_bytes()).hexdigest()
    assert rec['active']=='CoreDeploy' and scene.render.fps==24
    free=[o for o in meshes if not any(md.type=='ARMATURE' and md.object==rig for md in o.modifiers)]
    print('UNBOUND',len(free),[o.name for o in free[:6]])
    assert all(o.name=='Icosphere' and o.hide_render for o in free)
    meshes=[o for o in meshes if o not in free]
    rec['objects']=len(meshes)
    assert len(meshes)>300
    print('INFOCHECK',n,rec['actions'],meshes[0].name,flush=True)
    samples={}
    for clip,frames in [('CoreDeploy',[1,5,22,43,64,88,118,162,205]),('CoreRest',[1,13]),('CoreBalance',[1,25]),('CoreForward',[1,60,151,211]),('CoreReverse',[1,60,151,211])]:
        act.action=bpy.data.actions[clip]
        act.action_slot=act.action.slots[0]
        for f in frames:
            scene.frame_set(f)
            dg=bpy.context.evaluated_depsgraph_get()
            boxes={}
            for o in meshes:
                obj=o.evaluated_get(dg)
                v=np.empty(len(obj.data.vertices)*3,'f4')
                obj.data.vertices.foreach_get('co',v)
                q=np.array(obj.matrix_world)
                v=(v.reshape(-1,3)@q[:3,:3].T+q[:3,3])*1000
                pts=v[:,[0,2,1]]*[1,1,-1]
                boxes[o.name]=np.r_[pts.min(0),pts.max(0)].round(6).tolist()
            samples[clip+'_'+str(f)]=boxes
    (tmp/(n+'.json')).write_text(json.dumps(samples))
    rec['frames']=list(samples)
    (here/'Blender'/(tag+'.json')).write_text(json.dumps(rec,indent=2)+'\n')
    print('BOUNDS',n,[(k,round(min(v[1] for v in samples[k].values()),3),round(max(v[4] for v in samples[k].values()),3)) for k in ['CoreDeploy_1','CoreDeploy_43','CoreDeploy_88','CoreDeploy_205']],flush=True)
