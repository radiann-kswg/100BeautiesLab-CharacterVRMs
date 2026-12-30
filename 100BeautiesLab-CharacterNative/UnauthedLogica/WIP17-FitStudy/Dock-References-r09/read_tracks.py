"""Read-only GLB/VRM probe. Python 3.12 stdlib. Uses stored mesh bounds."""
import json
import math
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[1]
TS = ['72TS-Transfer-Check-r07/r08/4030/72TS4030-H-Detail-r08.glb',
      '72TS-Transfer-Check-r07/4052-contact/72TS4052-H-Detail-r08.glb',
      '72TS4060-Pivot-r07/72TS4060-H-Pivot-r07.glb']


class Model:
    def __init__(self, path, clip):
        self.path = str(path)
        with (ROOT / path).open('rb') as f:
            magic, version, self.size, size, kind = struct.unpack('<4sIII4s', f.read(20))
            assert (magic, version, kind) == (b'glTF', 2, b'JSON')
            self.g = json.loads(f.read(size))
            self.start = f.tell() + 8
        self.nodes = {x['name']: x for x in self.g['nodes']}
        self.version = self.g.get('extensions',{}).get('VRMC_vrm',{}).get('meta',{}).get('version')
        a = next(x for x in self.g['animations'] if x['name'] == clip)
        self.tracks = {(self.g['nodes'][c['target']['node']]['name'], c['target']['path']):
                       a['samplers'][c['sampler']] for c in a['channels']}
        assert len(a['channels']) == len(self.tracks)

    def values(self, i):
        a = self.g['accessors'][i]
        b = self.g['bufferViews'][a['bufferView']]
        n = dict(SCALAR=1, VEC3=3, VEC4=4)[a['type']]
        assert a['componentType'] == 5126 and 'sparse' not in a
        assert b.get('byteStride', 4*n) == 4*n
        with (ROOT / self.path).open('rb') as f:
            f.seek(self.start + b.get('byteOffset', 0) + a.get('byteOffset', 0))
            return list(struct.iter_unpack('<%df' % n, f.read(a['count'] * 4*n)))

    def keys(self, name, kind='translation'):
        s = self.tracks[name, kind]
        t = [round(x[0]*24, 5) for x in self.values(s['input'])]
        v = self.values(s['output'])
        assert len(v) == len(t)
        return t, v

    def bounds(self, name):
        m = self.g['meshes'][self.nodes[name]['mesh']]
        assert len(m['primitives']) == 1
        a = self.g['accessors'][m['primitives'][0]['attributes']['POSITION']]
        return [[round(x*1000, 4) for x in a[k]] for k in ('min', 'max')]

    def trace(self, names):
        out = {}
        for name, kind in self.tracks:
            if name not in names:
                continue
            t, v = self.keys(name, kind)
            changed = [i for i in range(1, len(v)) if math.dist(v[i-1], v[i]) > 1e-6]
            ranges = []
            for i in changed:
                if not ranges or ranges[-1][-1] != i-1:
                    ranges.append([i-1, i])
                else:
                    ranges[-1][-1] = i
            out[name + '.' + kind] = [
                [round(t[a]+1, 3), round(t[b]+1, 3)] +
                ([round(math.dist(v[a], v[b])*1000, 4)] if kind == 'translation' else [])
                for a, b in ranges]
        return out


