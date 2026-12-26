"""225 F96 -> F1, measure each strand after a cyclic permutation. Write trials to cache only."""
from pathlib import Path
import sys
import hashlib
import json
import numpy as np
from scipy.spatial import cKDTree, ConvexHull
from scipy.spatial.transform import Rotation

sys.dont_write_bytecode = True
selected = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(selected.parent))
from review import File, poses, ctx, basis

folder = selected/'7274IS225'
source = folder/'7274IS225-Armored-WIP.vrm'
old = selected.parents[1]/'Axis'/folder.name/source.name
cache = selected.parents[5]/'.cache/stance-selected/pitch'
cache.mkdir(parents=True,exist_ok=True)


def parts(m):
    for node in m.nodes:
        if 'mesh' not in node:
            continue
        pr, = m.doc['meshes'][node['mesh']]['primitives']
        a = pr['attributes']
        j = int(m.get(a['JOINTS_0'])[0,0])
        bone = m.nodes[m.joints[j]]['name']
        kind = ('cap' if node['name'].startswith('Service') else
                {'Frame':'axle','Steel':'carrier','Input':'link'}[node['name'].split()[-1]]) if bone.startswith('Pallet') else None
        yield bone,kind,j,pr


def mechanism(m):
    clip, = [a for a in m.doc['animations'] if a['name']=='ArmsCycle']
    pose = poses(m,clip)
    assert len(pose)==96
    return pose, -m.get(m.skin['inverseBindMatrices'])[:,12:15].astype(float)


def move(v,pose):
    return (v@pose[:3,:3].T + pose[:3,3])*1000.


def spoke_error(a,b):
    """Distance from each vertex to the other prism's actual side edges in YZ."""
    p = np.unique(b[:,1:],axis=0)
    hull = ConvexHull(p)
    edge = hull.equations
    return abs((a[:,1:]@edge[:,:2].T+edge[:,2]).max(1)).max()


def measure(m):
    pose,center = mechanism(m)
    rows = {}
    for bone,kind,j,pr in parts(m):
        if kind is None:
            continue
        idx = int(bone[-2:])
        v = m.get(pr['attributes']['POSITION']).astype(float)
        mat = m.doc['materials'][pr['material']]['name']
        rows[idx,kind] = (j,mat,v)
    out = {}
    for kind in ['carrier','link','axle','cap']:
        records = []
        for i in range(31):
            j,mat,v = rows[i,kind]
            k,other,w = rows[(i+1)%31,kind]
            a = move(v,pose[-1,j])
            b = move(w,pose[0,k])
            pivot = np.linalg.norm(move(center[j],pose[-1,j])-move(center[k],pose[0,k]))
            error = max(cKDTree(y).query(x)[0].max() for x,y in [(a,b),(b,a)])
            e = max(spoke_error(a,b),spoke_error(b,a)) if kind in ('axle','cap') else error
            records.append((float(error),float(e),float(pivot),mat!=other))
        out[kind] = dict(maxNearestVertexMm=max(q[0] for q in records),
                         maxProfileMm=max(q[1] for q in records),
                         maxPivotMm=max(q[2] for q in records),
                         worstVertexAt=int(np.argmax([q[0] for q in records])),
                         materialChanges=[i for i,q in enumerate(records) if q[3]])
    return out


def visibility(m):
    """Draw all triangles to the depth buffer; count only ID changes of the tiny pin caps."""
    pose,_ = mechanism(m)
    data = []
    for bone,kind,j,pr in parts(m):
        a = pr['attributes']
        v = m.get(a['POSITION'])[m.get(pr['indices']).ravel()]
        code = (2 if m.doc['materials'][pr['material']]['name']=='IS Input' else 1) if kind=='cap' else 0
        if bone=='chest' and m.doc['materials'][pr['material']]['name']=='IS Input' and v[:,1].min()>1.2:
            code = 3
        data.append(np.c_[v,np.full(len(v),j),np.full(len(v),code)])
    program = ctx.program(vertex_shader="""#version 430
layout(std430,binding=0) readonly buffer AllBones {mat4 skin[];};
uniform mat3 view;
in vec4 point; in float code;
flat out int marker;
void main() {
    vec3 p = view*((skin[int(point.w)]*vec4(point.xyz,1)).xyz-vec3(0.,.775,0.));
    gl_Position=vec4(p.xy/1.125,-p.z*.25,1);
    marker=int(code);
}""",fragment_shader="""#version 430
flat in int marker;
out vec4 color;
void main(){ color=vec4(float(marker)/255.,0.,0.,1.); }""")
    b = ctx.buffer(np.vstack(data).astype('f').tobytes())
    vao = ctx.vertex_array(program, [(b,'4f 1f','point','code')])
    bones = ctx.buffer(reserve=len(m.joints)*64)
    bones.bind_to_storage_buffer(0)
    fb = ctx.simple_framebuffer((2250,2250),components=4)
    fb.use()
    result = {}
    for az,el in [(0,0),(35,14),(65,20),(90,0),(90,20),(130,20),(180,15)]:
        program['view'].write(basis(az,el).T.astype('f').tobytes())
        imgs = []
        for frame in (0,-1):
            bones.write(pose[frame].transpose(0,2,1).astype('f4').tobytes())
            fb.clear()
            vao.render()
            imgs.append(np.frombuffer(fb.read(components=1),'u1'))
        a,b2 = imgs
        ca,cb = [(im>0)&(im<3) for im in imgs]
        result[f'{az},{el}'] = dict(capPixelsF1=int(ca.sum()), capPixelsF96=int(cb.sum()),
            recolored=int(((a!=b2)&ca&cb).sum()), outlineChange=int((ca^cb).sum()),
            fixedOrangePixelsF1=int((a==3).sum()),fixedOrangePixelsF96=int((b2==3).sum()))
    for obj in [program,b,vao,bones,fb]:
        obj.release()
    return result


