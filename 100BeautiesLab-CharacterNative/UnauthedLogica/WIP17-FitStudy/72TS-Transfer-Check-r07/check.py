"""72TS r07. Inspect the actual H clips (local Z-up, mm). Run in Blender with -t 1."""
from pathlib import Path
import sys
import json
import hashlib
import struct
import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
H = HERE.parent / 'Armed37-Check-r07'
OLD = H / 'Core350-H-r02'
CORE = 'Transfer__Core'
PAD = 'Landing__pad'
TRAY, BRIDGE, LIFT = ('Study__'+s for s in ('Contact', 'Bridge', 'Lift'))
SUPPORT = (TRAY, BRIDGE, LIFT)
EPS = .001  # mm. Separate numerical contact threshold from mechanical tolerances.


def read(path):
    return json.loads(path.read_bytes())


def rotation(q):
    q = np.asarray(q, float)
    x, y, z, w = np.moveaxis(q/np.linalg.norm(q, axis=-1, keepdims=True), -1, 0)
    return np.stack([1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w),
                     2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w),
                     2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)], axis=-1).reshape(q.shape[:-1]+(3, 3))


class Clip:
    def __init__(self, path):
        raw = path.read_bytes()
        self.sha = hashlib.sha256(raw).hexdigest()
        magic, version, length, size = struct.unpack_from('<4sIII', raw)
        assert (magic, version, length) == (b'glTF', 2, len(raw))
        g = json.loads(raw[20:20+size])

        def data(i):
            a = g['accessors'][i]
            view = g['bufferViews'][a['bufferView']]
            assert 'sparse' not in a and not view.get('byteStride')
            width = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
            offset = size+28+view.get('byteOffset', 0)+a.get('byteOffset', 0)
            dtype = {5126:'<f4', 5125:'<u4', 5123:'<u2'}[a['componentType']]
            return np.frombuffer(raw, dtype, a['count']*width, offset).reshape(-1, width)

        nodes = g['nodes']
        self.root = nodes[0]
        self.node = {n['name']: n for n in nodes}
        self.hw = [nodes[i]['name'] for i in nodes[0]['children'] if nodes[i]['name'] != CORE]
        self.parts = [nodes[i]['name'] for i in self.node[CORE]['children']]
        assert len(nodes) == len(self.node) == len(self.hw)+len(self.parts)+2
        assert sorted(i for n in nodes for i in n.get('children', [])) == list(range(1, len(nodes)))
        assert not any({'scale', 'matrix', 'skin'} & n.keys() for n in nodes)
        self.tri = {}
        for name in self.hw+self.parts:
            chunks = []
            for p in g['meshes'][self.node[name]['mesh']]['primitives']:
                assert p.get('mode', 4) == 4 and 'targets' not in p
                v = data(p['attributes']['POSITION'])
                f = data(p['indices']).reshape(-1, 3)
                chunks.append(v[f])
            self.tri[name] = np.concatenate(chunks).astype(float)*1000
            assert np.isfinite(self.tri[name]).all()
        anim, = g['animations']
        self.track = {}
        for c in anim['channels']:
            sm = anim['samplers'][c['sampler']]
            name = nodes[c['target']['node']]['name']
            key = name, c['target']['path']
            assert key not in self.track and key[1] in ('translation', 'rotation')
            t, x = data(sm['input']).ravel().astype(float), data(sm['output']).astype(float)
            assert np.all(np.diff(t)>0) and len(t) == len(x) and np.isfinite(x).all()
            assert sm['interpolation'] == ('STEP' if name in self.parts else 'LINEAR')
            self.track[key] = t, x

    def sample(self, name, times, prop='translation'):
        default = [0, 0, 0] if prop == 'translation' else [0, 0, 0, 1]
        if (name, prop) not in self.track:
            x = self.node[name].get(prop, default)
            return np.broadcast_to(x, (len(times), len(default)))
        t, x = self.track[name, prop]
        if name in self.parts:
            return x[np.maximum(0, np.searchsorted(t, times, side='right')-1)]
        if prop == 'translation':
            return np.stack([np.interp(times, t, v) for v in x.T], axis=-1)
        # Door arcs are split at every original key. Extra knots only occur during hold.
        i = np.maximum(0, np.searchsorted(t, times, side='right')-1)
        assert np.all((times == t[i]) | (np.abs(x[i]-x[np.minimum(i+1, len(x)-1)]).max(1) < 1e-12))
        return x[i]


