"""Reopen all native files and compare rigid bindings and sampled world poses with exported VRMs."""
import bpy,sys,json,numpy as np,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'WIP13'))
from capture import Capture
rows=[]
for folder in sorted(p.parent for p in Path('series14').rglob('*-WIP.vrm')):
    file=folder/(folder.name+'-WIP.blend')
    bpy.ops.wm.open_mainfile(filepath=str(file.resolve()),use_scripts=False)
    s=bpy.context.scene
    rig=next(o for o in s.objects if o.type=='ARMATURE')
    x=Capture(folder)
    objs={o.name:o for o in s.objects if o.type=='MESH'}
    assert set(x.bind)==set(objs)
    assert all(len(o.vertex_groups)==1 and o.vertex_groups[0].name==x.nodes[x.bind[k]]['name'] for k,o in objs.items())
    assert all(not o.data.shape_keys for o in objs.values())
    armed='Armored' in folder.name
    assert s.frame_end==205 and s.render.fps==24
    if armed:
        assert not any(k.startswith('LTI_') for k in objs)
        assert any(k.startswith('Core_LTI_V2_') for k in objs)
    assert not any('Pivot' in b.name for b in rig.data.bones)
    C=np.array(x.conversion)
    err=0
    for f in [1,42,77,81,85,88,121,129,205]:
        s.frame_set(f)
        for i,m in x.mats(f-1).items():
            name=x.nodes[i]['name']
            if i not in x.bind.values():continue
            b=rig.pose.bones[name]
            measured=np.array(b.matrix@b.bone.matrix_local.inverted())
            err=max(err,float(abs(measured-C@m@C.T).max()))
    print(folder.name,rig.animation_data.action.name,len(objs),err,flush=True)
    assert err<.00001
    rows.append(dict(file=file.name,meshes=len(objs),max_matrix_error=err,action=rig.animation_data.action.name,sha256=hashlib.sha256(file.read_bytes()).hexdigest(),vrm_sha256=x.source))
assert len(rows)==26
Path('blend-check.json').write_text(json.dumps(rows,indent=2)+'\n')
