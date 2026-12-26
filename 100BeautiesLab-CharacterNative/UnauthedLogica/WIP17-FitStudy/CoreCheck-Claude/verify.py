"""CodexのCoreRoll(181/381のA・B)とCrown(82/93/225/280)の数値を、core.pyの骨の計算で再計算して照合する。書き出しは verify.json だけ。"""
import json, sys
from core import *
src = here.parent / 'Armed-27-r3/Stance/CoreRoll'
U = units(); out = {}


def cut(seg, tri):
    """線分と三角形の交差(両側判定＋辺の符号付き体積)。"""
    p, q = seg; a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]
    vol = lambda a, b, c, d: np.einsum('ij,ij->i', np.cross(b - a, c - a), np.broadcast_to(d, a.shape) - a)
    P, Q = np.broadcast_to(p, a.shape), np.broadcast_to(q, a.shape)
    s1, s2 = vol(a, b, c, P), vol(a, b, c, Q)
    e = np.stack([vol(P, Q, a, b), vol(P, Q, b, c), vol(P, Q, c, a)])
    return bool(((s1 * s2 < 0) & ((e >= 0).all(0) | (e <= 0).all(0))).any())


for n in sys.argv[1:] or ['181', '381', '82', '93', '225', '280']:
    d = json.loads((src / ('' if n in ('181', '381') else 'Crown') / (n + '.json')).read_bytes())
    m = Vrm(U[n]); f1 = m.pose(1); r = out[n] = dict(input_sha_match=d['source']['sha256'] == m.sha)
    body = np.vstack([v for v, _, _ in f1]) - C; bi = {}; f88 = m.pose(88)
    for p, a, b in zip(m.parts, f1, f88): bi[m.nodes[p['bone']]['name']] = (a[2], b[2])
    r['base'] = round(float(np.ptp(turn(body))), 3)
    for k in 'AB':
        X = np.array([x[3:] for x in d[k]]); r[k] = round(float(np.ptp(turn(np.vstack([body, X])))), 3)
        w = []
        for row in d[k]:
            t1, t88 = bi[row[1]]; M = t88 @ np.linalg.inv(t1); w.append(M[:3, :3] @ (np.array(row[3:]) + C) + M[:3, 3] * 1000)
        w = np.array(w); r[k + '_F88_if_fixed'] = dict(low=round(float(w[:, 1].min()), 2), high=round(float(w[:, 1].max()), 2))
    r['F88_height'] = round(float(np.vstack([v for v, _, _ in f88])[:, 1].max()), 2)
    if n in ('181', '381'):
        K = [x for x in d['B'] if 'pelvis' in x[0]]; ob = [i for i, p in enumerate(m.parts) if 'dock port under' in p['name'] or 'hip drive' in p['name']]
        assert len(ob) == 6
        lanes = [(s, np.array([x[3:] for x in K if (x[2] < 180) == (s == 1) and np.sign(x[5]) == z])) for s in (1, -1) for z in (1, -1)]
        piv = np.array([0, -174.674, 0]); hit = {k: [] for k in ('up10', 'up10_fwd8', 'up34')}
        for f in range(1, 89):
            ps = m.pose(f); a = min((f - 1) / 11, 1); q = a ** 3 * (10 - 15 * a + 6 * a * a)
            j = next(i for i, p in enumerate(m.parts) if m.nodes[p['bone']]['name'] == K[0][1]); M = ps[j][2] @ np.linalg.inv(f1[j][2])
            for key, off in (('up10', (0, 10, 0)), ('up10_fwd8', (0, 10, 8)), ('up34', (0, 34, 0))):
                found = False
                for s, L in lanes:
                    g = np.deg2rad(42 * s * q); Rz = np.array([[np.cos(g), -np.sin(g), 0], [np.sin(g), np.cos(g), 0], [0, 0, 1]])
                    W = ((L - piv) @ Rz.T + piv + q * np.array(off) + C) @ M[:3, :3].T + M[:3, 3] * 1000
                    for i in ob:
                        T = ps[i][0][m.parts[i]['f']]
                        lo, hi = W.min(0), W.max(0); T = T[(T.min(1) <= hi).all(1) & (T.max(1) >= lo).all(1)]
                        if len(T) and any(cut((W[e], W[e + 1]), T) for e in range(len(W) - 1)): found = True; break
                    if found: break
                if found: hit[key].append(f)
        r['pelvis_hits'] = {k: dict(count=len(v), frames=v if len(v) < 20 else [v[0], v[-1]]) for k, v in hit.items()}
    print(n, json.dumps(r, ensure_ascii=False), flush=True)
if len(sys.argv) == 1: (here / 'verify.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
