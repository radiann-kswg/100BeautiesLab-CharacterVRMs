"""82・225のコアの大きさと表示板を比べる仮形(絵のためだけ。VRMは変えない。板の支柱は省略)。
表示板を球面に沿わせて曲げ、手とバイザーを少し奥へ下げる。a=今の大きさ(約280mm)、b=球だけ約350mmへ戻す。"""
from core import *


def split(v, n, f, times=3):
    for _ in range(times):
        t, u = v[f], n[f]; mv, mn = (t + t[:, [1, 2, 0]]) / 2, (u + u[:, [1, 2, 0]]) / 2; k = len(f)
        v = np.concatenate([t, mv], 1).reshape(-1, 3); n = np.concatenate([u, mn], 1).reshape(-1, 3)
        f = (np.arange(k)[:, None, None] * 6 + np.array([[0, 3, 5], [3, 1, 4], [5, 4, 2], [3, 4, 5]])).reshape(-1, 3)
    return v, n, f


for num, bone, k in (('82', 'Guide019', 620 / 770), ('225', 'Guide018', 620 / 760)):
    m = Vrm(units()[num]); z = dict(np.load(work / (num + '.npz'))); ps = m.pose(1); z0 = 130. if num == '82' else 134.
    for tag, grow in (('a', 1.), ('b', 1 / k)):
        c = np.array([0, 174.7 * k * grow, 0]); rho, mid, up = (136., 182., .10) if tag == 'a' else (167., 178., 0.)
        V, N, T, M, o = [], [], [], [], 0
        for p, (v, nn, _) in zip(m.parts, ps):
            name, f = m.nodes[p['bone']]['name'], p['f']
            if name == bone:
                if 'rod' in p['name']: continue
                v, nn, f = split(v, nn, f)
                th, ph, r = v[:, 0] / rho, (v[:, 1] - mid) / rho + up, rho + v[:, 2] - z0
                ex = np.c_[np.sin(th) * np.cos(ph), np.sin(ph), np.cos(th) * np.cos(ph)]
                u = np.c_[np.cos(th), 0 * th, -np.sin(th)]
                v, nn = c + r[:, None] * ex, nn[:, :1] * u + nn[:, 1:2] * np.cross(ex, u) + nn[:, 2:] * ex
            else:
                v = v * grow
                back = 14 if name in ('Guide026', 'Guide040', 'Guide041') and any(s in p['name'] for s in ('connector', ' pin0', ' pin1')) else 22 if 'visor' in p['name'] or 'eye0' in p['name'] else 0
                v = v - [0, 0, back * grow]
            V.append(v); N.append(nn); T.append(f + o); M.append(np.full(len(f), p['mat'])); o += len(v)
        V = np.vstack(V)
        np.savez(work / (num + tag + '.npz'), **{**z, 'f1': V, 'n1': np.vstack(N), 'tri': np.vstack(T), 'mat': np.concatenate(M)})
        print(num, tag, '幅高奥', np.ptp(V, 0).round(1), '球中心からの最大', np.linalg.norm(V - c, axis=1).max().round(1))
