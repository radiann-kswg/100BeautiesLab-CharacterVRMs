"""Keep the rig and animation of the r3 file and rebuild only selected geometry."""
import sys,json,bpy
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ports_blend import read,compare,unpack,renew,digest,File,out,tag,r3

def transfer(n):
    name=tag(n)
    folder=out.parent/'Supports/82/BaseA' if n=='82' else out/name
    base=next((r3/'Axis'/name).glob('*.vrm'))
    src=next((r3/'Blender/Axis'/name).glob('*.blend'))
    info=json.loads((folder/'faces.json').read_bytes())
    vrm=folder/base.name
    assert digest(base)==info['source'] and digest(vrm)==info['output']
    original,model=File(base),File(vrm)
    scene,rig=read(src)
    before=compare(scene,rig,original)
    changed=json.loads((out.parents[5]/'.cache/stance-selected/faces'/(n+'.json')).read_bytes())
    for key in info.get('alignedPitch',[]):
        changed[key]=json.loads(scene.objects[key]['parts'])
    assert sorted(changed)==sorted(info['changed'])
    dst=folder/src.name
    if not dst.exists():
        for i,node in enumerate(model.nodes):
            if 'mesh' not in node or node['name'] not in changed:continue
            key,mat,points=unpack(model,node)
            obj=scene.objects[original.nodes[i]['name']]
            obj.name=node['name']
            renew(obj,key,mat,points,changed.pop(node['name']))
        assert not changed
        compare(scene,rig,model)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(dst),compress=True,relative_remap=True)
    scene,rig=read(dst)
    after=compare(scene,rig,model)
    assert after['actions']==before['actions'] and after['triangles']==info['triangles']
    result=dict(model=name,blender=bpy.app.version_string,sourceBlend=digest(src),
                vrm=digest(vrm),blend=digest(dst),**after)
    (folder/'check.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print('Verified',n,after,flush=True)

for n in sys.argv[sys.argv.index('--')+1:]:
    assert n in ('82','225')
    transfer(n)
