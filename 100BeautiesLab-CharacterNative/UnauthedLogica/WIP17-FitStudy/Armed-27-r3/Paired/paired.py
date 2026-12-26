"""Paired R3 fittings, in millimetres in the VRM bind pose (+Y up, +Z forward).

Read the WIP17 armed models and append rigid assemblies to existing bones.
Original vertex buffers, expression bindings and motion channels are immutable.
"""
from pathlib import Path
from collections import defaultdict
import argparse
import json
import shutil
import sys
import numpy as np

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / 'Armed-27/Tools'))
from packet import File, cache, digest, packet, tag

numbers = '181 381 182 382 LE2 LR1 LR3'.split()
X, Y, Z = np.eye(3)
scratch = cache / 'paired'


def unit(v):
    return v / np.linalg.norm(v)


def basis(axis):
    # A local right-handed basis with its third vector along the visible shaft.
    axis = unit(np.asarray(axis))
    u = unit(np.cross(Y if abs(axis[1]) < .88 else Z, axis))
    return np.stack((u, np.cross(axis, u), axis))


def material(name):
    return 'IS ' + name


class Mill:
    def __init__(self):
        self.rows = defaultdict(list)

    def put(self, key, finish, label, verts, faces):
        v = np.asarray(verts, dtype=float)
        f = np.asarray(faces, dtype=int)
        a, b, c = (v[f] - v.mean(0)).transpose(1, 0, 2)
        volume = (a*np.cross(b, c)).sum()/6
        assert volume > .05, (key, label, volume)
        edges = np.column_stack((f.ravel(), np.roll(f, -1, axis=1).ravel()))
        unique, multiplicities = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
        assert np.all(multiplicities == 2) and len(np.unique(edges, axis=0)) == 2*len(unique)
        self.rows[key, material(finish)].append((label, v, f))

    def ring(self, key, finish, label, p, axis, inner, outer, thick, n=16, bevel=0, arc=None):
        """A turned lip. A partial arc has closed ends even at the witness cut."""
        profile = [(outer, 0)]
        if bevel:
            assert bevel < min(outer-inner, thick)
            profile += [(outer, thick-bevel), (outer-bevel, thick)]
        else:
            profile += [(outer, thick)]
        profile += [(inner, thick), (inner, 0)]
        theta = np.deg2rad(np.linspace(*(arc or (0, 360)), n+1 if arc else n, endpoint=bool(arc)))
        S = len(theta)
        v = np.array([[r*np.cos(t), r*np.sin(t), z] for r, z in profile for t in theta])
        f = []
        for i in range(len(profile)):
            j = (i+1) % len(profile)
            for k in range(n):
                t = (k+1) % S
                a,b,c,d = i*S+k, i*S+t, j*S+t, j*S+k
                f.extend([(a,b,c), (a,c,d)])
        if arc:
            for j in range(1, len(profile)-1):
                f.extend([(0,j*S,(j+1)*S), (n,(j+1)*S+n,j*S+n)])
        self.put(key,finish,label,v@basis(axis)+p,f)

    def block(self,key,finish,label,center,size,chamfer=0,rot=None):
        a,b,c = .5*np.array(size)
        r = chamfer
        assert 0 <= r < min(a,b)
        outline = [(-a+r,-b),(a-r,-b),(a,-b+r),(a,b-r),(a-r,b),(-a+r,b),(-a,b-r),(-a,-b+r)] if r else [(-a,-b),(a,-b),(a,b),(-a,b)]
        n = len(outline)
        v = np.array([[x,y,z] for z in [-c,c] for x,y in outline])
        f = [(0,i+1,i) for i in range(1,n-1)] + [(n,n+i,n+i+1) for i in range(1,n-1)]
        for i in range(n):
            j = (i+1)%n
            f.extend([(i,j,j+n),(i,j+n,i+n)])
        self.put(key,finish,label,(v if rot is None else v@rot)+center,f)

    def export(self, m):
        data = []
        for (k, mat), rows in self.rows.items():
            vertices = []
            details = []
            for label,v,f in rows:
                vertices.append(v[f])
                details.append(dict(part=label,triangles=len(f)))
            tris = np.concatenate(vertices,axis=0)*.001
            normal = np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
            area = np.linalg.norm(normal,axis=1)
            assert np.min(area)>1e-9, k
            xyz = tris.reshape(-1,3)
            m.add(k,mat,xyz,np.repeat(normal/area[:,None],3,axis=0),np.arange(len(xyz)))
            data.append(dict(mesh=m.nodes[-1]['name'],bone=k,material=mat,parts=details))
        return data


