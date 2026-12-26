"""通常VRM 27機のコアモード(F1)と通常姿(F88)を、Codexの検査コードを使わずに測り直す。

リポジトリ直下で:  py -3.12 -B <このフォルダ>/core.py [機番 ...]
出力: metrics/<機番>.json。.cache/corecheck/<機番>.npz は描画(shots.py)用。
座標はglTF(+Y上)、mm。中心 C=(0,174.7,0)、基準の球は半径175。
"""
import json, struct, sys, hashlib, os
for k in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS'): os.environ[k] = '2'
from pathlib import Path
import numpy as np
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

here = Path(__file__).resolve().parent
repo = here.parents[3]
vrm = repo / 'Assets/100BeautiesLab-CharacterVRM/UnauthedLogica'
work = repo / '.cache/corecheck'
C = np.array([0, 174.7, 0]); R = 175.
CT = {5120: 'i1', 5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}
NC = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


def units():
    fs = sorted(vrm.glob('*/Normal/*/*.vrm'))
    return {p.parent.name.replace('7274IS', '').replace('755IU-', ''): p for p in fs}


class Vrm:
    def __init__(s, path):
        b = path.read_bytes(); s.sha = hashlib.sha256(b).hexdigest()
        n, = struct.unpack_from('<I', b, 12)
        s.d = json.loads(b[20:20 + n]); s.b = b[28 + n:]
        d = s.d; s.nodes = d['nodes']
        s.parent = {c: i for i, x in enumerate(s.nodes) for c in x.get('children', [])}
        s.anim = {}
        clip, = [a for a in d['animations'] if a['name'] == 'CoreDeploy']
        for c in clip['channels']:
            q = clip['samplers'][c['sampler']]
            s.anim[c['target']['node'], c['target']['path']] = (s.acc(q['input'])[:, 0], s.acc(q['output']))
        s.parts = []
        for i, x in enumerate(s.nodes):
            if 'mesh' not in x: continue
            sk = d['skins'][x['skin']]
            for p in d['meshes'][x['mesh']]['primitives']:
                a = p['attributes']; w = s.acc(a['WEIGHTS_0'])
                j = s.acc(a['JOINTS_0'])[np.arange(len(w)), w.argmax(1)]
                assert w.max(1).min() > .999 and len(set(j)) == 1, x['name']
                ibm = s.acc(sk['inverseBindMatrices'])[j[0]].reshape(4, 4).T
                s.parts.append(dict(name=x['name'], bone=sk['joints'][j[0]], ibm=ibm, v=s.acc(a['POSITION']).astype(float),
                                    n=s.acc(a['NORMAL']).astype(float), f=s.acc(p['indices']).reshape(-1, 3).astype(int), mat=p['material']))

    def acc(s, k):
        a = s.d['accessors'][k]; v = s.d['bufferViews'][a['bufferView']]
        dt = np.dtype(CT[a['componentType']]); c = NC[a['type']]
        assert v.get('byteStride', c * dt.itemsize) == c * dt.itemsize and 'sparse' not in a
        return np.frombuffer(s.b, dt, a['count'] * c, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, c)

    def pose(s, frame):
        t = (frame - 1) / 24; memo = {}
        def val(i, path, default):
            if (i, path) not in s.anim: return np.array(s.nodes[i].get(path, default), float)
            ts, ys = s.anim[i, path]
            if len(ts) == 1: return ys[0].astype(float)
            k = int(np.abs(ts - t).argmin())
            assert abs(ts[k] - t) < 1e-3, 'キーの無いコマ'
            return ys[k].astype(float)
        def world(i):
            if i not in memo:
                m = np.eye(4)
                m[:3, :3] = Rotation.from_quat(val(i, 'rotation', [0, 0, 0, 1])).as_matrix() * val(i, 'scale', [1, 1, 1])
                m[:3, 3] = val(i, 'translation', [0, 0, 0])
                memo[i] = world(s.parent[i]) @ m if i in s.parent else m
            return memo[i]
        out = []
        for p in s.parts:
            m = world(p['bone']) @ p['ibm']
            out.append(((p['v'] @ m[:3, :3].T + m[:3, 3]) * 1000, p['n'] @ m[:3, :3].T, m))
        return out


def fib(n):
    i = np.arange(n) + .5; y = 1 - 2 * i / n; a = np.pi * (1 + 5 ** .5) * i; r = np.sqrt(1 - y * y)
    return np.c_[r * np.cos(a), y, r * np.sin(a)]


def turn(P, axis='z'):
    """横転がり: 床の向きを 0.5° 刻みで回した支持高さ。0° が下。"""
    th = np.deg2rad(np.arange(720) / 2)
    side = P[:, 0] if axis == 'z' else P[:, 2]
    q = np.c_[side, P[:, 1]]; q = q[ConvexHull(q).vertices]
    return (q @ np.array([np.sin(th), -np.cos(th)])).max(0)


def ball(P):
    """最小の外接球(Bădoiu–Clarkson)。設計中心と実際の塊の中心のずれを見る。"""
    c = (P.min(0) + P.max(0)) / 2
    for i in range(1, 4000):
        c = c + (P[np.linalg.norm(P - c, axis=1).argmax()] - c) / (i + 1)
    return c, float(np.linalg.norm(P - c, axis=1).max())