def compare(k):
    source = OLD / f'72TS{k}-H-r05c.glb'
    target = (HERE.parent/'72TS4060-Pivot-r07'/'72TS4060-H-Pivot-r07.glb' if k == '4060'
              else HERE.parent/'72TS-Check-Detail-r07'/k/f'72TS{k}-H-Detail-r07.glb')
    old, g = Clip(source), Clip(target)
    info = read(target.parent/'carrier.json')
    park = read(OLD/f'{k}-park.json')
    legacy = read(OLD/f'{k}-clearance.json')
    assert info['sha'] == g.sha and info['h'] == old.sha == park['sha']
    assert park['binary_identical'] and park['only_animated_defaults_changed'] and legacy['sha'] == park['source']
    assert old.hw == g.hw and all(g.root[p] == old.root[p] for p in ('translation','rotation'))
    for name in g.hw:
        assert np.array_equal(g.tri[name], old.tri[name]), name
        assert all(g.node[name].get(p) == old.node[name].get(p) for p in ('translation','rotation'))
    def linear(doc):
        return {key for key in doc.track if key[0] in doc.hw+[CORE]}
    assert linear(g) == linear(old) and len(linear(g)) == 10
    for key in linear(g):
        assert all(np.array_equal(a, b) for a, b in zip(g.track[key], old.track[key]))
    a, b = set(old.parts), set(g.parts)
    same = {n for n in a & b if np.array_equal(old.tri[n], g.tri[n])}
    def pose0(doc, n):
        return np.concatenate([doc.sample(n, [0.], p)[0] for p in ('translation', 'rotation')])
    parked = [n for n in same if np.array_equal(pose0(old,n), pose0(g,n))]
    def count(doc, parts):
        return sum(len(doc.tri[n]) for n in parts)
    yaw = rotation(g.sample(CORE, [0.], 'rotation')[0])
    assert (CORE,'rotation') not in g.track and np.allclose(yaw[2], [0,0,1])
    angle = float(np.degrees(np.arctan2(yaw[1,0],yaw[0,0])))
    assert abs(angle-(-15.5 if k == '4060' else 0)) < 1.e-6
    delta = dict(unit=k, source=old.sha, target=g.sha, hardware_parts=len(g.hw),
                 hardware_triangles_equal=count(g,g.hw), linear_tracks_equal=10,
                 old_core_triangles=count(old,a), core_triangles=count(g,b),
                 old_parts=len(a), parts=len(b), same_local_triangles_parts=len(same),
                 same_local_triangles_and_initial_TR_parts=len(parked),
                 added_names=len(b-a), missing_names=len(a-b), yaw_deg=angle,
                 legacy_R175_min_mm=legacy['clearance_R175'], legacy_door_mm=legacy['door_min']-175)
    print(delta, flush=True)
    return g, yaw, delta


def carrier(g):
    # Use every actual LINEAR knot including the reverse stroke, in float64 seconds.
    t = np.unique(np.concatenate([x[0] for key,x in g.track.items() if key[0] in g.hw+[CORE]]))
    assert len(t) == 210 and np.allclose(t[[0,102,103,104,105,106,107,-1]], [0,4.25,6.25,8.25,16.75,18.75,20.75,25])
    pos = {n:g.sample(n,t)*1000 for n in g.hw+[CORE]}
    mat = {n:rotation(g.sample(n,t,'rotation')) for n in g.hw}
    base = pos[CORE]
    assert abs(base[:,0]).max()<EPS and abs(base-base[::-1]).max()<EPS
    assert abs(base[:103,1]-pos[TRAY][:103,1]).max()<EPS and abs(base[107:,1]-pos[TRAY][107:,1]).max()<EPS
    assert abs(base[103:107,1]-1350).max()<EPS and abs(pos[TRAY][102:108,1]-600).max()<EPS
    assert abs(base[:104,2]+174.7).max()<EPS and abs(base[106:,2]+174.7).max()<EPS
    for n in g.hw:
        assert abs(mat[n]-mat[n][::-1]).max()<1.e-6 and abs(pos[n]-pos[n][::-1]).max()<EPS
        assert abs(mat[n][102:108]-mat[n][102]).max()<1.e-10
        if n != LIFT:
            assert abs(pos[n][102:108]-pos[n][102]).max()<1.e-10
        if '_Door_' not in n:
            assert abs(mat[n]-np.eye(3)).max()<1.e-10
    assert abs(base[104]-base[105]).max()<1.e-10 and abs(pos[LIFT][104]-pos[LIFT][105]).max()<1.e-10
    return t,pos,mat


