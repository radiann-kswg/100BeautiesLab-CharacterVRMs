"""Read the actual closed armour. Probe only the eight narrow shoe faces, in mm.
Python 3.12, standard library only. No Blender, no mesh edits. JSON on stdout.
"""
import json
import math
import struct
import hashlib
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
ARM = BASE/'72TS-ArmorCore-r10'
REF = BASE/'72TS-Review-r10'
DIRECTIONS = ('+X', '+Y', '-X', '-Y')


def plates(k):
    raw = (ARM/k/'ball.glb').read_bytes()
    size, = struct.unpack_from('<I', raw, 12)
    g = json.loads(raw[20:20+size])
    meta = json.loads((ARM/k/'ball.json').read_bytes())
    assert hashlib.sha256(raw).hexdigest() == meta['sha256']

    def read(i, typ, code):
        a = g['accessors'][i]
        view = g['bufferViews'][a['bufferView']]
        offset = 28 + size + view.get('byteOffset', 0) + a.get('byteOffset', 0)
        assert 'byteStride' not in view and a['componentType'] == typ
        return struct.iter_unpack(code, memoryview(raw)[offset:offset+a['count']*struct.calcsize(code)])

    mesh = []
    for node in g['nodes']:
        if not node['name'].startswith('Armor__'):
            continue
        assert not set(node).intersection(('matrix','scale','rotation'))
        x,y,z = node['translation']
        prim = g['meshes'][node['mesh']]['primitives']
        pos, = {p['attributes']['POSITION'] for p in prim}
        points = [((a+x)*1000,(b+y)*1000,(c+z)*1000-174.7) for a,b,c in read(pos,5126,'<fff')]
        faces = []
        for p in prim:
            ix = (i for i, in read(p['indices'],5123,'<H'))
            faces.extend(zip(ix,ix,ix))
        mesh.append((node['name'],points,faces))
    assert len(mesh)==len(meta['armor'])
    return mesh,meta


def clip(poly, axis, limit, sign):
    result = []
    for i,b in enumerate(poly):
        a = poly[i-1]
        da,db = sign*(a[axis]-limit), sign*(b[axis]-limit)
        if (da < 0) != (db < 0):
            result.append(tuple(x+(y-x)*da/(da-db) for x,y in zip(a,b)))
        if db >= 0:
            result.append(b)
    return result


def check(mesh,pads,pitch,yaw):
    # The drawing rotates about Z by 180 + yaw, then X by -pitch.
    a,b = map(math.radians,(180+yaw,-pitch))
    ca,sa,cb,sb = math.cos(a),math.sin(a),math.cos(b),math.sin(b)
    candidates = {d:[] for d in DIRECTIONS}
    for name,points,faces in mesh:
        q = []
        for x,y,z in points:
            u,v = ca*x-sa*y, sa*x+ca*y
            q.append((u,cb*v-sb*z,sb*v+cb*z))
        for i,j,l in faces:
            f = q[i],q[j],q[l]
            if min(t[2] for t in f)>-90 or max(t[2] for t in f)<-92.65:
                continue
            for d,axis,sg in [('+X',0,1),('-X',0,-1),('+Y',1,1),('-Y',1,-1)]:
                if max(sg*t[axis] for t in f)<145:
                    continue
                face = [(sg*t[axis],sg*(1-2*axis)*t[1-axis],t[2]) for t in f]
                if min(t[1] for t in face)<=6.4 and max(t[1] for t in face)>=-6.4:
                    candidates[d].append((face,name))
    hits = []
    for d,original,tip,lo,hi in pads:
        xs = []
        for face,name in candidates[d]:
            p = clip(clip(clip(clip(face,1,lo,1),1,hi,-1),2,-90,-1),2,-92.65,1)
            xs.extend((x,name,y,z) for x,y,z in p)
        x,name,y,z = max(xs)
        hits.append(dict(direction=d,tangent=[lo,hi],plate=name,tip_reference=original,
                         delta_mm=round(x-tip,6),point_mm=[round(c,6) for c in (x,y,z)]))
    return dict(pitch=pitch,yaw=yaw,shoes=hits)


def pin_test(mesh):
    # 4052 / 09, 16:45 drawing. Pin axis in +X from 165 to 197.
    # Test a 68 mm vertical extraction after contact, with the ball stationary.
    hits = {}
    for name, points, _ in mesh:
        for a,b,z in points:
            x,y = (b-a)/math.sqrt(2), -(a+b)/math.sqrt(2)
            d = math.hypot(y,z)
            if 166 < x < 196 and d < 7 and d < hits.get(name,{}).get("distance_mm",7):
                hits[name] = dict(point_mm=[x,y,z],distance_mm=d)
    assert hits
    return hits


def under_belly(mesh):
    # 4030 / 09 left in place. deploy.py frame 44 (zero based).
    # Rotate crown about local X by -90 degrees around the inner pole,
    # then rotate deployed model 180 degrees around Z as in dock.py.
    points = next(p for n,p,_ in mesh if n=='Armor__Crown')
    def test(x,y,z):
        xyz = (-x,-(212+z-173.7),445-y)
        r = math.hypot(*xyz[:2])
        margin = min(r-185,250-r,xyz[2]-471,534-xyz[2])
        return margin,xyz,r
    m,xyz,r = max(test(*p) for p in points)
    assert m > 10
    return dict(frame0=44,point_mm=xyz,r_mm=r,inside_nominal_band_mm=m)


def review(k):
    mesh,meta = plates(k)
    seat = json.loads((REF/(k+'-seat.json')).read_bytes())
    assert meta['sha256'] == seat['ball']
    pads = seat['pads']
    assert len(pads)==8
    for_contact = [(0,0),(90,0),(37,45 if k=='4052' else 0),(0,45 if k=='4052' else 0)]
    cases = [check(mesh,pads,*pair) for pair in for_contact]
    assert max(abs(h['delta_mm']) for h in cases[0]['shoes']) < .0001
    return dict(ball=meta['sha256'],seat=seat['sha'],plates=len(mesh),
                pin_68mm_if_fixed=pin_test(mesh) if k=='4052' else None,
                deployment_at_09=under_belly(mesh) if k=='4030' else None,
                diameter_mm=2*meta['outer_mm'],inner_margin_mm=meta['gap_mm'],
                poses=dict(zip(['reference','07','08','09_before_fold'],cases)))


if __name__ == '__main__':
    print(json.dumps({k:review(k) for k in ('4030','4052')},indent=2))
