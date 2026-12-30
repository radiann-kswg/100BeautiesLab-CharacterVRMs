import bpy,hashlib,json
from pathlib import Path
D=Path(__file__).resolve().parent
def signature():
    sc=bpy.context.scene
    meshes={o.name:hashlib.sha256(repr(([v.co[:] for v in o.data.vertices],[p.vertices[:] for p in o.data.polygons])).encode()).hexdigest() for o in sc.objects if o.type=='MESH'}
    motion=hashlib.sha256()
    for i in range(1,206):
        sc.frame_set(i)
        motion.update(repr(sorted((o.name,tuple(tuple(row) for row in o.matrix_world)) for o in sc.objects if o.type=='EMPTY')).encode())
    return meshes,motion.hexdigest()
old=D/'pre-recess.blend'
bpy.ops.wm.open_mainfile(filepath=str(old))
before,m=signature()
bpy.ops.wm.open_mainfile(filepath=str(D/'72IUS8214.blend'))
after,n=signature()
changed=sorted(k for k in set(before)|set(after) if before.get(k)!=after.get(k))
out=dict(before_sha256=hashlib.sha256(old.read_bytes()).hexdigest(),after_sha256=hashlib.sha256((D/'72IUS8214.blend').read_bytes()).hexdigest(),same_motion=m==n,changed=changed,unchanged=len(before)-len(changed))
print('COMPARE',out,flush=True)
(D/'changes.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding='utf8')
