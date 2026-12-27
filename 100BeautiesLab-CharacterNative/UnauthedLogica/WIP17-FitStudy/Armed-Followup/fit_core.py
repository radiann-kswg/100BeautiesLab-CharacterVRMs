"""Blender 5.3.1, factory startup. Take the F1 geometry from Normal-35 at 1:1."""
import sys, json, shutil
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
fit = here.parent
sys.path[:0] = [str(fit / 'Armed-27/Tools'), str(fit.parent / 'WIP13')]
from packet import File, digest
from capture import Capture, decode


def reduce_mesh(v, f, ratio):
    # Same per-piece reduction as Armed-27. Keep lettering and small pieces intact.
    pts, idx = np.unique(v.round(3), axis=0, return_inverse=True)
    faces = idx.ravel()[f]
    a, b, c = pts[faces].transpose(1, 0, 2)
    faces = faces[np.linalg.norm(np.cross(b-a,c-a), axis=1)>1e-6]
    mesh = bpy.data.meshes.new('Core')
    mesh.from_pydata(pts.tolist(), [], faces.tolist())
    mesh.update()
    obj = bpy.data.objects.new('Internal', mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.modifiers.new('Tessellation', 'DECIMATE').ratio = ratio
    m = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    m.calc_loop_triangles()
    result = np.array([p.co for p in m.vertices]), np.array([t.vertices[:] for t in m.loop_triangles])
    bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.meshes.remove(mesh)
    return result


def tree(v, f):
    return BVHTree.FromPolygons(v.tolist(), f.tolist(), all_triangles=True)


def replace(q, pr, v, f):
    # Rigid skin. Split vertices only across creases.
    attr = pr['attributes']
    joint = q.get(attr['JOINTS_0'])[0]
    tri = (v[f]*.001).astype('f')
    a,b,c = tri.astype(float).transpose(1,0,2)
    n = np.cross(b-a,c-a)
    keep = np.linalg.norm(n,axis=1)>1e-14
    n = n[keep]
    n /= np.linalg.norm(n,axis=1,keepdims=True)
    data = np.column_stack([tri[keep].reshape(-1,3), n.round(6).repeat(3,axis=0)]).astype('f')
    unique, indices = np.unique(data, axis=0, return_inverse=True)
    count = len(unique)
    for k, value, ty in [('POSITION', unique[:,:3], 5126), ('NORMAL', unique[:,3:],5126),
                         ('WEIGHTS_0',np.tile([1.,0,0,0],(count,1)),5126),
                         ('JOINTS_0',np.tile(joint,(count,1)),5123),
                         ('indices',indices.ravel(),5125)]:
        old = pr[k] if k=='indices' else attr[k]
        acc = q.doc['accessors']
        q.put(value, ty, bounds=k=='POSITION')
        acc[old] = acc.pop()


def compact(q):
    views = q.doc['bufferViews']
    remap, buf, used = {}, bytearray(), []
    assert not q.doc.get('images')
    for a in q.doc['accessors']:
        key = a['bufferView']
        if key not in remap:
            remap[key] = len(used)
            v = views[key]
            i = v.get('byteOffset',0)
            buf.extend(bytes(-len(buf)%4))
            used.append(dict(v,byteOffset=len(buf)))
            buf.extend(q.bin[i:i+v['byteLength']])
        a['bufferView'] = remap[key]
    q.doc['bufferViews'] = used
    q.bin = buf


def build(n):
    tag = '7274IS'+n
    folder = fit / 'Armed-27-r3/Stance/Selected' / tag
    src = folder / (tag+'-Armored-WIP.vrm')
    normal = fit / 'Normal-35/Models' / tag / (tag+'-WIP.vrm')
    dst = here / tag
    dst.mkdir(exist_ok=True)
    model = File(src)
    center = np.linalg.inv(model.get(model.skin['inverseBindMatrices'])[model.joints.index(model.lut['Core'])].reshape(4,4).T)[:3,3].astype(float)*1000
    cap = Capture(normal.parent)
    doc, _ = decode(normal)
    mats = cap.mats(0)
    pieces = []
    for x in doc['nodes']:
        if 'mesh' not in x:
            continue
        name = x['name']
        p, = doc['meshes'][x['mesh']]['primitives']
        mat = doc['materials'][p['material']]['name']
        a = mats[cap.bind[name]]
        v = (cap.V[name] @ a[:3,:3].T+a[:3,3])*1000-[0,174.7,0]
        f = np.asarray(cap.F[name])
        reduce = len(f)>450 and not any(k in name for k in ('LTI','Brand','Stamp','Mark','Logo','Display'))
        pieces.append((mat,v,f,reduce))
    old = {x['name']:model.doc['meshes'][x['mesh']]['primitives'][0] for x in model.nodes if 'mesh' in x}
    exterior = sum(len(model.get(pr['indices']))//3 for key,pr in old.items() if not key.startswith('Core Core '))
    ratio = min(1.,1+(248700-exterior-sum(len(f) for _,_,f,_ in pieces))/sum(len(f) for _,_,f,r in pieces if r))
    print(tag,ratio,flush=True)
    groups, spans = {}, {}
    for name,(mat,v,f,r) in zip(cap.V,pieces):
        if r:
            v,f = reduce_mesh(v,f,ratio)
        part = v[f]
        a,b,c = ((part+center)*.001).astype('f').astype(float).transpose(1,0,2)
        count = int((np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-14).sum())
        rows = spans.setdefault('Core Core '+mat,[])
        if count:
            rows.append([name, sum(row[2] for row in rows), count])
        groups.setdefault(mat,[]).append(part)
    pts = np.vstack([t for sub in groups.values() for t in sub]).reshape(-1,3)
    radius = float(np.linalg.norm(pts,axis=1).max())
    assert 174<radius<=175, radius
    assert {'Core Core '+m for m in groups}=={k for k in old if k.startswith('Core Core ')}
    for mat, parts in groups.items():
        v = np.vstack(parts).reshape(-1,3)+center
        replace(model, old['Core Core '+mat], v, np.arange(len(v)).reshape(-1,3))
    # Resize only the three original pad cylinders; preserve both rails.
    body = tree(pts, np.arange(len(pts)).reshape(-1,3))
    pr = old['Tray Frame']
    v = model.get(pr['attributes']['POSITION']).astype(float)*1000-center
    faces = model.get(pr['indices']).reshape(-1,3)
    seats = []
    for x,z in [(-75,45),(75,45),(0,-83)]:
        mask = np.linalg.norm(v[:,[0,2]]-[x,z],axis=1)<12.1
        top = mask & (v[:,1]>-176)
        assert mask.sum()==64 and top.sum()==32
        ix = faces[mask[faces].all(1)]
        def hits(y):
            v[top,1] = y
            return bool(body.overlap(tree(v, ix)))
        lo, hi = -175.,-60.
        assert not hits(lo) and hits(hi)
        for _ in range(21):
            mid = (hi+lo)*.5
            if hits(mid):
                hi = mid
            else:
                lo = mid
        assert not hits(lo-.04)
        seats.append([x,z,round(lo-.04,5),round(hi-lo+.04,6)])
    replace(model,pr,v+center,faces)
    compact(model)
    target = dst / src.name
    if target.exists():
        oldsha = digest(target)
        tmp = dst / (target.name+'.tmp')
        model.write(tmp)
        assert oldsha == digest(tmp), 'Different VRM already present'
        tmp.unlink()
    else:
        model.write(target)
    for path in folder.glob('*-Armored-*.json'):
        shutil.copyfile(path, dst/path.name)
    q = File(target)
    count = sum(len(q.get(p['indices']))//3 for obj in q.doc['meshes'] for p in obj['primitives'])
    assert count<=250000
    result = dict(selected=digest(src), normal35=digest(normal), candidate=digest(target),
                  radiusMm=radius, centerMm=center.tolist(), triangles=count, sourcePieces=len(pieces),
                  decimation=ratio, seatsXZHeightGapMm=seats)
    print(result,flush=True)
    (dst/'fit.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    sys.path.insert(0,str(folder.parent/'tools'))
    from ports_blend import read, compare, unpack, renew
    original = next(folder.glob('*-jointed.blend'))
    editable = dst/original.name
    if not editable.exists():
        scene, rig = read(original)
        compare(scene,rig,File(src))
        spans['Tray Frame'] = json.loads(scene.objects['Tray Frame']['parts'])
        for nd in q.nodes:
            key = nd['name']
            if key in spans:
                renew(scene.objects[key],*unpack(q,nd),spans[key])
        bpy.context.view_layer.update()
        compare(scene,rig,q)
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(editable),compress=True,relative_remap=True)
    scene,rig = read(editable)
    proof = dict(source=digest(original),candidate=digest(target),blend=digest(editable),**compare(scene,rig,q))
    (dst/'blend-proof.json').write_text(json.dumps(proof,indent=2)+'\n',encoding='utf8')


for unit in sys.argv[sys.argv.index('--')+1:]:
    build(unit)