def measure_ts(path):
    m = Model(path, 'CoreDeploy')
    def motion(name):
        assert m.tracks[name, 'translation'].get('interpolation', 'LINEAR') == 'LINEAR'
        return m.keys(name)
    t, v = motion('Transfer__Core')
    ys = [p[1]*1000 for p in v]
    def at(y, back=False):
        i = next(i for i in range(1, len(t)) if
                 (ys[i-1] >= y > ys[i] if back else ys[i-1] <= y < ys[i]))
        return t[i-1]+(t[i]-t[i-1])*(y-ys[i-1])/(ys[i]-ys[i-1])
    def window(a, b, reach=8.972):
        r = 8.972  # conservative inradius from Transfer-Check
        lo, hi = at(b-reach), at(a+r)
        return dict(center_mm=[round(b-reach, 3), round(a+r, 3)],
                    outbound=[round(lo, 5), round(hi, 5)],
                    inbound=[round(at(a+r, True), 5), round(at(b-reach, True), 5)],
                    ms=round((hi-lo)/24*1000, 3))
    _, lift = motion('Study__Lift')
    bounds = {n: m.bounds(n) for n in m.nodes if n.startswith('Study__') or
              n in ('Landing__pad', 'Landing__post', 'ShellRail__1__00', 'ShellRail__1__18')}
    rails = [n for n in m.nodes if n.startswith('ShellRail__')]
    rail_p = m.keys('ShellRail__1__00')[1] if ('ShellRail__1__00','translation') in m.tracks else [(0,0,0)]
    assert all('scale' not in m.nodes[n] or m.nodes[n]['scale'] == [1, 1, 1] for n in bounds)
    root, = m.g['scenes'][m.g.get('scene',0)]['nodes']
    assert math.dist(
        m.g['nodes'][root]['rotation'], [-2**-.5,0,0,2**-.5]) < 1e-6
    return dict(source=path, bytes=m.size, boxes_mm_local=bounds, rail_count=len(rails),
                rail0_max_travel_mm=round(1000*max(math.dist(rail_p[0], p) for p in rail_p), 4),
                shell_travel_mm={n: round(1000*max(math.dist(m.nodes[n]['translation'], p)
                                  for p in m.keys(n)[1]), 4) for n in ('Shell__-1','Shell__1')},
                lift_mm=round(-1000*min(x[2] for x in lift), 4),
                lift_bottom_at_low_mm=round(1000*(m.g['nodes'][root]['translation'][1]
                                             + min(x[2] for x in lift))+bounds['Study__Lift'][0][2], 4),
                endpoints_0based=[[round(x, 4), round(y, 4)] for x, y in zip(t, ys)
                                  if any(abs(x-k)<.001 for k in (102,150,450,498))],
                proposed_pick_0based=[round(at(843.25,b),5) for b in (False,True)],
                old=[window(747,747),window(830,831)],
                proposed_flat=[window(747,747.45),window(830.55,831)],
                center_shoe=window(830.55,831.25),
                side_lands=window(830.55,831,math.sqrt(8.972**2-7.5**2)))


def shoe_area():
    r = 8.972
    def strip(x):
        return 2*(x*math.sqrt(r*r-x*x)+r*r*math.asin(x/r))
    return dict(shoe_mm2=strip(7.25), both_lands_mm2=math.pi*r*r-strip(7.5))


def trials():
    out = []
    for path in sorted((ROOT/'72IUS-Dock-r01').glob('*/*/**/72IUS*-Armored-Dock*.vrm')):
        m = Model(path.relative_to(ROOT), 'tray')
        out.append(dict(source=m.path, bytes=m.size, version=m.version,
                        local_1based=m.trace([name for name in m.nodes if name.startswith('Dock')])))
    return out


def measure_dock(path, names):
    m = Model(path, 'Dock')
    return dict(source=str(path), bytes=m.size, local_1based=m.trace(names))


def measure_ius(number):
    prefix = Path('../72IUSAutomatons')
    name = '72IUS' + number
    m = Model(prefix / 'Armed' / name / (name+'-Armored-WIP.vrm'), 'tray')
    changes = m.trace(m.nodes)
    n = Model(prefix / 'Normal' / name / (name+'-Normal-WIP.vrm'), 'CoreDeploy')
    return dict(source=m.path, bytes=m.size, version=m.version, tray_tracks=len(changes),
                tray_key_counts=sorted({m.g['accessors'][s['input']]['count'] for s in m.tracks.values()}),
                moving=[k for k, v in changes.items() if v],
                nodes=list(m.nodes)[19:], normal_source=n.path,
                normal_bytes=n.size, normal_version=n.version,
                normal_tracks=len(n.tracks), normal_sample=n.trace(['Drum','Shelf0','Stay45.1']))


if __name__ == '__main__':
    report = dict(ts=[measure_ts(f) for f in TS], centered=shoe_area(), trials=trials(),
                  is181=measure_dock('Dock90-181-182/7274IS181-182-Docked-WIP.vrm',
                                    ['LinkA','LinkB','Lift','Pin_left','Pin_right','Bolt_left','Cross']),
                  iu=[measure_dock(f, ['GuestTray','LD1_Tray','LD1_Core','Fit_Rail03','Fit_Jack02','Fit_Fork0'])
                      for f in sorted(x.relative_to(ROOT) for x in (ROOT/'Dock-755-LD1').glob('*/*.vrm'))],
                  ius={i:measure_ius(i) for i in ('8214','8216','6264','62256')})
    print(json.dumps(report, ensure_ascii=False, indent=2))
