"""VRM 0.x を等倍で拡大・縮小する（形・骨・表情・材質はそのまま）。

    py -3.12 -B scale_vrm.py <倍率> <入力.vrm> <出力.vrm>

頂点位置・表情の差分・骨の位置・逆バインド行列の平行移動・揺れ骨の半径と当たり・
一人称の位置を同じ倍率にする。揺れ骨の硬さと重力は UniVRM が 1 コマあたりの長さで
扱うので同じ倍率を掛け、見た目の揺れ方を保つ。MToon の輪郭線は世界座標の幅のときだけ掛ける。
"""
import sys, json, struct
import numpy as np

def scale(src, dst, s):
    raw = open(src, 'rb').read()
    assert raw[:4] == b'glTF'
    n = struct.unpack_from('<I', raw, 12)[0]
    g = json.loads(raw[20:20 + n])
    b0 = 20 + n + 8
    bn = struct.unpack_from('<I', raw, 20 + n)[0]
    assert raw[20 + n + 4:b0] == b'BIN\0' and len(g['buffers']) == 1
    bin_ = bytearray(raw[b0:b0 + bn])

    def view(i, cols):
        a = g['accessors'][i]
        assert a['componentType'] == 5126 and 'sparse' not in a
        v = g['bufferViews'][a['bufferView']]
        assert v.get('byteStride', cols * 4) == cols * 4
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        return a, np.frombuffer(bin_, '<f4', a['count'] * cols, o).reshape(-1, cols)

    pos = set()
    for m in g['meshes']:
        for p in m['primitives']:
            pos.add(p['attributes']['POSITION'])
            pos.update(t['POSITION'] for t in p.get('targets', []) if 'POSITION' in t)
    for i in pos:
        a, v = view(i, 3)
        v *= s
        for k in ('min', 'max'):
            if k in a: a[k] = [x * s for x in a[k]]
    for i in {k['inverseBindMatrices'] for k in g.get('skins', [])}:
        view(i, 16)[1][:, 12:15] *= s
    for x in g['nodes']:
        assert 'matrix' not in x
        if 'translation' in x: x['translation'] = [t * s for t in x['translation']]
    assert not g.get('animations')

    v = g['extensions']['VRM']
    for k in v['firstPerson']['firstPersonBoneOffset']: v['firstPerson']['firstPersonBoneOffset'][k] *= s
    sa = v.get('secondaryAnimation', {})
    for b in sa.get('boneGroups', []):
        for k in ('hitRadius', 'stiffiness', 'gravityPower'): b[k] *= s
    for c in sa.get('colliderGroups', []):
        for d in c['colliders']:
            d['radius'] *= s
            for k in d['offset']: d['offset'][k] *= s
    for m in v.get('materialProperties', []):
        f = m.get('floatProperties', {})
        if f.get('_OutlineWidthMode') == 1: f['_OutlineWidth'] *= s

    j = json.dumps(g, ensure_ascii=False, separators=(',', ':')).encode()
    j += b' ' * (-len(j) % 4)
    out = struct.pack('<I4s', len(j), b'JSON') + j + struct.pack('<I4s', len(bin_), b'BIN\0') + bytes(bin_)
    open(dst, 'wb').write(b'glTF' + struct.pack('<II', 2, 12 + len(out)) + out + raw[b0 + bn:])

if __name__ == '__main__':
    scale(sys.argv[2], sys.argv[3], float(sys.argv[1]))