def put(m,idx,value):
    a = m.doc['accessors'][idx]
    v = m.doc['bufferViews'][a['bufferView']]
    assert a['componentType']==5126 and value.size*4==v['byteLength']
    start = v.get('byteOffset',0)
    data = value.astype('<f4')
    m.bin[start:start+v['byteLength']] = data.tobytes()
    if 'min' in a:
        a.update(min=data.min(0).tolist(),max=data.max(0).tolist())


def phase_mesh(name):
    return name.startswith('Service Pallet') or (name.startswith('Pallet') and name.endswith(' Frame'))


def uniform_caps(m):
    """Retain the rail's fixed orange registration marks and the five input links."""
    frame, = [i for i,item in enumerate(m.doc['materials']) if item['name']=='IS Frame']
    changed = []
    for bone,kind,j,pr in parts(m):
        if kind=='cap' and pr['material']!=frame:
            assert m.doc['materials'][pr['material']]['name']=='IS Input'
            pr['material']=frame
            changed.append(bone)
    return sorted(changed)


def align_phase(m):
    """Run on the selected r3-derived VRM before serialization. Returns edited buffer IDs."""
    pose,center = mechanism(m)
    slots = [m.joints.index(m.lut[f'Pallet{i:02d}']) for i in range(31)]
    # F96 of each predecessor fixes the next prism's phase. Do not edit the path or clip.
    rotation = np.eye(3)
    frames = {}
    for j in slots:
        frames[j] = rotation
        rotation = pose[-1,j,:3,:3]@rotation
    assert np.allclose(rotation,np.eye(3),atol=.00001)
    edits = {}
    for bone,kind,j,pr in parts(m):
        if kind not in ('cap','axle'):
            continue
        attrs = pr['attributes']
        v,n = attrs['POSITION'],attrs['NORMAL']
        put(m,v,(m.get(v)-center[j])@frames[j].T+center[j])
        put(m,n,m.get(n)@frames[j].T)
        for idx in (v,n):
            bv = m.doc['accessors'][idx]['bufferView']
            view = m.doc['bufferViews'][bv]
            start = view.get('byteOffset',0)
            edits[bv] = m.bin[start:start+view['byteLength']]
    assert len(edits)==124
    return edits


def trial(m):
    align_phase(m)
    path = cache/source.name
    m.write(path)
    return File(path)


def inspect():
    a,b = File(old),File(source)
    current = measure(b)
    if current['cap']['maxNearestVertexMm'] < .001:
        # Reconstruct only the original pivot meshes in memory for comparisons
        # if the selected model includes the phase correction already.
        for _,kind,j,pr in parts(b):
            if kind not in ('cap','axle'):
                continue
            if kind=='cap':
                orig, = [p for _,kind2,k,p in parts(a) if k==j and kind2=='cap']
                pr['material'] = orig['material']
            for field in ('POSITION','NORMAL'):
                idx = pr['attributes'][field]
                put(b,idx,a.get(idx))
    x,y = measure(a),measure(b)
    assert x==y
    result = dict(input=hashlib.sha256(source.read_bytes()).hexdigest(),
                  r3=hashlib.sha256(old.read_bytes()).hexdigest(),
                  r3EqualsUncorrectedMetrics=True, nearestVertexAndProfile=y,selected=current,
                  GPU=ctx.info['GL_RENDERER'], projection='1 mm per pixel, azimuth,elevation deg',
                  pinVisibility=visibility(b))
    candidate = trial(b)
    result.update(phaseOnlyTrial=measure(candidate),trialPinVisibility=visibility(candidate),
                  phaseOnlySha256=hashlib.sha256((cache/source.name).read_bytes()).hexdigest())
    changed = uniform_caps(candidate)
    assert changed==[f'Pallet{i:02}' for i in range(0,31,5)]
    path = cache/'fixed-indicator.vrm'
    candidate.write(path)
    final = File(path)
    phase = File(cache/source.name)
    assert phase.bin==final.bin
    for k in ('skins','nodes','materials','animations','extensions'):
        assert phase.doc[k]==final.doc[k]
    for i,mesh in enumerate(phase.doc['meshes']):
        new = final.doc['meshes'][i]
        if mesh!=new:
            assert mesh['name'].startswith('Service Pallet')
            pr, = mesh['primitives']
            pr['material'] = new['primitives'][0]['material']
            assert mesh==new
    seen = visibility(final)
    assert not any(q['recolored'] for q in seen.values())
    assert sum(q['fixedOrangePixelsF1'] for q in seen.values())>0
    result.update(fixedIndicatorSha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                  metalPins=changed, fixedIndicatorVisibility=seen,
                  geometryAndTracksEqualToPhaseOnly=True)
    (folder/'pitch.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')
    print(result['input'], result['fixedIndicatorSha256'])
    print(seen)


if __name__ == '__main__':
    inspect()
