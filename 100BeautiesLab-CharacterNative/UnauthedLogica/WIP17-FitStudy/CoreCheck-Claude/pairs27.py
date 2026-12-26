"""Codexが17:36に挙げた「変形途中で交差する部品の組」27件を、そのコマとF1・F88で確かめる。"""
from core import *
L = """00 2 V2_L petal0|V2_ear1
05 5 V2_helmet A|V2_rail top
06 41 Lid bay wall R|V2_vents-1
07 27 Armour L shin armour G075|Armour pelvis G048
11 17 V2_breast display|V2_rail top
14 56 Armour back shell A Door A R|Armour side shell-1 G006
20 12 V2_core frame B|V2_helmet B
27 25 Armour helmet A Cheek L|V2_helmet B
30 11 V2_no 30 2|V2_octagon helmet B
82 9 82 Adder bank.001|V2_visor
89 58 89 Control bed|V2_door1
93 61 93 Control bed|V2_door1
112 9 Lid bay wall L|V2_vents1
124 16 Rail neck bridge|V2_helmet
181 13 V2_core frame A|V2_R hip drive
182 35 Armour breast base Cheek low L|Armour breast base Cheek L
189 58 189 Control bed|V2_door1
225 16 FIFO feed A|Armour side shell-1 G007
273 23 Armour helmet A Cheek L|V2_ear1
280 62 280 Control bed|V2_door-1
381 6 V2_R wheel disc|V2_core frame A
382 17 Armour breast base Cheek low R|V2_front block
LD1 60 Bib collar|neck chin
LE2 15 Flank1 side shell|leftShoulder cup
LR1 60 Bib collar|neck chin
LR3 50 Flank1 skirt.001|leftRearSlide1 runner
ID1 20 chest turntable|Mast0 tube"""
def edges(A, B):
    lo, hi = np.maximum(A.min((0, 1)), B.min((0, 1))), np.minimum(A.max((0, 1)), B.max((0, 1)))
    keep = lambda T: T[(T.min(1) <= hi).all(1) & (T.max(1) >= lo).all(1)]
    A, B = keep(A), keep(B); n = 0
    if not len(A) or not len(B): return 0
    a, b, c = B[:, 0], B[:, 1], B[:, 2]; N = np.cross(b - a, c - a)
    E = np.concatenate([A[:, [0, 1]], A[:, [1, 2]], A[:, [2, 0]]])
    for p, q in E:
        s1, s2 = ((p - a) * N).sum(1), ((q - a) * N).sum(1); k = s1 * s2 < -1e-9
        if not k.any(): continue
        x = p + (q - p) * (s1[k] / (s1[k] - s2[k]))[:, None]
        g = np.stack([(np.cross(v - u, x - u) * N[k]).sum(1) for u, v in ((a[k], b[k]), (b[k], c[k]), (c[k], a[k]))])
        n += int((g > 0).all(0).any())
    return n
U = units(); out = {}
for l in L.splitlines():
    n, f, names = l.split(' ', 2); m = Vrm(U[n]); f = int(f); r = {}
    for fr in (1, f, 88):
        ps = m.pose(fr); T = []
        for nm in names.split('|'):
            i = [k for k, p in enumerate(m.parts) if p['name'] == nm]
            T.append(np.vstack([ps[k][0][m.parts[k]['f']] for k in i]) if i else None)
        r['F%d' % fr] = None if any(t is None for t in T) else edges(*T) + edges(*T[::-1])
    out[n] = dict(pair=names, crossing_edges=r); print(n, names, r, flush=True)
(here / 'pairs27.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n', encoding='utf8')