def alis(m, n):
    # The steel wheel faces sit behind the coloured hub and carry the index.
    for sign, side in [(1,'left'),(-1,'right')]:
        for i, (height, depth, radius) in enumerate([(110,247,23.5),(143,102,41.4),(155,-91,45.1),(128,-258,30.4)]):
            k = side+'Wheel'+str(i)
            p = np.array([349*sign,height,depth])
            m.ring(k,'Frame','split axle retaining clip',p,sign*X,.66*radius,.91*radius,3,12,.6,(22,332))
            m.ring(k,'Armor','wheel zero index',p,sign*X,.65*radius,.97*radius,3.4,2,0,(-19,11))
        # A radial index mounted on a rotating face, clear of the six outer seats.
        k = side+'Drum'
        p = np.array([sign*416,587,479.6])
        m.ring(k,'Frame','spindle seat',p,Z,14,38,4.2,18,1.2)
        m.ring(k,'Steel','stepped collar',p+Z*3.8,Z,16,26,4.2,18,1.2)
        for j in range(3):
            start = j*120+(-15 if sign<0 else 15)
            m.ring(k,'Armor','rotor key',p+Z*3.8,Z,28,35,2.6,4,0,(start,start+(42 if n=='381' else 62)))
        # The turntable and its moving witness follow the sight, not the drum.
        k = side+'Sight'
        rear = np.array([sign*416,737,202])
        m.ring(k,'Steel','rear service ferrule',rear,-Z,11,22,5,12,1.2)
        m.ring(k,'Plate','sight turntable',np.array([sign*416,767.5,276]),Y,18,29,5.8,12,1)
        m.block(k,'Steel','sight zero line',[sign*416,773.,300],[5,3,14],rot=np.eye(3))


def lukka(m,n):
    for s,side in [(1,'left'),(-1,'right')]:
        for part,knee,hip,seal in [
            ('Arm',[s*220,564,409],[s*354,854,93],206.7),
            ('Leg',[s*468,564,-317],[s*260,803,-141],166.7)
        ]:
            axis = unit(np.subtract(hip,knee))
            moving,fixed = side+'Lower'+part,side+'Upper'+part
            # The rod is 45 mm in radius. The mouth is about 48 mm internally.
            # Each mark passes into the mouth as the rod retracts about 24 mm.
            for j in range(3):
                p = np.array(knee)+(seal-8*(j+1))*axis
                m.ring(moving,'Steel' if j!=1 else 'Plate','8 mm stroke band',p,axis,44,46.2,2.8,20,.65)
            p = np.array(knee)+(seal+(47 if part=='Arm' else 13))*axis
            m.ring(fixed,'Steel','seal retainer',p,axis,60.5,70.5,6.5,22,1.25)
            for j in range(4):
                a = 90*j+5
                m.ring(fixed,'Frame','clamp cut',p+axis*6.1,axis,63,69,2.8,4,.55,(a,a+68))
            # Leave the carry wires, existing service pins and cap screws uncovered.
            p = np.array(knee)+s*96.5*X
            m.ring(moving,'Steel','knee shoulder',p,s*X,30,35,3.8,24,.75)
            for j in range(4):
                a = j*90+8
                m.ring(moving,'Frame','knee guard',p,s*X,44.7,54,5,6,1.,(a,a+65))
            for j in range(2 if n=='382' else 1):
                m.ring(moving,'Armor','travel index',p+s*4.6*X,s*X,47.5,52,2.2,2,0,(17+j*17,27+j*17))