def group(n):
    if '_Door_' in n: return 'door'
    if n.startswith('Pocket__'): return 'pocket'
    if n.startswith('Study__Guide'): return 'lift_guides'
    if n == 'Study__Stand': return 'bridge_stand'
    if n.startswith('Study__'): return 'tray_stack'
    return 'exterior'


def closed_path(g, times, pos, mat, closed, radius):
    from transfer_gpu import distance_interval, crossing
    # Omit only the stationary deployment interval. The extra closed-pose chord
    # there has zero displacement and duplicates the lowered pose.
    centre = pos[CORE]+[0,0,174.7]
    obs, paths, errors = {}, {}, {}
    for n in g.hw:
        if n in SUPPORT: continue
        u = centre-pos[n]
        R = mat[n]
        theta = np.arccos(np.clip(((R[1:]@R[:-1].transpose(0,2,1)).trace(axis1=1,axis2=2)-1)/2,-1,1))
        lengths = np.linalg.norm(u,axis=1)
        errors[n] = (theta**2*np.maximum(lengths[1:],lengths[:-1])+2*theta*np.linalg.norm(np.diff(u,axis=0),axis=1))/8
        paths[n] = np.einsum('tji,tj->ti', R, u)
        obs[n] = g.tri[n]
    rec,_ = distance_interval(obs,paths,errors)
    gaps = {}
    for n,row in rec.items():
        i = row['first']-1
        # The shader skips triangle boxes beyond 300 mm. Never use the
        # initial sentinel (or an unbounded edge distance) as a real gap.
        d = min(row['d'],300.-row['max_error'])
        assert d > 175+EPS, (n,row)
        if group(n) not in gaps or d < gaps[group(n)]['centre_mm']:
            gaps[group(n)] = dict(name=n, centre_mm=d, R175_mm=d-175, closed_bound_mm=d-radius,
                                  knot_seconds=times[i:i+2].tolist(), chord_error_mm=row['error'])
    world = {n:g.tri[n]@mat[n][102].T+pos[n][102] for n in obs}
    hit = crossing(closed,world,centre[102],centre[103]-centre[102])
    assert hit['pairs'] == 0, hit['events'][:2]
    return dict(closed_intervals=len(times)-2, gaps=gaps, horizontal_face_pairs=hit['pairs'],
                horizontal_range_mm=centre[102:104,1].tolist(), drop_mm=float(centre[103,2]-centre[104,2]))


def bounds(g, yaw):
    from transfer_gpu import transform
    t = np.unique(np.concatenate([v[0] for k,v in g.track.items() if k[0] in g.parts]))
    assert len(t)==359 and t[0]==8.25 and t[-1]==16.75
    pose = np.empty((len(t),len(g.parts),4,3))
    chunks = {}
    for j,n in enumerate(g.parts):
        v = g.tri[n].reshape(-1,3)
        chunks[n] = v,np.arange(len(v)).reshape(-1,3)
        pose[:,j,0] = g.sample(n,t)@yaw.T*1000
        pose[:,j,1:] = (yaw@rotation(g.sample(n,t,'rotation'))).transpose(0,2,1)
    changed = np.r_[True,np.any(pose[1:]!=pose[:-1],axis=(1,2,3))]
    assert np.array_equal(pose[changed],pose[changed][::-1]) and changed.sum()==327
    assert np.array_equal(pose[:,g.parts.index(PAD)],np.repeat(pose[:1,g.parts.index(PAD)],len(t),axis=0))
    # GPU transforms all triangle vertices at each joint STEP time.
    stats = np.vstack([transform(chunks, batch)[0] for batch in np.array_split(pose, 8)])
    closed = {}
    for j,n in enumerate(g.parts):
        closed[n] = g.tri[n]@pose[0,j,1:]+pose[0,j,0]-[0,0,174.7]
    radii = {n:float(np.linalg.norm(v,axis=2).max()) for n,v in closed.items()}
    assert max(radii,key=radii.get)==PAD and radii[PAD]<175
    shell = [n for n in g.parts if n.startswith('Shell__')]
    assert len(shell)==2
    r = dict(step_times=len(t), distinct_runs=int(changed.sum()), radius_mm=radii[PAD],
             shell_radius_mm=max(radii[n] for n in shell),
             except_pad_radius_mm=max(radii[n] for n in g.parts if n!=PAD))
    if '4060' in g.root['name']:
        j = g.parts.index('Shell__-1')
        axis = pose[:,j,2]
        seat = pose[:,j,0]-43*axis
        stroke = np.linalg.norm(seat-seat[0],axis=1)
        turn = np.degrees(np.arccos(np.clip(axis@axis[0],-1,1)))
        assert abs(turn.max()-45)<.0001 and abs(stroke[turn>.001]-412).max()<EPS
        r.update(front_stroke_mm=float(stroke.max()), front_turn_deg=float(turn.max()))
    return t,pose,stats,closed,r


