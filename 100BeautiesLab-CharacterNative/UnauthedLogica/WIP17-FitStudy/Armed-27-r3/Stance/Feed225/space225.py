"""Test every new fixed part against r3's rigid 31 carriers, outlet and rear hatch parts."""
from pathlib import Path
import hashlib, json, sys
import numpy as np

sys.dont_write_bytecode = True
here = Path(__file__).resolve().parent
r3 = here.parents[1]
cache = r3.parents[3]/'.cache/stance-feed225'
vrm = next((r3/'Axis/7274IS225').glob('*.vrm'))
sha = hashlib.sha256(vrm.read_bytes()).hexdigest()


def prepare():
    sys.path.insert(0, str(here.parent))
    from review import File, poses
    model = File(vrm)
    bodies = {}
    for mesh in model.doc['meshes']:
        for p in mesh['primitives']:
            a = p['attributes']
            j = model.get(a['JOINTS_0'])[:, 0]
            assert j.min() == j.max() and np.allclose(model.get(a['WEIGHTS_0'])[:, 0], 1)
            bodies.setdefault(j[0], []).append(model.get(a['POSITION'])[model.get(p['indices']).ravel()])
    data = dict(sha=np.array(sha))
    for clip in model.doc['animations']:
        x = poses(model, clip)
        if clip['name'] == 'ArmsCycle':
            # Joint centres, not link bounding boxes, define pitch at a bend.
            invbind = model.get(model.skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
            tracks = [model.joints.index(model.lut[f'Pallet{i:02d}']) for i in range(31)]
            axes = (x[:, tracks] @ np.linalg.inv(invbind[tracks]))[:, :, :3, 3]*1000
            data['pitchError'] = np.linalg.norm(axes[-1]-np.roll(axes[0], -1, axis=0), axis=1).max()
            assert data['pitchError'] < .001
            outlet = model.joints.index(model.lut['Outlet'])
            data['outletMm'] = np.ptp(x[:, outlet, 2, 3])*1000
        for idx, triangles in bodies.items():
            if abs(x[:, idx]-x[:1, idx]).max() < 1e-6:
                continue
            name = clip['name']+'/'+model.nodes[model.joints[idx]]['name']
            data[name+'/t'] = x[:, idx]
            data[name+'/v'] = np.vstack(triangles)
    np.savez(cache/'moving.npz', **data)


def test():
    sys.path.insert(0, str(r3.parent/'LD1-fold/Receiver'))
    from audit import group, pairs
    def body(transforms, points):
        matrices = transforms.copy()
        matrices[:, :3, 3] *= 1000
        v, f = np.unique(points.reshape(-1, 3)*1000, axis=0, return_inverse=True)
        return group(matrices, v, f.reshape(-1, 3))

    checks = {'sha256':sha, 'clips':{}}
    data = np.load(cache/'moving.npz')
    assert str(data['sha']) == json.loads((here/'225-views.json').read_text())['sha256'] == sha
    checks['maxNextPivotErrorMm'] = round(float(data['pitchError']), 8)
    checks['outletTravelMm'] = round(float(data['outletMm']), 4)
    for clip, count in [('ArmsCycle', 96), ('CoreTray', 205)]:
        q = checks['clips'][clip] = {'frames':count}
        moving = {}
        for key in data:
            if key.startswith(clip+'/') and key.endswith('/t'):
                assert len(data[key]) == count
                moving[key.split('/')[1]] = body(data[key], data[key[:-1]+'v'])
        q['tested'] = sorted(moving)
        if clip == 'ArmsCycle':
            assert len(moving) == 32 and 'Outlet' in moving
        for stage in 'AB':
            new = np.load(cache/('225-'+stage+'.npz'))
            fixed = {name:body(np.tile(np.eye(4), (count, 1, 1)), new[name]) for name in new}
            hits = pairs(fixed, moving, {'f':np.arange(1, count+1)})
            print(stage, clip, sorted(moving), list(hits), flush=True)
            q[stage] = hits
    (here/'225-space.json').write_text(json.dumps(checks, indent=2)+'\n', encoding='utf8')
    assert not any(c[s] for c in checks['clips'].values() for s in 'AB')


if __name__ == '__main__':
    test() if '--' in sys.argv else prepare()