def shutter(m):
    for sign in (-1,1):
        # An open guide runs on the hatch; the follower moves with the shutter.
        p = np.array([sign*231,976,296.7])
        m.block('Hatch','Graphite','shutter slide',p,[33,184,40],5)
        m.block('Hatch','Brass','guide face',p+[0,0,20.3],[16,162,2.1],2)
        for j in (-1,1):
            m.block('Hatch','Ivory','stroke stop',p+[0,j*41,20.2],[28,5,2],1)
        q = np.array([sign*231,935,359.8])
        m.block('Shutter','Black ceramic','runner shoe',q,[33,84,5.5],6)
        m.block('Shutter','Ivory','follower blade',q+[0,0,5],[16,74,7],4)
        for j in (-1,1):
            m.ring('Shutter','Graphite','shoe screw',q+[0,24*j,8],Z,2.8,5.5,2.5,8,.45)
    for sign in (-1,1):
        p = np.array([522+55*sign,719,397])
        m.ring('Blade','Graphite','pivot bush',p,sign*X,8,19,11,20,2)
        m.ring('Blade','Brass','diaphragm lock',p+10.5*sign*X,sign*X,6.5,13,4,14,.7)
        m.ring('Blade','Ivory','blade index',p+10.5*sign*X,sign*X,14,17,2,4,0,(35,95))


def fork(m):
    for sign,side in [(1,'L'),(-1,'R')]:
        for h,x,sense in [('Front',352,1),('Back',362,-1)]:
            k = 'Fork'+side+h
            p = np.array([x*sign,1156,119*sense])
            axis = sense*Z
            # An outer journal on each rotating shoulder fork. Keep its OD
            # smaller than the gap between each hinge centre and the guard.
            m.ring(k,'Graphite','recessed bearing boss',p,axis,6,15,42,16,2.)
            m.ring(k,'Ivory','flange',p+axis*32,axis,14,15.8,5.5,16,.7)
            m.ring(k,'Brass','retaining nut',p+axis*41.4,axis,4,11,6.5,8,1.35)
            m.ring(k,'Ivory','angle witness',p+axis*41.5,axis,11.8,13.5,3,5,0,(58,120))
            # Two marks fixed to the shoulder guard bracket the swept angle.
            for j in (0,1):
                pos = np.array([sign*(x+j*(11 if sense>0 else -11)),1139,178*sense])
                m.block('chest','Brass' if j else 'Ivory','fixed angle mark',pos,[5,2.5,13],rot=np.eye(3))


def wrists(m):
    for sign,side in [(1,'left'),(-1,'right')]:
        # The connection plane is below the wrist and must remain clear.
        # The fixed jaw marks sit on the outboard cheek of the moving wrist.
        k = side+'Hand'
        axis = sign*X
        p = np.array([628*sign,954,648])
        m.block(k,'Graphite','wrist cassette',p,[100,87,8],13,basis(axis))
        m.block(k,'Brass','wrist dog',p+5*axis,[80,12,5],3,basis(axis))
        for j in (-1,1):
            m.block(k,'Black ceramic','locking gate',p+axis*6+Z*(j*28),[11,66,6],2,basis(axis))
            m.block(k,'Ivory','lock position',p+axis*9+Z*(j*28)-18*Y,[8,19,4],1,basis(axis))
        k = side+'UpperArm'
        p = np.array([522*sign,1082,53])
        m.ring(k,'Graphite','horizontal yaw race',p,Y,16,48,8,18,1.65)
        m.ring(k,'Brass','cap retainer',p+Y*7,Y,15,30,5,16,1.25)
        m.ring(k,'Ivory','yaw index',p+Y*7,Y,33,44,4,4,0,(45,86))