def surface(pos, parts, n=1_500_000, seed=0, C=C):
    """面積に比例した点で、中心から見た各方向の最も外側の面までの距離を求める(約1.8°の升)。"""
    tri = np.vstack([v[p['f']] for (v, _, _), p in zip(pos, parts)]) - C
    own = np.repeat(np.arange(len(parts)), [len(p['f']) for p in parts])
    area = np.linalg.norm(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]), axis=1)
    g = np.random.default_rng(seed); k = g.choice(len(tri), n, p=area / area.sum())
    u, w = g.random((2, n)); s = u + w > 1; u[s] = 1 - u[s]; w[s] = 1 - w[s]
    t = tri[k]; x = t[:, 0] + u[:, None] * (t[:, 1] - t[:, 0]) + w[:, None] * (t[:, 2] - t[:, 0])
    r = np.linalg.norm(x, axis=1); d = x / r[:, None]
    ny = 90; iy = np.minimum(((d[:, 1] + 1) / 2 * ny).astype(int), ny - 1)       # 等面積の升
    na = 180; ia = ((np.arctan2(d[:, 0], d[:, 2]) / (2 * np.pi) + .5) * na).astype(int) % na
    c = iy * na + ia; o = np.argsort(r); m = np.zeros(ny * na); m[c[o]] = r[o]
    who = np.full(ny * na, -1); who[c[o]] = own[k][o]
    return m.reshape(ny, na), who.reshape(ny, na)


def main(names):
    (here / 'metrics').mkdir(exist_ok=True); work.mkdir(parents=True, exist_ok=True)
    dirs = fib(20000)
    for n, path in units().items():
        if names and n not in names: continue
        m = Vrm(path); f1, f88 = m.pose(1), m.pose(88)
        P = np.vstack([v for v, _, _ in f1]) - C; Q = np.vstack([v for v, _, _ in f88])
        hv = P[ConvexHull(P).vertices]; sup = (hv @ dirs.T).max(0)
        roll = turn(P); fwd = turn(P, 'x'); depth, who = surface(f1, m.parts)
        bc, br = ball(hv); own, _ = surface(f1, m.parts, C=C + bc)
        solid = {str(k): round(float((depth >= R - k).mean()), 4) for k in (5, 10, 20, 40)}
        ny, na = depth.shape
        # 前(+Z)後左右上下の6面(各方向から45°以内)で、球面から20mm以内に面がある割合
        y = (np.arange(ny) + .5) / ny * 2 - 1; a = ((np.arange(na) + .5) / na - .5) * 2 * np.pi
        Y = np.repeat(y[:, None], na, 1); rr = np.sqrt(1 - Y ** 2); X = rr * np.sin(a); Z = rr * np.cos(a)
        faces = {k: round(float((depth >= R - 20)[g > np.cos(np.pi / 4)].mean()), 3) for k, g in
                 dict(front=Z, back=-Z, left=X, right=-X, top=Y, bottom=-Y).items()}
        rep = dict(source=path.relative_to(repo).as_posix(), sha256=m.sha, R_max=round(float(np.linalg.norm(P, axis=1).max()), 3),
                   F1_floor=round(float(P[:, 1].min() + C[1]), 3), F88=dict(height=round(float(np.ptp(Q[:, 1])), 2), floor=round(float(Q[:, 1].min()), 3)),
                   support_all_dirs=round(float(np.ptp(sup)), 2), roll_side=round(float(np.ptp(roll)), 3), roll_forward=round(float(np.ptp(fwd)), 3),
                   roll_side_low_deg=float(roll.argmin() / 2), surface_within_mm=solid, own_ball=dict(center=np.round(bc + C, 1).tolist(), r=round(br, 1), size=np.round(np.ptp(P, axis=0), 1).tolist(), within20=round(float((own >= br - 20).mean()), 4)), faces_within20=faces,
                   triangles=sum(len(p['f']) for p in m.parts))
        (here / 'metrics' / (n + '.json')).write_text(json.dumps(rep, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
        mats = m.d['materials']
        off = np.cumsum([0] + [len(p['v']) for p in m.parts])
        np.savez(work / (n + '.npz'), depth=depth, f1=np.vstack([v for v, _, _ in f1]), n1=np.vstack([x for _, x, _ in f1]),
                 f88=Q, n88=np.vstack([x for _, x, _ in f88]), tri=np.vstack([p['f'] + o for p, o in zip(m.parts, off)]),
                 mat=np.repeat([p['mat'] for p in m.parts], [len(p['f']) for p in m.parts]),
                 rgba=np.array([x['pbrMetallicRoughness'].get('baseColorFactor', [1, 1, 1, 1]) for x in mats]),
                 emi=np.array([x.get('emissiveFactor', [0, 0, 0]) for x in mats]))
        print(n, rep['R_max'], rep['support_all_dirs'], rep['roll_side'], rep['roll_forward'], rep['own_ball'], solid, faces, rep['F88'], flush=True)


if __name__ == '__main__':
    main(sys.argv[1:])
