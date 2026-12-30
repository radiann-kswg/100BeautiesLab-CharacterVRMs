"""Use the verified e8f953cb plate mesh, retaining the production object's transform and materials."""
import sys, json, hashlib, runpy
from pathlib import Path
import bpy, bmesh
from mathutils.bvhtree import BVHTree
from mathutils import Vector
sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
proof = root/'Stamp/TeapotBerry-Computing-proof.blend'
tri = root/'Stamp/TeapotBerry-Computing-triangles.json'
spec = json.loads((root/'Stamp/checks.json').read_bytes())
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def surface(me):
    return BVHTree.FromPolygons([v.co[:] for v in me.vertices], [f.vertices[:] for f in me.loop_triangles], all_triangles=True)

def hit(tree, x, y):
    p, _, i, _ = tree.ray_cast((x,y,180), (0,0,-1),25)
    assert p is not None
    return p.z, i

def validate(old, plate, label, num):
    me = plate.data
    assert plate.parent == label.parent and plate.parent.type == 'EMPTY'
    assert me.materials[1] == label.data.materials[0]
    bm = bmesh.new()
    bm.from_mesh(me)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges)
    assert all(f.calc_area()>0 for f in bm.faces)
    volume = bm.calc_volume(signed=True)
    assert volume > 0
    bm.free()
    gap = min(v.co.y for v in label.data.vertices) + 16.5
    assert abs(gap - spec['plates'][num]['numberGap_mm']) < .0001
    new = surface(me)
    depths = []
    for face in json.loads(tri.read_bytes()):
        x,y = sum(map(Vector,face),Vector((0,0))) * 7
        y -= 27
        z,i = hit(new,x,y)
        assert me.loop_triangles[i].material_index == 1
        depths.append(hit(old,x,y)[0]-z)
    assert len(depths)==308 and max(abs(d-.32) for d in depths)<.0001
    for sx,sy in [(106,213),(241,230),(279,200),(200,311),(271,325),(280,239),
                  (347,293),(353,244),(431,246),(244,125),(246,362)]:
        x,y=(sx-248.43)*21/221.504,(248.549-sy)*21/221.504-27
        assert abs(hit(new,x,y)[0]-hit(old,x,y)[0])<.0001
    return dict(bone=plate.parent.name,plate=plate.name,label=label.name,material=me.materials[1].name,
                numberGapMm=gap,depthMm=[min(depths),max(depths)],centroids=len(depths),
                uncutProbes=11,volumeMm3=volume,openEdges=0,invertedEdges=0,zeroAreaFaces=0)

def build(num):
    unit = '72IUS'+num
    orig = root/'Normal'/unit
    src = orig/(unit+'.blend')
    dest = root/'Normal/r02'/unit
    dest.mkdir(parents=True, exist_ok=True)
    path = dest/src.name
    bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False)
    plate, = [o for o in bpy.context.scene.objects if o.name.endswith('Crown disc')]
    label = bpy.context.scene.objects[plate.name.replace('Crown disc',num)]
    pname,lname = plate.name,label.name
    old = surface(plate.data)
    with bpy.data.libraries.load(str(proof),link=False) as (available, requested):
        key = unit+' Crown disc'
        assert key in available.objects, available.objects
        requested.objects = [key]
    donor, = requested.objects
    mesh = donor.data
    assert len(mesh.materials)==len(plate.data.materials)==2
    for i,mat in enumerate(plate.data.materials):
        mesh.materials[i]=mat
    prior = plate.data
    plate.data = mesh
    bpy.data.objects.remove(donor, do_unlink=True)
    assert not prior.users
    bpy.data.meshes.remove(prior)
    bpy.context.preferences.filepaths.save_version=0
    bpy.context.preferences.filepaths.file_preview_type='NONE'
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    sc = bpy.context.scene
    audit = validate(old,sc.objects[pname],sc.objects[lname],num)
    audit.update(source=sha(src),proof=sha(proof),blend=sha(path),centerMm=[0,-27],heightMm=21)
    (dest/'stamp.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print('STAMP',num,audit,flush=True)
    scripts = root/'Normal/72IUS6264' if num.startswith('6') else orig
    sys.path.insert(0,str(scripts))
    inspect = 'inspection.py' if num.startswith('6') else 'inspect'+num+'.py'
    runpy.run_path(str(scripts/inspect))['check'](dest)
    report=json.loads((dest/'inspection.json').read_bytes())
    assert not any(report[k] for k in ('edge_or_volume_issues','moving_hits','possible_containment'))
    assert report['triangles']<=300000 and report['tested_frames']==sc.frame_end
    # The original two support scripts use their own directory for both I/O paths.
    support = scripts/'supports.py'
    exec(compile(support.read_bytes(),str(support),'exec'),{'__file__':str(dest/support.name),'__name__':'__main__'})
    assert not json.loads((dest/'supports.json').read_bytes())['above_3']
    sys.path.pop(0)

assert sha(tri)==spec['triangles']
if __name__=='__main__':
    assert sha(proof)=='a1abe3441647faa225c2431ba0d002aedd3d6508cb66fb0dafeaec26b2d28459'
    for n,r in spec['plates'].items():
        assert sha(root/f'Normal/72IUS{n}/72IUS{n}.blend')==r['source']
    for n in sys.argv[sys.argv.index('--')+1:]:
        build(n)
