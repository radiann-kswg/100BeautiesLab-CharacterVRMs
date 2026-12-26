"""Blender BVH test of rigid ID1 triangles in CoreTray and TurretCycle.
Run with Blender --background --factory-startup --disable-autoexec -t 1 -P tank_pairs.py
TrackDrive is intentionally excluded. All input coordinates are glTF, distances in mm.
"""
from pathlib import Path
from collections import defaultdict, Counter
from itertools import combinations
from hashlib import sha256
import json
import sys
import numpy as np
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
folder = Path(__file__).resolve().parents[1]/'755IU-ID1'
sys.path.insert(0,str(folder.parents[3]/'Armed-27/Tools'))
from packet import File


def rotation(q):
    x,y,z,w = np.moveaxis(q/np.linalg.norm(q,axis=-1,keepdims=True),-1,0)
    return np.stack([1-2*y*y-2*z*z,2*x*y-2*z*w,2*x*z+2*y*w,
                     2*x*y+2*z*w,1-2*x*x-2*z*z,2*y*z-2*x*w,
                     2*x*z-2*y*w,2*y*z+2*x*w,1-2*x*x-2*y*y],-1).reshape(-1,3,3)


def transforms(m, animation, count, keys):
    parents = {child:i for i,n in enumerate(m.nodes) for child in n.get('children',[])}
    tracks = {}
    for channel in animation['channels']:
        sampler = animation['samplers'][channel['sampler']]
        assert sampler.get('interpolation','LINEAR') == 'LINEAR'
        t = m.get(sampler['input']).ravel().astype(float)
        assert len(t)==count and np.max(abs(t*24-np.arange(count)))<.0001
        target = channel['target']
        assert target['path'] in ('translation','rotation')
        tracks[target['node'],target['path']] = m.get(sampler['output']).astype(float)
    worlds = {}
    def world(j):
        if j in worlds:
            return worlds[j]
        o = m.nodes[j]
        assert not 'matrix' in o and np.allclose(o.get('scale',1),1)
        local = np.broadcast_to(np.eye(4),(count,4,4)).copy()
        q = tracks.get((j,'rotation'),np.asarray([o.get('rotation',[0,0,0,1])],float))
        local[:,:3,:3] = rotation(q)
        local[:,:3,3] = tracks.get((j,'translation'),o.get('translation',[0,0,0]))
        worlds[j] = world(parents[j])@local if j in parents else local
        return worlds[j]
    bind = m.get(m.skin['inverseBindMatrices']).astype(float).reshape(-1,4,4).transpose(0,2,1)
    values = {}
    for j in keys:
        t = world(m.joints[j])@bind[j]
        t[:,:3,3] *= 1000
        values[j] = t
    return values