def face_rect(tri):
    lo, hi = tri.min((0,1)),tri.max((0,1))
    face = tri[tri[:,:,2].min(1)==hi[2],:,:2]
    assert len(face)==2
    corners = np.unique(face.reshape(-1,2),axis=0)
    assert len(corners)==4 and np.all((corners==lo[:2])|(corners==hi[:2]))
    shared = [p for p in face[0] if np.any(np.all(face[1]==p,axis=1))]
    assert len(shared)==2 and np.all(shared[0]!=shared[1])
    return lo,hi


def support(g,pos,closed):
    rect = {n:face_rect(g.tri[n]) for n in SUPPORT}
    tops = {n:pos[n][:,2]+rect[n][1][2] for n in SUPPORT}
    base = pos[CORE]
    pad = closed[PAD]+[0,0,174.7]
    pad_z = pad[:,:,2].min()
    bottom = pad[pad[:,:,2].max(1)==pad_z,:,:2]
    ring = np.unique(bottom.reshape(-1,2),axis=0)
    ring = ring[np.argsort(np.arctan2(ring[:,1], ring[:,0]))]
    edges = np.roll(ring,-1,axis=0)-ring
    def det(a,b): return a[...,0]*b[...,1]-a[...,1]*b[...,0]
    inner = float(np.min(det(ring,edges)/np.linalg.norm(edges,axis=1)))
    area = abs(det(bottom[:,1]-bottom[:,0],bottom[:,2]-bottom[:,0])).sum()
    assert len(ring)==40 and inner>8.96 and abs(area-det(ring,edges).sum())<EPS
    # Matching co-motion during travel. At both crossings all support top
    # faces are at the same height. Relative translations are affine on each interval.
    errors = []
    for n,idx in [(TRAY,np.r_[0:103,107:210]),(BRIDGE,[102,103,106,107]),(LIFT,np.arange(102,108))]:
        errors.extend(abs(base[idx,2]+pad_z-tops[n][idx]))
        if n!=BRIDGE:
            # At Y600 the lift is at transfer height but still ahead of the load.
            seated = idx if n==TRAY else np.arange(103,107)
            xy = base[seated,:2]-pos[n][seated,:2]
            assert min((xy-rect[n][0][:2]).min(),(rect[n][1][:2]-xy).min())>9.
    assert max(errors)<EPS and abs(pos[BRIDGE]).max()==0
    assert rect[BRIDGE][0][0]<-9 and rect[BRIDGE][1][0]>9
    seams = [rect[BRIDGE][0][1]-rect[TRAY][1][1]-pos[TRAY][102,1],
             rect[LIFT][0][1]-rect[BRIDGE][1][1]]
    assert abs(seams[0])<EPS and abs(seams[1]-1)<EPS
    assert np.allclose(pos[LIFT][:104],0) and np.allclose(pos[LIFT][106:],0)
    assert np.allclose(pos[LIFT][:,:2],0)
    other = min(v[:,:,2].min()+174.7 for n,v in closed.items() if n!=PAD)
    assert other>.2
    # Closed payload separates from the fixed bridge and tray by Y when descending.
    y_gap = base[103,1]+min(x[:,:,1].min() for x in closed.values())-rect[BRIDGE][1][1]
    assert y_gap>0
    return dict(pad_inradius_mm=inner, seam_mm=seams, simultaneous_span_mm=2*inner-max(seams),
                pad_top_mismatch_mm=max(errors), other_above_support_mm=other-max(errors),
                shell_above_support_mm=min(closed[n][:,:,2].min()+174.7 for n in ('Shell__1','Shell__-1'))-max(errors),
                descending_bridge_Y_mm=y_gap)


