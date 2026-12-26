"""Bind the approved 89B/189A forms to r3. All design offsets are in glTF mm."""
from collections import defaultdict
from pathlib import Path
import sys
import json
import numpy as np

sys.dont_write_bytecode = True
out = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(out.parent/'Ports'))
import forms
from packet import File, digest, tag

cache = forms.r3.parents[3]/'.cache/stance-selected/ports'
if (cache/'89.json').exists():
    forms.tmp = cache
choices = {'89':'B', '189':'A'}


class Parts(forms.Study):
    def __init__(self, n):
        self.pieces = defaultdict(list)
        self.region = None
        super().__init__(n, choices[n])

    def head(self):
        self.region = 'head'
        super().head()

    def front(self):
        self.region = 'chest'
        super().front()
        # Recess a single backing below each rake of three ribs. The study
        # ended their geometry just in front of the fixed cheek.
        if self.n == '89':
            for side in (-1,1):
                self.cross(forms.D, [(421,831,635,42,53,8),
                                     (421,831,727,36,41,5)],side,'z')

    def legs(self):
        self.region = 'leg'
        super().legs()

    def push(self, xyz, norm, mat, what=None, can_hide=False):
        super().push(xyz, norm, mat, what, can_hide)
        if what != 'new':
            return
        bone = self.region
        if bone == 'leg':
            x, y, z = xyz.mean(0)
            top = xyz[:,1].max()
            if top > 600:
                limb = 'UpperArm' if z > 0 else 'UpperLeg'
            elif top > 260:
                limb = 'LowerArm' if z > 0 else 'LowerLeg'
            else:
                limb = 'Hand' if z > 0 else 'Foot'
            bone = ('left' if x > 0 else 'right') + limb
        self.pieces[bone, mat].append(self.arr[-1][:,:6])


def offset(key, y):
    """Translation of the 89B rest pose at a given height. The slide stays local."""
    y = np.atleast_1d(y)
    d = np.zeros((len(y),3))
    d[:,2] = 325 if key == 'head' else 210
    if key.startswith(('left','right')) and not key.endswith(('Door','Shoulder')):
        t = np.clip((730-y)/290,0,1) if 'Upper' in key else np.ones(len(y))
        d[:,0] = (200 if key.startswith('left') else -200)*t
        d[:,2] += (15 if ('Arm' in key or 'Hand' in key) else -345)*t
    return d


def face_normals(points):
    a,b,c = points.reshape(-1,3,3).transpose(1,0,2)
    return np.repeat(forms.unit(np.cross(b-a,c-a)), 3, axis=0)


def journal(v, count):
    """Reduce radial subdivisions only. Preserve both lips and both end caps."""
    center = (v.min(0)+v.max(0))/2
    theta = np.arange(count)*(np.pi*2/count)
    rings = []
    xs = np.unique(v[:,0].round(2))
    assert len(xs)==4, xs
    for x in xs:
        p = v[v[:,0].round(2)==x]
        r = np.linalg.norm((p-center)[:,1:],axis=1)
        assert np.ptp(r)<.002
        rings.append(np.stack((np.full(count, p[0,0]), center[1]+np.cos(theta)*r.mean(),
                               center[2]+np.sin(theta)*r.mean()),axis=-1))
    faces = []
    for i in range(count):
        for j in range(3):
            a, b = i+j*count, (i+1)%count+j*count
            faces.extend(((a,b,b+count), (a,b+count,a+count)))
    w = 3*count
    for i in range(1,count-1):
        faces.extend(((0,i+1,i), (w,w+i,w+i+1)))
    return np.vstack(rings)[np.ravel(faces)]


def indexed(block):
    v = np.ascontiguousarray(block, dtype='<f4')
    v[:,:3] *= .001
    # Share only identical corners, including normals. Keep sharp face boundaries.
    _, keep, inv = np.unique(v.view('V24').ravel(), return_index=True, return_inverse=True)
    return v[keep,:3], v[keep,3:], inv.reshape(-1,1)