class Region:
    def __init__(self, pieces):
        points = np.vstack([q[1] for q in pieces])
        self.vertices, indices = np.unique(points,axis=0,return_inverse=True)
        self.faces = indices.reshape(-1,3).astype(int)
        self.labels = [name for name,v in pieces for _ in range(len(v)//3)]
        self.low,self.high = self.vertices.min(0),self.vertices.max(0)
        self.bvh = None

    def intersect(self, other, rel):
        v = other.vertices @ rel[:3,:3].T + rel[:3,3]
        tri = v[other.faces]
        keep = np.flatnonzero(((tri.max(1)>=self.low)&(tri.min(1)<=self.high)).all(1))
        if not len(keep):
            return Counter()
        if self.bvh is None:
            self.bvh = BVHTree.FromPolygons(self.vertices.tolist(),self.faces.tolist(),all_triangles=True)
        bvh = BVHTree.FromPolygons(v.tolist(),other.faces[keep].tolist(),all_triangles=True)
        return Counter((self.labels[a],other.labels[keep[b]]) for a,b in self.bvh.overlap(bvh))


def partition(m):
    """Split by the sole non-zero weight of each indexed triangle, not by primitive."""
    blocks = defaultdict(list)
    mixed = 0
    for n in m.nodes:
        if 'mesh' not in n:
            continue
        assert n['skin']==0 and not set(n).intersection(('translation','rotation','matrix','scale'))
        for p in m.doc['meshes'][n['mesh']]['primitives']:
            a = p['attributes']
            assert p.get('mode',4)==4 and 'WEIGHTS_1' not in a and not p.get('targets')
            w = m.get(a['WEIGHTS_0'])
            assert np.all((w==1).sum(1)==1) and np.all((w==0).sum(1)==3)
            joints = m.get(a['JOINTS_0'])[np.arange(len(w)),w.argmax(1)]
            v = m.get(a['POSITION']).astype(float)*1000
            f = m.get(p['indices']).reshape(-1,3)
            keys = joints[f]
            assert np.all(keys==keys[:,0:1])
            used = np.unique(keys[:,0])
            mixed += int(len(used)>1)
            for key in used:
                tri = f[keys[:,0]==key]
                blocks[int(key)].append((n['name'],v[tri.ravel()]))
    return {k:Region(group) for k,group in blocks.items()},mixed


def check(m, groups, clip, count):
    x = transforms(m,clip,count,groups)
    inverse = {j:np.linalg.inv(t) for j,t in x.items()}
    moving = {j for j,t in x.items() if np.max(abs(t-t[:1]))>1e-8}
    def name(j):
        return m.nodes[m.joints[j]]['name']
    assert len(moving)==(5 if clip['name']=='CoreTray' else 10)
    hit = {}
    frame_hits = np.zeros(count,int)
    tested = possible = exact = 0
    # Prefer the larger body as the BVH reference and transform the smaller mesh.
    order = sorted(groups,key=lambda j:len(groups[j].faces),reverse=True)
    for a,b in combinations(order,2):
        if not ({a,b}&moving):
            continue
        rel = inverse[a]@x[b]
        change = abs(rel-rel[:1]).max(0)
        if change[:3,:3].max()<1e-8 and change[:3,3].max()<1e-5:
            continue
        tested += 1
        ref,other = groups[a],groups[b]
        mid = (other.high+other.low)*.5
        half = (other.high-other.low)*.5
        center = rel[:,:3,:3]@mid+rel[:,:3,3]
        extent = abs(rel[:,:3,:3])@half
        idx = np.flatnonzero(((center+extent>=ref.low)&(center-extent<=ref.high)).all(1))
        if not len(idx):
            continue
        possible += len(idx)
        # Only bit-identical transforms are reused. Never quantize narrow gaps.
        poses,back = np.unique(rel[idx],axis=0,return_inverse=True)
        exact += len(poses)
        results = [ref.intersect(other,t) for t in poses]
        counts = np.array([sum(r.values()) for r in results])[back.ravel()]
        bad = idx[counts>0]
        if len(bad):
            frame_hits[bad] += 1
            labels = sum(results,Counter())
            hit[name(a)+' | '+name(b)] = dict(frames=len(bad),first=int(bad[0]+1),last=int(bad[-1]+1),
                peak_triangles=int(counts.max()),parts=[' | '.join(k) for k,_ in labels.most_common(8)])
    report = dict(frames=count, moving=sorted(map(name,moving)), tested_pairs=tested,
                  overlapping_box_frames=possible,unique_box_poses=exact,hit_pairs=len(hit),
                  max_pairs_in_a_frame=int(frame_hits.max()),pairs=hit)
    print(clip['name'],report,flush=True)
    return report


def main():
    src, = folder.glob('*.vrm')
    info = json.loads((folder/'tracked.json').read_bytes())
    digest = sha256(src.read_bytes()).hexdigest()
    assert digest==info['output']
    m = File(src)
    groups,mixed = partition(m)
    triangles = sum(len(g.faces) for g in groups.values())
    assert triangles==info['triangles']
    result = dict(file=src.name,sha256=digest,bones_with_mesh=len(groups),triangles=triangles,
                  multi_bone_primitives=mixed,excluded=['TrackDrive'],
                  scope='Relative bone motion at integer frames. No containment or subframe test.',clips={})
    for clip,count in [('CoreTray',205),('TurretCycle',480)]:
        animation, = [a for a in m.doc['animations'] if a['name']==clip]
        result['clips'][clip] = check(m,groups,animation,count)
    (folder/'pairs.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf8')


if __name__=='__main__':
    main()
