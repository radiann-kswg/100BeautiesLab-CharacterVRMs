"""Transfer only Axis additions from r3 into copies of the matching articulated sources."""
import bpy
from pathlib import Path
import json
import sys
import numpy as np

sys.dont_write_bytecode = True
work = Path(__file__).resolve().parent
axis = work.parents[1] / 'Axis'
sys.path.insert(0, str(axis))
from axis import Trim, File, digest, packet, tag, allnum


def to_blender(v):
    return v[:, [0, 2, 1]] * np.array([1., -1., 1.])


def discrepancy(a,b):
    assert a.shape == b.shape, (a.shape,b.shape)
    d = np.max(np.abs(a-b))
    assert np.isfinite(d)
    return float(d)


def read(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    rig, = [o for o in scene.objects if o.type == 'ARMATURE']
    assert scene.render.fps == 24 and scene.render.fps_base == 1
    assert rig.animation_data.action.name == 'CoreTray'
    return scene, rig


def unpack(vrm, node):
    pr, = vrm.doc['meshes'][node['mesh']]['primitives']
    attr = pr['attributes']
    j, = np.unique(vrm.get(attr['JOINTS_0'])[:,0])
    assert np.all(vrm.get(attr['WEIGHTS_0']) == [1,0,0,0])
    joint = vrm.nodes[vrm.joints[int(j)]]['name']
    mat = vrm.doc['materials'][pr['material']]['name']
    ix = vrm.get(pr['indices']).reshape(-1)
    return joint,mat,to_blender(vrm.get(attr['POSITION'])[ix])


def add(scene, rig, vrm, old, trim):
    c = bpy.data.collections.new('r3 Axis ' + tag(trim.n))
    scene.collection.children.link(c)
    c.color_tag = 'COLOR_05'
    for node in vrm.nodes[len(old.nodes):]:
        assert node['name'].startswith('Service ')
        key,mat,points = unpack(vrm,node)
        # The writer grouped parts by bone and material, emitting one corner
        # per triangle. Weld inside each closed part, never across contact faces.
        groups = trim.parts[key,mat[3:]]
        assert groups
        vv,ff,ranges = [],[],[]
        first = 0
        for i,(source,_) in enumerate(groups,1):
            p = points[first:first+len(source)]
            assert discrepancy(to_blender(source)*.001,p) < 1.e-6
            v,ix = np.unique(p,axis=0,return_inverse=True)
            faces = ix.reshape(-1,3)+len(vv)
            ranges.append([f'Axis {key} {mat[3:]} {i:02d}',len(ff),len(faces)])
            vv.extend(v.tolist())
            ff.extend(faces.tolist())
            first += len(source)
        assert first == len(points)
        mesh = bpy.data.meshes.new(node['name'])
        mesh.from_pydata(vv,[],ff)
        mesh.update()
        assert not mesh.validate(clean_customdata=False), node['name']
        mesh.materials.append(bpy.data.materials[mat])
        obj = bpy.data.objects.new(node['name'],mesh)
        obj['parts'] = json.dumps(ranges,separators=(',',':'))
        obj['area'] = key
        obj['mount'] = key
        c.objects.link(obj)
        obj.vertex_groups.new(name=key).add(range(len(vv)),1,'REPLACE')
        obj.modifiers.new('Rigid','ARMATURE').object = rig


def check_actions(vrm,rig):
    # Compare every keyed component with the original glTF animation.
    parents = {c:i for i,v in enumerate(vrm.nodes) for c in v.get('children',[])}
    bind = np.linalg.inv(vrm.get(vrm.skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1))
    max_pivot = 0.
    for i,node in enumerate(vrm.joints):
        key = vrm.nodes[node]['name']
        bone = rig.data.bones[key]
        parent = vrm.nodes[parents[node]]['name'] if node in parents else None
        assert (bone.parent.name if bone.parent else None) == parent
        max_pivot = max(max_pivot,discrepancy(to_blender(bind[i:i+1,:3,3])[0],np.asarray(bone.head_local)))
    assert len(rig.data.bones) == len(bind) and max_pivot < 1.e-6
    clips = {}
    for a in vrm.doc['animations']:
        action = bpy.data.actions[a['name']]
        curves = {(c.data_path,c.array_index): c for layer in action.layers
                  for strip in layer.strips for bag in strip.channelbags for c in bag.fcurves}
        errors = {'rotation':0.,'translation':0.}
        keys = 0
        for ch in a['channels']:
            s = a['samplers'][ch['sampler']]
            times = vrm.get(s['input']).ravel()*24+1
            data = vrm.get(s['output']).astype(float)
            node = vrm.nodes[ch['target']['node']]
            kind = ch['target']['path']
            if kind == 'rotation':
                ref = data[:,[3,0,2,1]]*[1,1,-1,1]
                prop = 'rotation_quaternion'
            else:
                assert kind == 'translation'
                ref = to_blender(data-np.asarray(node['translation']))
                prop = 'location'
            path = rig.pose.bones[node['name']].path_from_id(prop)
            for i,y in enumerate(ref.T):
                fc = curves.pop((path,i))
                arr = np.asarray([pt.co[:] for pt in fc.keyframe_points])
                assert discrepancy(times,arr[:,0]) < 5.e-5
                assert all(pt.interpolation == 'LINEAR' for pt in fc.keyframe_points)
                errors[kind] = max(errors[kind], discrepancy(y,arr[:,1]))
                keys += len(y)
        assert not curves and max(errors.values()) < 2.e-6,(a['name'],errors,len(curves))
        clips[a['name']] = dict(frames=len(times), scalarKeys=keys, maxPositionMm=errors['translation']*1000,
                                maxQuaternionComponent=errors['rotation'])
    return max_pivot*1000,clips


def compare(scene,rig,vrm):
    count = 0
    delta = 0.
    objs = {o.name:o for o in scene.objects if o.type=='MESH'}
    for node in vrm.nodes:
        if 'mesh' not in node: continue
        key,mat,points = unpack(vrm,node)
        obj = objs.pop(node['name'])
        mesh = obj.data
        assert np.allclose(obj.matrix_world,np.eye(4))
        assert len(mesh.materials) == 1 and mesh.materials[0].name == mat,(obj.name,mat)
        assert len(obj.vertex_groups)==1 and obj.vertex_groups[0].name==key
        assert len(obj.modifiers)==1 and obj.modifiers[0].type=='ARMATURE' and obj.modifiers[0].object==rig
        assert len(mesh.polygons)*3 == len(mesh.loops)
        ix = np.empty(len(mesh.loops),'i')
        mesh.loops.foreach_get('vertex_index',ix)
        v = np.empty(len(mesh.vertices)*3,'f')
        mesh.vertices.foreach_get('co',v)
        dist = discrepancy(v.reshape(-1,3)[ix],points)
        assert dist < 1.e-6,(obj.name,dist)
        if obj.name.startswith('Service '):
            pr, = vrm.doc['meshes'][node['mesh']]['primitives']
            normal = to_blender(vrm.get(pr['attributes']['NORMAL'])[vrm.get(pr['indices']).ravel()])
            actual = np.empty(len(mesh.loops)*3,'f')
            mesh.corner_normals.foreach_get('vector',actual)
            alignment = np.einsum('ij,ij->i',normal,actual.reshape(-1,3))
            assert alignment.min() > .9999,(obj.name,alignment.min())
        delta = max(delta,dist)
        count += len(mesh.polygons)
    assert not objs
    pivot,clips = check_actions(vrm,rig)
    return dict(triangles=count, boneCount=len(rig.data.bones), maxVertexMm=delta*1000, maxPivotMm=pivot, actions=clips)


def make(n,check_only):
    old = packet(n)
    new = axis/tag(n)/old.name
    desc = json.loads((new.parent/'axis.json').read_bytes())
    assert digest(old) == desc['source'] and digest(new) == desc['output']
    trim = Trim(n)
    trim.design()
    src = old.with_name(old.name.replace('-WIP.vrm','-jointed.blend'))
    out = work/tag(n)/src.name
    oldvrm,vrm = trim.model,File(new)
    assert oldvrm.doc['materials'] == vrm.doc['materials']
    scene,rig = read(src)
    before = compare(scene,rig,oldvrm)
    if not check_only:
        if out.exists():raise FileExistsError(out)
        add(scene,rig,vrm,oldvrm,trim)
        bpy.context.view_layer.update()
        compare(scene,rig,vrm)
        out.parent.mkdir(parents=True,exist_ok=True)
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True,relative_remap=True)
    scene,rig = read(out)
    after = compare(scene,rig,vrm)
    assert after['triangles']==desc['triangles'] and before['triangles']==desc['sourceTriangles']
    assert after['actions']==before['actions']
    c = bpy.data.collections['r3 Axis '+tag(n)]
    assert len(c.objects)==len(desc['rigidGroups'])
    assert sum(len(json.loads(o['parts'])) for o in c.objects)==desc['components']
    for ob in c.objects:
        assert all(len(v.groups)==1 and v.groups[0].group==0 and v.groups[0].weight==1 for v in ob.data.vertices)
    report = dict(model=tag(n),blender=bpy.app.version_string,sourceBlend=digest(src),
                  sourceVrm=desc['source'],r3Vrm=desc['output'],r3Blend=digest(out),
                  originalTriangles=before['triangles'],addedMeshes=len(c.objects),
                  addedParts=desc['components'],**after)
    log = out.with_name('check.json')
    if check_only:
        saved = json.loads(log.read_bytes())
        for key in ('r3Vrm','r3Blend','sourceBlend','sourceVrm'):assert saved[key]==report[key]
    else:
        log.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('Verified',tag(n),after,flush=True)


if __name__=='__main__':
    args = sys.argv[sys.argv.index('--')+1:]
    for n in [a for a in args if a!='--check'] or allnum:
        assert n in allnum
        make(n,'--check' in args)