def build(n):
    source = next((forms.r3/'Axis'/tag(n)).glob('*.vrm'))
    target = out/tag(n)
    target.mkdir(parents=True,exist_ok=True)
    cache.mkdir(parents=True,exist_ok=True)
    m = File(source)
    asset = Parts(n)
    records = json.loads((forms.tmp/(n+'.json')).read_bytes())
    buffers = {}
    def replace(i, data):
        a = m.doc['accessors'][i]
        view = a['bufferView']
        assert view not in buffers and not a.get('byteOffset')
        assert not m.doc['bufferViews'][view].get('byteStride')
        dt = m.get(i).dtype
        if dt.kind == 'u':
            assert data.max() <= np.iinfo(dt).max
        data = np.asarray(data, dtype=dt)
        buffers[view] = data.tobytes()
        a['count'] = len(data)
        if 'min' in a:
            a.update(min=data.min(0).tolist(),max=data.max(0).tolist())

    if n == '89':
        ibm = m.get(m.skin['inverseBindMatrices'])
        assert np.allclose(ibm.reshape(-1,4,4)[:,:3,:3],np.eye(3))
        parent = {c:i for i,node in enumerate(m.nodes) for c in node.get('children',[])}
        d = {j:offset(m.nodes[j]['name'], -ibm[i,13]*1000)[0]*.001
             for i,j in enumerate(m.joints)}
        for i,j in enumerate(m.joints):
            ibm[i,12:15] -= d[j]
            change = d[j] - d.get(parent.get(j), 0)
            if np.any(change):
                node = m.nodes[j]
                node['translation'] = (node.get('translation',[0,0,0])+change).tolist()
        replace(m.skin['inverseBindMatrices'], ibm)

    pos = 0
    ranges = {}
    for node in m.nodes:
        if 'mesh' not in node:
            continue
        name = node['name']
        pr, = m.doc['meshes'][node['mesh']]['primitives']
        a = pr['attributes']
        j, = np.unique(m.get(a['JOINTS_0'])[:,0])
        key = m.nodes[m.joints[int(j)]]['name']
        ix = m.get(pr['indices']).ravel()
        orig = m.get(a['POSITION'])
        groups = records[name] if key!='Core' else [('Core',0,len(ix)//3)]
        result, spans = [], []
        changed = False
        cursor = 0
        for label,first,count in groups:
            arr = asset.arr[pos][:,:6]
            pos += 1
            assert len(arr)==3*count
            pts = arr[:,:3]
            if count==220 and label.split('.')[0] in ('Armor Bearing','Armor Hub'):
                old = orig[ix[first*3:(first+count)*3]]*1000.
                segments = 16 if 'Bearing' in label else (24 if np.ptp(old[:,1])>180 else 16)
                pts = journal(old,segments)
                if n=='89':
                    pts += offset(key,pts[:,1])
                arr = np.c_[pts,face_normals(pts)]
                changed = True
            elif n=='89' and 'Upper' in key:
                arr = np.c_[pts,face_normals(pts)]
                changed = True
            result.append(arr)
            spans.append([label,cursor,len(arr)//3])
            cursor += len(arr)//3
        merged = np.vstack(result)
        if not changed:
            # Core, mechanisms and other translated sections keep their topology.
            delta = merged[:,:3] - orig[ix]*1000.
            if np.max(np.ptp(delta,axis=0)) < .001:
                if np.max(np.abs(delta)) > .001:
                    replace(a['POSITION'], orig + delta.mean(0)*.001)
                continue
        xyz, normals, indices = indexed(merged)
        replace(a['POSITION'],xyz)
        replace(a['NORMAL'],normals)
        replace(a['JOINTS_0'],np.tile([j,0,0,0],(len(xyz),1)))
        replace(a['WEIGHTS_0'],np.tile([1,0,0,0],(len(xyz),1)))
        replace(pr['indices'], indices)
        ranges[name] = spans

    assert pos + sum(map(len,asset.pieces.values())) == len(asset.arr)
    for (key,mat),pieces in asset.pieces.items():
        m.add(key,'IS '+mat,*indexed(np.vstack(pieces)))
        spans = []
        cursor = 0
        for i,arr in enumerate(pieces,1):
            spans.append([f'Stance {key} {mat} {i:02d}',cursor,len(arr)//3])
            cursor += len(arr)//3
        ranges[m.nodes[-1]['name']] = spans

    original = m.bin
    m.bin = bytearray()
    for i,view in enumerate(m.doc['bufferViews']):
        start = view.get('byteOffset',0)
        data = buffers.get(i, original[start:start+view['byteLength']])
        m.bin.extend(bytes(-len(m.bin)%4))
        view.update(byteOffset=len(m.bin),byteLength=len(data))
        m.bin.extend(data)
    path = target/source.name
    m.write(path)
    for f in source.parent.glob('*-Armored-*.json'):
        (target/f.name).write_bytes(f.read_bytes())
    (cache/(n+'-ranges.json')).write_text(json.dumps(ranges),encoding='utf8')
    src, check = File(source), File(path)
    assert src.doc['materials']==check.doc['materials'] and len(check.doc['materials'])<=40
    assert src.doc['animations']==check.doc['animations']
    for clip in check.doc['animations']:
        for sampler in clip['samplers']:
            for kind in ('input','output'):
                i = sampler[kind]
                assert np.array_equal(src.get(i),check.get(i))
    tris = 0
    pts = []
    for mesh in check.doc['meshes']:
        pr, = mesh['primitives']
        a = pr['attributes']
        assert (check.get(a['WEIGHTS_0'])==[1,0,0,0]).all()
        v = check.get(a['POSITION'])
        assert np.isfinite(v).all() and check.get(pr['indices']).max()<len(v)
        pts.append(v)
        tris += len(check.get(pr['indices']))//3
    assert tris <= 250000, tris
    v = np.vstack(pts)*1000
    bounds = np.stack([v.min(0), v.max(0)])
    assert np.max(np.abs(bounds-asset.bound)) < .01, (bounds,asset.bound)
    info = dict(model=tag(n), choice=choices[n], source=digest(source), output=digest(path),
                bones=len(check.joints), materials=len(check.doc['materials']), triangles=tris,
                boundsMm=bounds.round(3).astype(float).round(3).tolist(),
                uniformBodyForwardMm=asset.shift, addedGroups=len(asset.pieces),
                playback={a.name:digest(a) for a in sorted(target.glob('*-Armored-*.json'))})
    (target/'ports.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf8')
    print(n,tris,info['boundsMm'],flush=True)


if __name__ == '__main__':
    for name in sys.argv[1:] or choices:
        build(name)
