"""Match saved Blender assemblies to the delivered VRM tracks and Unity imports."""
from pathlib import Path
import bpy, numpy as np, sys,json,hashlib
sys.dont_write_bytecode=True
fit=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(fit.parent/'WIP13'))
from capture import Capture
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def checkblend(src,cap):
    bpy.ops.wm.open_mainfile(filepath=str(src),use_scripts=False,load_ui=False)
    sc=bpy.context.scene
    ar,=[o for o in sc.objects if o.type=='ARMATURE']
    mesh={o.name:o for o in sc.objects if o.type=='MESH' and not o.hide_render and not o.hide_viewport and o.data.polygons}
    assert set(mesh)==set(cap.V),(src,len(mesh),len(cap.V),list(set(mesh)^set(cap.V))[:5])
    assert all(not o.data.shape_keys and len(o.vertex_groups)==1 and o.vertex_groups[0].name==cap.nodes[cap.bind[k]]['name'] for k,o in mesh.items())
    assert (sc.frame_start,sc.frame_end,sc.render.fps)==(1,205,24)
    C=np.array(cap.conversion);err=0
    for t in (1,8,20,42,59,77,88,118,159,190,205):
        sc.frame_set(t);D=cap.mats(t-1)
        for j in set(cap.bind.values()):
            bone=ar.pose.bones[cap.nodes[j]['name']]
            actual=np.array(bone.matrix@bone.bone.matrix_local.inverted())
            err=max(err,float(np.max(abs(actual-C@D[j]@C.T))))
    return dict(blend_sha256=sha(src),blend_samples=11,blend_error=err)
unity=Path(sys.argv[sys.argv.index('--')+1]).resolve()
res={}
report=json.loads((unity/'ReleasePlay/play.json').read_text())
assert report['playMode'] and report['fps']==24 and report['videoFrames']==204
for n in ('381','382'):
    tag='7274IS'+n
    d=fit/('Pilot-'+n)/tag
    c=Capture(d)
    result=checkblend(d/(tag+'-jointed.blend'),c)
    result['mesh_count']=len(c.bind)
    assert result['blend_error']<.00001
    for end in ('-motion.json','-WIP.vrm'):
        file=tag+end
        assert sha(d/file)==sha(unity/'Assets/Units'/file)
        result[file]=sha(d/file)
    row,=[r for r in report['results'] if r['model']==tag]
    assert row['checks']==205 and row['ok'] and row['meshes']==len(c.bind)
    res[n]=result
    print(n,len(c.bind),result['blend_error'])
with Path(__file__).with_name('sources.json').open('x') as f:json.dump(res,f,indent=2)