def station(g, pos, mat, t, pose, stats):
    p = pos[CORE][104]
    lo,hi = face_rect(g.tri[LIFT])
    lo,hi = lo+pos[LIFT][104]-p,hi+pos[LIFT][104]-p
    assert abs(hi[2])<EPS
    # Re-evaluate the GPU minima/maxima and every near-ground sample in float64.
    def points(i,j):
        return g.tri[g.parts[j]].reshape(-1,3)@pose[i,j,1:]+pose[i,j,0]
    def extreme(col):
        m = stats[:,:,col]
        i,j = np.unravel_index(m.argmin() if col<3 else m.argmax(),m.shape)
        v = points(i,j)[:,col%3]
        d = v.min() if col<3 else v.max()
        assert abs(m[i,j]-d)<EPS
        return dict(part=g.parts[j],seconds=t[i],coordinate_mm=d)
    ext = [extreme(c) for c in range(6)]
    v = np.array([e['coordinate_mm'] for e in ext])
    margins = np.r_[v[:2]-lo[:2],hi[:2]-v[3:5]]
    gaps = {}
    for n in g.hw:
        if n==LIFT: continue
        aft = (g.tri[n]@mat[n][104].T+pos[n][104])[:,:,1].max()
        slot = group(n) if n not in SUPPORT else n
        gaps[slot] = min(gaps.get(slot,np.inf),v[1]+p[1]-aft)
    assert min(margins.min(),min(gaps.values()))>EPS
    contacts = {}
    z = stats[:,:,2]-hi[2]
    for i,j in zip(*np.where(z<.005)):
        d = points(i,j)[:,2].min()-hi[2]
        assert abs(z[i,j]-d)<EPS and d>=-EPS,(g.parts[j],i,d)
        z[i,j] = d
        if abs(d)<=EPS:
            contacts.setdefault(g.parts[j],[]).append(i)
    print('lift contacts',list(contacts),flush=True)
    assert len(contacts[PAD])==len(t)
    def periods(idx):
        return [[float(t[r[0]]),float(t[r[-1]+1]) if r[-1]+1<len(t) else float(t[-1])]
                for r in np.split(idx, np.where(np.diff(idx)>1)[0]+1)]
    shell = [j for j,n in enumerate(g.parts) if n.startswith('Shell__')]
    return dict(edge_Xmin_Ymin_Xmax_Ymax_mm=margins.tolist(), min_Y_to_hardware_mm=gaps, bounds=ext,
                shell_min_Z_mm=float(z[:,shell].min()), contact_times_s={n:periods(idx) for n,idx in contacts.items()},
                closest_noncontact_mm=float(z[z>EPS].min()),min_lift_gap_mm=float(z.min()))


def run():
    sys.path.insert(0, str(HERE))
    import transfer_gpu
    import bpy
    results = dict(gpu=transfer_gpu.dev, blender=bpy.app.version_string, tolerance_mm=EPS, units={})
    for k in ('4030','4052','4060'):
        g,yaw,delta = compare(k)
        clock,pos,mat = carrier(g)
        t,pose,stats,closed,body = bounds(g,yaw)
        flight = closed_path(g,clock,pos,mat,closed,body['radius_mm'])
        seat = support(g,pos,closed)
        stop = station(g,pos,mat,t,pose,stats)
        print(k,flight,seat,stop,flush=True)
        results['units'][k] = dict(comparison=delta, payload=body, transfer=flight, support=seat, station=stop)
    payload = (json.dumps(results,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode()
    dest = HERE/'results.json'
    if dest.exists():
        assert dest.read_bytes()==payload, 'Earlier result differs; inspect before replacing'
    else:
        with dest.open('xb') as f:
            f.write(payload)
    print('72TS transfer complete',flush=True)


if __name__=='__main__':
    run()