def tris(d):
    return sum(d.doc['accessors'][p['indices']]['count']//3 for h in d.doc['meshes'] for p in h['primitives'])


def extents(d):
    v = np.vstack([d.get(p['attributes']['POSITION']) for h in d.doc['meshes'] for p in h['primitives']])
    return np.array([v.min(0),v.max(0)])*1000


def generate(n):
    source = packet(n)
    results = scratch/tag(n)
    results.mkdir(exist_ok=True,parents=True)
    d = File(source)
    mill = Mill()
    if n in ('181','381'): alis(mill,n)
    elif n in ('182','382'): lukka(mill,n)
    elif n=='LE2': shutter(mill)
    elif n=='LR1': fork(mill)
    elif n=='LR3': wrists(mill)
    else: raise ValueError(n)
    dsc = mill.export(d)
    dest = results/source.name
    d.write(dest)
    q,base = File(dest),File(source)
    for key in ['animations','skins','materials','extensions','textures','images']:
        assert q.doc.get(key)==base.doc.get(key),key
    assert q.nodes[:len(base.nodes)] == base.nodes
    assert q.bin[:len(base.bin)] == base.bin
    assert tris(q) <= 250000 and len(q.doc['materials'])<=40,(n,tris(q))
    assert np.allclose(extents(q),extents(base),atol=.002,rtol=0), (n,extents(q),extents(base))
    rec=dict(unit=tag(n),source=digest(source),result=digest(dest),before=tris(base),triangles=tris(q),materials=len(q.doc['materials']),bounds_mm=extents(q).round(3).tolist(),assemblies=dsc)
    (results/'details.json').write_text(json.dumps(rec,ensure_ascii=False,indent=1)+'\n',encoding='utf8',newline='\n')
    print(n,rec['before'],rec['triangles'],len(dsc),flush=True)


def promote(n):
    src=packet(n)
    candidate=scratch/tag(n)
    report=json.loads((candidate/'pairs.json').read_bytes())
    rec=json.loads((candidate/'details.json').read_bytes())
    assert report['sha256']==rec['result']==digest(candidate/src.name) and digest(src)==rec['source']
    assert not any(d['hit_pairs'] for d in report['clips'].values())
    seats=json.loads((candidate/'mounts.json').read_bytes())
    assert not seats['loose'] and seats['sha256']==rec['result']
    out=here/tag(n)
    assert not out.exists()
    out.mkdir()
    for p in [candidate/src.name,candidate/'pairs.json',candidate/'details.json',candidate/'mounts.json',*src.parent.glob('*-Armored-*.json')]:
        shutil.copyfile(p,out/p.name)
    print(n,rec['triangles'],sum(d['frames'] for d in report['clips'].values()),flush=True)


def verify(n):
    src = packet(n)
    dest = here/tag(n)
    rec = json.loads((dest/'details.json').read_bytes())
    seats = json.loads((dest/'mounts.json').read_bytes())
    report = json.loads((dest/'pairs.json').read_bytes())
    assert rec['source'] == digest(src)
    assert rec['result'] == digest(dest/src.name) == seats['sha256'] == report['sha256']
    assert not seats['loose']
    assert sum(row['joined'] for row in seats['carriers'].values()) == sum(len(row['parts']) for row in rec['assemblies'])
    assert all(row['hit_pairs'] == 0 for row in report['clips'].values())
    assert sum(row['frames'] for row in report['clips'].values()) == (301 if n.isdigit() else 446)
    sidecars = list(src.parent.glob('*-Armored-*.json'))
    assert len(sidecars) == (3 if n.isdigit() else 4)
    for path in sidecars:
        assert digest(path) == digest(dest/path.name), path
    print(n, 'VRM, mounts, pairs and', len(sidecars), 'sidecars OK')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('operation',choices=('generate','promote','verify'))
    parser.add_argument('numbers',nargs='*')
    args=parser.parse_args()
    for num in args.numbers or numbers:
        {'generate':generate,'promote':promote,'verify':verify}[args.operation](num)
